"""
Hybrid AI router — PDF slide 10 ("Proposed Architecture").

    INPUT ROUTER -> self-trained model -> CONFIDENCE CHECK
                       HIGH -> final response from local model
                       LOW  -> Gemini API (fallback) -> final response
                               (if Gemini is unavailable/fails -> local answer, flagged low-confidence)

Modes (sent by the client):
    auto   — default hybrid behaviour above
    local  — offline mode: never call Gemini
    gemini — force Gemini (for comparison / evaluation); falls back to local on failure
"""
from __future__ import annotations

import re
import time
from collections import defaultdict, deque

from ml import chat_engine, i18n
from ml.i18n import T
from ml.ocr_engine import extract_document
from ml.prescription_ocr import parse_prescription_text
from ml.knowledge import medicines as med_kb
from ml.report_analyzer import (build_summary, classify_document, document_label, extract_patient_info, extract_tests,
                                localise_tests)
from services import gemini_service as gemini

CHAT_THRESHOLD = 0.60
DOC_THRESHOLD = 0.70

_sessions: dict[str, chat_engine.ChatState] = {}


class Stats:
    def __init__(self):
        self.counts = defaultdict(lambda: defaultdict(int))
        self.latency = defaultdict(lambda: deque(maxlen=200))
        self.started = time.time()

    def record(self, module: str, engine: str, ms: float, fell_back: bool = False):
        self.counts[module][engine] += 1
        if fell_back:
            self.counts[module]["fallback_attempts"] += 1
        self.latency[f"{module}:{engine}"].append(ms)

    def snapshot(self) -> dict:
        out = {"uptime_s": round(time.time() - self.started), "modules": {}}
        for mod, c in self.counts.items():
            total = sum(v for k, v in c.items() if k != "fallback_attempts")
            lat = {k.split(":")[1]: round(sum(v) / len(v), 1) for k, v in self.latency.items() if k.startswith(mod + ":") and v}
            out["modules"][mod] = {"total": total, **dict(c),
                                   "local_share": round(c.get("local", 0) / total, 3) if total else None,
                                   "avg_latency_ms": lat}
        return out


STATS = Stats()


def _norm_mode(mode: str | None) -> str:
    return mode if mode in ("auto", "local", "gemini") else "auto"


# ===========================================================================
# CHAT
# ===========================================================================
# Emergency replies must never be held up: translation gets a short budget, then English is shown.
EMERGENCY_TRANSLATE_TIMEOUT = 8.0
TRANSLATE_TIMEOUT = gemini.TRANSLATE_TIMEOUT_S
EMERGENCY_NUMBERS = ("108", "112", "14416")
# What to tell the user when the online helper (Gemini) fails — never "no internet" unless it really is the network.
ONLINE_ERROR_STRING = {"busy": "online_busy", "timeout": "online_busy", "rate_limit": "online_busy",
                       "network": "online_unreachable"}  # everything else: online_unavailable


def _ensure_numbers(original: str, translated: str) -> str:
    """Emergency/helpline numbers must survive translation as digits. If any is missing, append the original."""
    missing = [n for n in EMERGENCY_NUMBERS if n in original and n not in translated]
    return translated if not missing else f"{translated}\n\n{original}"


async def _translate(text: str, lang: str, timeout: float, urgent: bool = False) -> tuple[str | None, str | None, str | None]:
    """(translation, error, error kind)."""
    try:
        tr = await gemini.translate(text, lang, timeout=timeout, prefer_fast=urgent)
        return (_ensure_numbers(text, tr), None, None) if tr.strip() else (None, "empty translation", "error")
    except gemini.GeminiUnavailable as e:
        return None, str(e), e.kind


async def route_chat(message: str, language: str, conversation_id: str, mode: str = "auto",
                     reply_language: str | None = None) -> dict:
    """language = app interface language (hint); reply_language = chat language chosen by the user ('auto' or a code)."""
    mode = _norm_mode(mode)
    t0 = time.perf_counter()
    state = _sessions.setdefault(conversation_id, chat_engine.ChatState())
    if len(_sessions) > 2000:  # simple memory bound
        _sessions.pop(next(iter(_sessions)))
    target = chat_engine.resolve_language(language, reply_language, message)
    local = chat_engine.respond(message, target, state)
    local_ms = (time.perf_counter() - t0) * 1000
    needs_tr = local["needs_translation"]
    online = gemini.available() and mode != "local"

    routing = {"mode": mode, "local_confidence": local["confidence"], "threshold": CHAT_THRESHOLD,
               "local_latency_ms": round(local_ms, 1), "gemini_available": gemini.available(),
               "reply_language": target, "reason": ""}

    def finish(reply: str, engine: str, **extra) -> dict:
        state.history[-1] = {"role": "assistant", "message": reply}
        STATS.record("chat", "gemini" if engine == "gemini" else "local", (time.perf_counter() - t0) * 1000,
                     fell_back=engine == "gemini")
        out = {
            "reply": reply, "language": target, "detected_language": local["detected_language"],
            "intent": local["intent"], "confidence": local["confidence"], "red_flag": local["red_flag"],
            "sources": local["sources"], "engine": engine, "routing": routing, "local_prediction": local.get("ml"),
        }
        out.update(extra)
        return out

    # 1) Emergencies: always the deterministic safety reply, ready-made in the user's language (safety.py). If a
    #    language had no ready-made message it is translated within a short time budget — on any failure the English
    #    message is shown. Never delayed for long, never dropped.
    if local["intent"] == "EMERGENCY":
        routing["reason"] = "safety rule / clarifying question handled locally"
        reply = local["reply"]
        if local.get("prelocalized") or target == "en":
            routing["prelocalized"] = target != "en"
        else:
            tr, err, _kind = (await _translate(reply, target, EMERGENCY_TRANSLATE_TIMEOUT, urgent=True)) if online else (None, "offline", None)
            if tr:
                reply, routing["translated"] = tr, True
            else:
                reply, routing["translation_error"] = chat_engine.offline_reply(local, target), err
        return finish(reply, "local")

    def failed_online(note_only: bool = False) -> dict:
        """Gemini was tried and failed, and the offline engine could not answer: say the real reason in the user's
        language (busy / network / unavailable) and let the client offer a "Try again" button."""
        kind = routing.get("gemini_error_kind", "error")
        msg = T(target, ONLINE_ERROR_STRING.get(kind, "online_unavailable"))
        routing["reason"] += f" — online helper failed ({kind})"
        return finish(msg if not note_only else f"({msg})\n\n{local['reply']}", "local-low-confidence", retry=True,
                      error_kind=kind)

    # 2) Messages the offline engine reads only partly (Gujarati, Tamil, … — it recognises the symptom words) or not at
    #    all: the online model, which understands the whole message, answers first. If it is not available or fails:
    #    symptoms that were recognised are answered locally in the user's language; anything else gets the real reason
    #    (online helper busy / unreachable) or, without an online helper, a request to describe it more simply.
    readable = local.get("readable", True)
    if not readable or local.get("partial"):
        if online:
            routing["reason"] = "regional-language message — answered online"
            g = await _gemini_answer(message, target, state, local, routing)
            if g:
                return finish(g["reply"], "gemini", intent=g["intent"], confidence=g["confidence"], red_flag=g["red_flag"],
                              sources=g["sources"])
            if not readable:
                return failed_online()
            routing["reason"] = "online helper failed — symptoms answered offline in the user's language"
        elif not readable:
            routing["reason"] = "message not understood offline and no online model"
            return finish(chat_engine.offline_reply(local, target), "local-low-confidence")
        else:
            routing["reason"] = "regional-language symptoms answered offline"
        return finish(local["reply"], "local")

    # 3) Answered locally, already in the user's language (offline translation files); low-confidence questions go to
    #    Gemini when online.
    use_gemini = False
    if local.get("clarifying"):
        routing["reason"] = "safety rule / clarifying question handled locally"
    elif mode == "local":
        routing["reason"] = "offline mode — Gemini disabled"
    elif mode == "gemini":
        use_gemini, routing["reason"] = True, "Gemini forced by client"
    elif local["confidence"] < CHAT_THRESHOLD:
        use_gemini, routing["reason"] = True, f"local confidence {local['confidence']:.2f} < {CHAT_THRESHOLD}"
    else:
        routing["reason"] = "local confidence above threshold"
    if use_gemini and gemini.available():
        g = await _gemini_answer(message, target, state, local, routing)
        if g:
            return finish(g["reply"], "gemini", intent=g["intent"], confidence=g["confidence"], red_flag=g["red_flag"],
                          sources=g["sources"])
    elif use_gemini:
        routing["fallback_error"] = "Gemini not configured — returning local answer"
    low = local["confidence"] < CHAT_THRESHOLD and not local.get("clarifying")
    gemini_failed = use_gemini and gemini.available() and "gemini_error_kind" in routing
    if gemini_failed and local.get("no_answer"):
        # the offline engine had no real answer either ("I couldn't find a reliable answer… ask me things like")
        return failed_online(note_only=True)
    reply = local["reply"]
    # 4) Parts that exist only in English (MedQuAD answers): translate online, otherwise add a short note.
    if needs_tr and target != "en":
        tr, err, kind = (await _translate(reply, target, TRANSLATE_TIMEOUT)) if online else (None, "offline", None)
        if tr:
            reply, routing["translated"] = tr, True
        elif kind:  # online, but the online helper failed: say so (not "no internet") and offer a retry
            routing["translation_error"], routing["gemini_error_kind"] = err, kind
            return failed_online(note_only=True)
        else:
            reply = chat_engine.offline_reply(local, target)
            routing["translation_error"] = err
    return finish(reply, "local-low-confidence" if low else "local")


async def _gemini_answer(message: str, target: str, state: chat_engine.ChatState, local: dict, routing: dict) -> dict | None:
    hint = None
    if local.get("ml"):
        hint = "Disease model top-3: " + ", ".join(f"{p['name']} {p['probability']:.2f}" for p in local["ml"]["predictions"][:3])
    try:
        g0 = time.perf_counter()
        data = await gemini.chat(message, target, state.history[:-2], hint)
        routing["gemini_latency_ms"] = round((time.perf_counter() - g0) * 1000, 1)
    except gemini.GeminiUnavailable as e:
        routing["fallback_error"] = str(e)
        routing["gemini_error_kind"] = e.kind
        routing["gemini_latency_ms"] = round((time.perf_counter() - g0) * 1000, 1)
        return None
    reply = str(data.get("reply", "")).strip()
    if not reply:
        routing["fallback_error"] = "empty Gemini reply"
        routing["gemini_error_kind"] = "error"
        return None
    red = bool(data.get("red_flag", False) or local["red_flag"])
    intent = data.get("intent", local["intent"])
    if (red or intent == "EMERGENCY") and "108" not in reply:
        reply += "\n\n108 / 112"  # safety net: emergency numbers always visible as digits
    elif local.get("soft_emergency") is not None and "108" not in reply:
        reply += "\n\n" + T(target, "soft_emergency")  # the intent model leaned to EMERGENCY: keep the 108 line
    return {"reply": reply, "intent": intent, "confidence": data.get("confidence", 0.9), "red_flag": red,
            "sources": ["Gemini (fallback)"] + list(data.get("sources", []))}


# ===========================================================================
# DOCUMENTS (prescriptions + lab reports)
# ===========================================================================
_DUR_RE = re.compile(r"^(\d+)\s+(days|weeks|months)$")


def localise_medicine(m: dict, lang: str) -> dict:
    """Copy of a parsed prescription medicine with frequency / timing / duration / use / caution in `lang`.
    Brand and generic names, strength and all numbers stay as they are; English kept in *_en fields."""
    if not i18n.is_translated(lang):
        return m
    rec = next((r for r in med_kb() if r["generic"] == m.get("genericName")), None)
    dur = m.get("duration") or ""
    mm = _DUR_RE.match(dur)
    return dict(
        m,
        frequency=i18n.rx_phrase("rx_frequency", m.get("frequency") or "", lang),
        timing=i18n.rx_phrase("rx_timing", m.get("timing") or "", lang),
        duration=T(lang, f"dur_{mm.group(2)}", n=mm.group(1)) if mm else dur,
        specialInstructions=i18n.medicine(rec, "caution", lang) if rec else m.get("specialInstructions", ""),
        commonUse=i18n.medicine(rec, "use", lang) if rec else m.get("commonUse", ""),
        frequency_en=m.get("frequency") or "", timing_en=m.get("timing") or "", duration_en=dur,
        specialInstructions_en=m.get("specialInstructions", ""), commonUse_en=m.get("commonUse", ""),
    )


def localise_patient_info(info: dict, lang: str) -> dict:
    g = {"Male": "gender_male", "Female": "gender_female"}.get(info.get("gender") or "")
    return dict(info, gender=T(lang, g), gender_en=info["gender"]) if g else info  # English kept for saved records


def _local_document(data: bytes, mime: str, lang: str, hint: str) -> dict:
    ocr = extract_document(data, mime)
    rx = parse_prescription_text(ocr["lines"])
    tests = extract_tests(ocr["lines"])
    meds = [localise_medicine(m, lang) for m in rx["medicines"]]
    if hint == "prescription":
        is_rx = True
    elif hint == "report":
        is_rx = False
    else:
        is_rx = len(meds) > len(tests) or (len(meds) > 0 and len(tests) <= 1)
    if is_rx:
        conf = round(sum(m["confidence"] for m in meds) / len(meds), 3) if meds else round(ocr["mean_confidence"] * 0.5, 3)
        dt, label, dconf = "PRESCRIPTION", "Medical Prescription", (0.9 if meds else 0.4)
        tests_out = []
    else:
        conf = round(sum(t["confidence"] for t in tests) / len(tests), 3) if tests else round(ocr["mean_confidence"] * 0.5, 3)
        dt, label, dconf = classify_document(tests, ocr["text"])
        tests_out = localise_tests(tests, lang)
    label_en, label = label, document_label(label, lang)
    patient_raw = extract_patient_info(ocr["text"])
    summary = build_summary(tests, lang, patient_raw) if not is_rx else {
        "plainLanguageOverview": T(lang, "rx_overview", n=len(meds)) if meds else T(lang, "rx_none"),
        "withinRangeCount": 0, "needsAttentionCount": 0, "importantCount": 0,
        "whatStandsOut": [{"level": "normal", "text": f"{m['genericName']}: {m['commonUse']}"} for m in meds[:5]],
        "safetyAlert": None,
        "doctorQuestions": [T(lang, "rx_q1"), T(lang, "rx_q2"), T(lang, "rx_q3")],
    }
    pinfo = localise_patient_info(patient_raw, lang)
    if rx["header"].get("patient_name"):
        pinfo["name"] = rx["header"]["patient_name"]
    usable = (meds if is_rx else tests_out)
    return {
        "document_type": dt, "document_type_label": label, "document_type_label_en": label_en, "document_type_confidence": dconf,
        "is_prescription": is_rx, "is_lab_report": (not is_rx) and len(tests_out) > 0,
        "patient_info": pinfo,
        "doctor_info": {"doctorName": rx["header"].get("doctor_name"), "clinicName": rx["header"].get("clinic_name"),
                        "date": rx["header"].get("date") or pinfo.get("date")},
        "medicines": meds, "test_results": tests_out,
        "important_instructions": [m["specialInstructions"] for m in meds[:4]] if is_rx else [],
        "overall_summary": {k: v for k, v in summary.items() if k != "doctorQuestions"},
        "doctor_questions": summary["doctorQuestions"],
        "raw_ocr_text": ocr["text"], "confidence_score": conf,
        "is_low_confidence": conf < DOC_THRESHOLD or not usable,
        "detected_conditions": rx["stated_conditions"] or sorted({re.split(r"[,،]", m["commonUse"])[0].strip() for m in meds}),
        "language": lang,
        "ocr_meta": {k: ocr[k] for k in ("mean_confidence", "word_count", "pages", "source", "latency_ms") if k in ocr},
    }


def _gemini_document_to_schema(data: dict) -> dict:
    """Normalise Gemini output to the same schema the frontend uses (incl. camelCase summary — fixes old bug)."""
    meds = [{
        "id": f"med-{i + 1}", "brandName": m.get("brand_name") or m.get("brandName") or "Unknown",
        "genericName": m.get("generic_name") or m.get("genericName") or "", "dosage": m.get("dosage") or "",
        "frequency": m.get("frequency") or "", "timing": m.get("timing") or "", "duration": m.get("duration") or "",
        "confidence": float(m.get("confidence", 0.85)),
        "specialInstructions": m.get("special_instructions") or m.get("specialInstructions") or "", "page": 1,
    } for i, m in enumerate(data.get("medicines", []))]
    tests = []
    for i, t in enumerate(data.get("test_results", [])):
        v = str(t.get("value", ""))
        mm = re.search(r"[-+]?\d*\.?\d+", v.replace(",", ""))
        tests.append({"id": f"test-{i + 1}", "name": t.get("name") or "Unknown Test", "value": v,
                      "numericValue": float(mm.group()) if mm else None, "unit": t.get("unit") or "",
                      "referenceRange": t.get("reference_range") or t.get("referenceRange") or "Not specified",
                      "status": t.get("status") or "NORMAL", "confidence": float(t.get("confidence", 0.9)), "page": 1,
                      "explanation": t.get("explanation") or ""})
    s = data.get("overall_summary") or {}
    summary = {
        "plainLanguageOverview": s.get("plain_language_overview") or s.get("plainLanguageOverview") or "Analysis completed.",
        "withinRangeCount": s.get("within_range_count", s.get("withinRangeCount", sum(t["status"] == "NORMAL" for t in tests))),
        "needsAttentionCount": s.get("needs_attention_count", s.get("needsAttentionCount", sum(t["status"] == "NEEDS_ATTENTION" for t in tests))),
        "importantCount": s.get("important_count", s.get("importantCount", sum(t["status"] == "CRITICAL" for t in tests))),
        "whatStandsOut": s.get("what_stands_out") or s.get("whatStandsOut") or [],
        "safetyAlert": s.get("safety_alert") or s.get("safetyAlert"),
    }
    di = data.get("doctor_info") or {}
    conf = float(data.get("confidence_score", 0.9))
    dt = data.get("document_type", "UNKNOWN")
    return {
        "document_type": dt, "document_type_label": data.get("document_type_label") or dt.replace("_", " ").title(),
        "document_type_confidence": float(data.get("document_type_confidence", conf)),
        "is_prescription": bool(data.get("is_prescription", dt == "PRESCRIPTION")),
        "is_lab_report": bool(data.get("is_lab_report", dt != "PRESCRIPTION" and bool(tests))),
        "patient_info": data.get("patient_info") or {},
        "doctor_info": {"doctorName": di.get("doctor_name") or di.get("doctorName"),
                        "clinicName": di.get("clinic_name") or di.get("clinicName"), "date": di.get("date")},
        "medicines": meds, "test_results": tests, "important_instructions": data.get("important_instructions", []),
        "overall_summary": summary, "doctor_questions": data.get("doctor_questions", []),
        "raw_ocr_text": data.get("raw_ocr_text", ""), "confidence_score": conf,
        "is_low_confidence": bool(data.get("is_low_confidence", conf < 0.7)),
        "detected_conditions": data.get("detected_conditions", []),
    }


async def route_document(data: bytes, mime: str, lang: str, hint: str = "auto", mode: str = "auto",
                         module: str = "document") -> dict:
    mode = _norm_mode(mode)
    t0 = time.perf_counter()
    local, local_err = None, None
    if mode != "gemini":
        try:
            local = _local_document(data, mime, lang, hint)
        except Exception as e:  # e.g. Tesseract missing, corrupt file
            local_err = str(e)[:200]
    local_ms = (time.perf_counter() - t0) * 1000
    lc = local["confidence_score"] if local else 0.0
    usable = bool(local and not local["is_low_confidence"])

    routing = {"mode": mode, "local_confidence": lc, "threshold": DOC_THRESHOLD, "local_latency_ms": round(local_ms, 1),
               "gemini_available": gemini.available()}
    if local_err:
        routing["local_error"] = local_err
    want_gemini = mode == "gemini" or (mode == "auto" and not usable)
    routing["reason"] = ("Gemini forced by client" if mode == "gemini" else
                         "offline mode — Gemini disabled" if mode == "local" else
                         "local confidence above threshold" if usable else
                         f"local confidence {lc:.2f} < {DOC_THRESHOLD} or nothing extracted")

    if want_gemini and gemini.available():
        prompt = gemini.MEDICAL_DOCUMENT_ANALYZE_PROMPT
        if hint == "prescription":
            prompt += "\nHINT: The user uploaded this file as a PRESCRIPTION."
        elif hint == "report":
            prompt += "\nHINT: The user uploaded this file as a MEDICAL / LAB REPORT."
        prompt += (f"\nPREFERRED LANGUAGE: {gemini.language_name(lang)} — write every explanation, summary, instruction and "
                   "question in this language. Keep medicine names, values, units and numbers exactly as printed.")
        try:
            g0 = time.perf_counter()
            out = _gemini_document_to_schema(await gemini.vision(data, mime, prompt))
            routing["gemini_latency_ms"] = round((time.perf_counter() - g0) * 1000, 1)
            STATS.record(module, "gemini", local_ms + routing["gemini_latency_ms"], fell_back=True)
            out.update(engine="gemini", routing=routing)
            if local:
                out["local_result_preview"] = {"medicines": len(local["medicines"]), "tests": len(local["test_results"]),
                                               "confidence": lc}
            return out
        except gemini.GeminiUnavailable as e:
            routing["fallback_error"] = str(e)
    elif want_gemini:
        routing["fallback_error"] = "Gemini not configured — returning local result"

    if not local:
        raise RuntimeError(local_err or "Local analysis unavailable and Gemini fallback failed")
    STATS.record(module, "local", local_ms, fell_back=want_gemini)
    local.update(engine="local" if usable else "local-low-confidence", routing=routing)
    return local
