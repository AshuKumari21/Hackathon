"""
Offline multilingual health chat (self-trained primary layer).

  message -> reply language -> red-flag safety rules (always first)
          -> deterministic rules (thanks, dosage questions, medicine requests, context follow-ups)
          -> intent classifier -> handler:
               SYMPTOM              -> 30-disease model (+ multi-turn memory); disease list ONLY when confident,
                                       otherwise symptom care advice + follow-up questions
               MEDICINE_REQUEST     -> symptom care (general medicine guidance, never a dose)
               MEDICINE_INFORMATION -> medicine knowledge base (dosage questions: no numbers)
               DIET / FIRST_AID     -> curated guides
               MEDICAL_REPORT       -> lab-value parser
               GENERAL_HEALTH       -> disease KB, wellbeing topics, then a short MedQuAD summary
               THANKS / GREETING    -> short replies
               EMERGENCY            -> only when the intent model is sure (>= EMERGENCY_INTENT_MIN_CONFIDENCE);
                                       otherwise the next most likely intent + one "call 108 if…" line
          -> reply written in the user's language (14 app languages + Hinglish) from the offline translation
             files (backend/ml/i18n.py), English where a translation is missing.

The offline engine fully READS English, Hinglish and Hindi (Devanagari). In the other app languages it recognises
symptom words (text_normalizer maps them to English) — such messages are "partly" understood: the online model answers
them first (services/router.py), and when it is not available they are answered offline in the user's language.
Messages it cannot understand at all get the real reason (online helper busy / unreachable) or, without an online
helper, a request to describe the symptoms more simply.
Text that only exists in English (MedQuAD answers) is flagged `english_only`: the router translates it online,
or adds a short "full translation needs internet" note in the user's language.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import guides
from . import i18n
from .i18n import T
from .knowledge import diseases, find_disease_mention, find_medicines_in_text, medicines
from .models import (INTENT_CONFIDENCE_THRESHOLD, MEDQUAD_SIMILARITY_THRESHOLD, disease_predictor,
                     intent_classifier, medquad, recognise_symptoms)
from .report_analyzer import analyze_text_values
from .safety import MESSAGES as EMERGENCY_MESSAGES
from .safety import SELF_HARM_MESSAGES, check_red_flags, emergency_message
from .text_normalizer import detect_language, normalize_symptom_text

# Every reply language the offline engine writes in: the 14 app languages + Hinglish.
SUPPORTED_REPLY_LANGS = set(i18n.LANGS) | {"hinglish"}
# A local answer at or above this confidence understood the message.
LOCAL_ANSWER_MIN_CONFIDENCE = 0.6
# The intent model alone (safety rules did not fire) must be at least this sure before the full emergency message
# is shown. Below it the message is handled by the next most likely intent plus one "call 108 if…" line.
EMERGENCY_INTENT_MIN_CONFIDENCE = 0.60

# --- deterministic patterns --------------------------------------------------------------------------
_THANKS_RE = re.compile(
    r"^\s*(thank\s*you|thanks|thanku|thank u|thx|ty|ok|okay|okk|ok thanks|okay thanks|ok thank you|got it|great|"
    r"bye|bye bye|goodbye|good bye|see you|take care|dhanyawad|dhanyavad|dhanyavaad|shukriya|theek hai|thik hai|"
    r"accha|achha|acha|ji|ok ji|thank you doctor|thanks doctor|thank you so much|धन्यवाद|शुक्रिया|ठीक है|अच्छा|अलविदा)"
    r"[\s!.🙏]*$", re.IGNORECASE)
_BYE_RE = re.compile(r"\b(bye|goodbye|good bye|see you|take care|अलविदा)\b", re.IGNORECASE)
_MED_WORD_RE = re.compile(
    r"(?<![a-z])(dava|dawa|davai|dawai|dawaai|davaai|medicine|medicines|medication|tablet|tablets|goli|goliyan|syrup)(?![a-z])"
    r"|दवा|दवाई|दवाएँ|दवाएं|गोली", re.IGNORECASE)
_DOSE_RE = re.compile(
    r"kitni\s*(baar|bar|goli|goliyan|tablet|tablets|dose|matra)|kitne\s*(tablet|tablets|goli)|kitna\s*(le|lena|dose)|"
    r"kitni\s*(le|leni|lu|lun)|dose\s*kya|kya\s*dose|dosage|\bdose\s+of\b|what\s+is\s+the\s+dose|"
    r"how\s+many\s+(tablets|pills|times|capsules|doses)|"
    r"how\s+much\s+(should|can|do)\s+i\s+take|how\s+often|maximum\s+dose|कितनी\s*बार|कितनी\s*गोली|कितनी\s*खुराक|खुराक\s*क्या",
    re.IGNORECASE)
_FOLLOW_DURATION_RE = re.compile(
    r"kitne\s*din|kab\s*tak|kitna\s*(time|samay|waqt)|th(ee|i)k\s*ho(ga|gi|ne)|how\s+long|how\s+many\s+days|recover|"
    r"कितने\s*दिन|कब\s*तक|ठीक\s*हो", re.IGNORECASE)
_FOLLOW_DIET_RE = re.compile(
    r"kya\s*kha(ye|yen|en|u|na|ein)|kya\s*na\s*kha|isme\s*kya|what\s+(to|should\s+i|can\s+i)\s+eat|\bdiet\b|\bfood\b|parhez|"
    r"क्या\s*खा|परहेज", re.IGNORECASE)
_FOLLOW_DOCTOR_RE = re.compile(
    r"(kaun|kon|konsa|kaunsa|kaun\s*sa|kis)\s*(doctor|specialist)|which\s+(doctor|specialist)|what\s+(doctor|specialist)|"
    r"kise\s*dikha|kisko\s*dikha|\bspecialist\b|किस\s*डॉक्टर|कौन\s*से\s*डॉक्टर", re.IGNORECASE)
_GENERIC_GREETING_MAX_WORDS = 4


@dataclass
class ChatState:
    symptom_messages: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    last_intent: str | None = None
    # Conversation context for follow-ups ("kitne din me theek hoga?", "isme kya khaye?", "which doctor?")
    last_disease: str | None = None
    last_medicine: str | None = None
    last_symptoms: list[str] = field(default_factory=list)  # SYMPTOM_CARE keys

    def clear_symptoms(self):
        self.symptom_messages.clear()
        self.last_symptoms = []


# ---------------------------------------------------------------------------
# Language
# ---------------------------------------------------------------------------
def resolve_language(ui_lang: str | None, reply_language: str | None, text: str) -> str:
    """Language the reply must be in.
    - reply_language set to a code (chat-language selector): use it.
    - reply_language == 'auto': the language the user wrote in.
    - no reply_language (older clients): script of the message wins; plain English follows the app language."""
    rl = (reply_language or "").strip().lower()
    if rl and rl != "auto" and rl in SUPPORTED_REPLY_LANGS:
        return rl
    det = detect_language(text)
    if rl == "auto":
        if det == "hi" and ui_lang == "bho":
            return "bho"  # Bhojpuri and Hindi share the Devanagari script: a Bhojpuri user is answered in Bhojpuri
        return det if det in SUPPORTED_REPLY_LANGS else "en"
    if det in ("hi", "hinglish"):
        return "bho" if det == "hi" and ui_lang == "bho" else det
    lang = (ui_lang or "en") if det == "en" else det
    return lang if lang in SUPPORTED_REPLY_LANGS else "en"


def _bullets(items: list[str]) -> str:
    return "\n".join(f"• {x}" for x in items)


def _first_sentences(text: str, n: int = 2, max_chars: int = 420) -> str:
    parts = re.split(r"(?<=[.!?।۔])\s+", text.strip())
    out = " ".join(parts[:n]).strip()
    if len(out) > max_chars:
        out = out[:max_chars].rsplit(" ", 1)[0] + "…"
    return out


def _dname(d: dict, lang: str) -> str:
    return i18n.disease(d, "name", lang)


# ---------------------------------------------------------------------------
# Symptom care (used for unclear symptom messages and medicine requests)
# ---------------------------------------------------------------------------
def _care_reply(keys: list[str], lang: str, *, ask: bool, consult: bool, generic_note: bool = False) -> str:
    keys = keys[:2]
    entries = [i18n.care(c, lang) for c in keys]
    title = T(lang, "care_title", names=T(lang, "and").join(e["name"] for e in entries))
    if generic_note:
        title = T(lang, "generic_note") + "\n\n" + title
    care = entries[0]["care"][:3] if len(entries) == 1 else entries[0]["care"][:2] + entries[1]["care"][:1]
    meds: list[str] = []
    for e in entries:
        for line in [e["otc"], e["caution"][0]]:
            if line not in meds:
                meds.append(line)
    meds = meds[:3]
    last = entries[-1]["doctor"].rstrip()
    end = last[-1] if last[-1:] in (".", "।", "۔") else "."  # keep the language's own full stop
    doctor = "; ".join(e["doctor"].rstrip().rstrip(".।۔") for e in entries) + end
    parts = [title, _bullets(care), _bullets(meds), f"{T(lang, 'see_doctor_if')} {doctor}"]
    if consult:
        parts.append(T(lang, "consult"))
    if ask:
        if "fever" in keys or len(keys) >= 2 or generic_note:
            # Triage questions: duration, fever height, and the signs that separate dengue / malaria / UTI / chest infection.
            qs = [T(lang, "triage_q1"), T(lang, "triage_q2") if "fever" in keys else T(lang, "triage_no_fever"),
                  T(lang, "triage_q3")]
        else:
            qs = entries[0]["ask"][:3]
        parts.append(T(lang, "guide_better") + "\n" + _bullets(qs))
    parts.append(T(lang, "disclaimer"))
    return "\n\n".join(parts)


def _ask_more(lang: str, known: list[str]) -> str:
    head = T(lang, "noted", symptoms=", ".join(i18n.symptom(s, lang) for s in known)) if known else T(lang, "tell_more")
    qs = _bullets([T(lang, "ask_more_1"), T(lang, "ask_more_2"), T(lang, "ask_more_3")])
    return f"{head}\n\n{qs}\n\n{T(lang, 'disclaimer')}"


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------
def _greeting(lang):
    return dict(reply=T(lang, "greeting"), intent="GREETING", confidence=0.95, sources=["SwasthyaSaaS"])


def _thanks(text, lang):
    txt = T(lang, "bye") if _BYE_RE.search(text) else T(lang, "thanks")
    return dict(reply=txt, intent="THANKS", confidence=0.95, sources=["SwasthyaSaaS"])


def _symptom(text, lang, state: ChatState):
    state.symptom_messages.append(text)
    combined = " . ".join(state.symptom_messages[-3:])
    res = disease_predictor().predict(combined)
    preds = res["predictions"]
    care_keys = guides.care_keys_for(res["matched_symptoms"], combined)
    state.last_symptoms = care_keys
    if res["needs_more_info"] or not res["is_confident"]:
        state.last_disease = None  # the conversation is now about these symptoms
        # Never a disease list here: care advice for what we recognised, plus 2–3 follow-up questions.
        # several symptoms, but all of them common ones (fever + headache) -> say why no condition is named
        only_generic = res["needs_more_info"] and len(res["matched_symptoms"]) >= 2
        reply = (_care_reply(care_keys, lang, ask=True, consult=False, generic_note=only_generic) if care_keys
                 else _ask_more(lang, res["matched_symptoms"]))
        return dict(reply=reply, intent="SYMPTOM", confidence=0.72, sources=["SwasthyaSaaS symptom care"],
                    clarifying=True, ml=res)

    top = diseases()[preds[0]["id"]]
    state.last_disease = top["id"]
    others = [_dname(diseases()[p["id"]], lang) for p in preds[1:3] if p["probability"] >= 0.05]
    head = T(lang, "closest_match", name=_dname(top, lang))
    if others:
        head += "\n" + T(lang, "other_possibilities", names=", ".join(others))
    reply = (f"{head}\n\n{_first_sentences(i18n.disease(top, 'desc', lang))}\n\n{T(lang, 'what_you_can_do')}\n"
             f"{_bullets(i18n.disease(top, 'care', lang)[:3])}\n\n{T(lang, 'see_doctor_urgently')}\n"
             f"{_bullets(i18n.disease(top, 'urgent', lang)[:3])}\n\n"
             f"{T(lang, 'doctor_to_see', specialist=i18n.disease(top, 'specialist', lang))}\n\n{T(lang, 'disclaimer')}")
    return dict(reply=reply, intent="SYMPTOM", confidence=round(preds[0]["probability"], 3),
                sources=["SwasthyaSaaS 30-disease model"], ml=res)


def _medicine_request(text, lang, state: ChatState, care_keys: list[str], disease: dict | None):
    """'dava suggest karo', 'bukhar ki dawa', 'medicine for headache' — general guidance, never a dose."""
    if not care_keys and disease is None and state.last_symptoms:
        care_keys = state.last_symptoms
    if care_keys:
        state.last_symptoms = care_keys
        state.last_disease = None
        return dict(reply=_care_reply(care_keys, lang, ask=False, consult=True), intent="MEDICINE_REQUEST",
                    confidence=0.85, sources=["SwasthyaSaaS symptom care"])
    if disease is not None:
        state.last_disease = disease["id"]
        txt = T(lang, "med_for_disease", name=_dname(disease, lang))
        spec = T(lang, "doctor_to_see", specialist=i18n.disease(disease, "specialist", lang))
        return dict(reply=f"{txt}\n\n{T(lang, 'meanwhile')}\n{_bullets(i18n.disease(disease, 'care', lang)[:3])}\n\n{spec}\n\n"
                          f"{T(lang, 'consult')}",
                    intent="MEDICINE_REQUEST", confidence=0.85, sources=["SwasthyaSaaS disease knowledge base"])
    return dict(reply=f"{T(lang, 'which_problem')}\n\n{T(lang, 'consult')}", intent="MEDICINE_REQUEST", confidence=0.8,
                sources=["SwasthyaSaaS"], clarifying=True)


def _medicine(hits, text, lang, state: ChatState, dosage: bool = False):
    """Medicine information. For dosage questions: explain the medicine, no numbers at all."""
    state.last_medicine = hits[0][0]["generic"]
    blocks = []
    for rec, _name in hits[:2]:
        # drug class is an English technical label -> shown only in English replies
        title = f"**{rec['generic']}** ({rec['drug_class']})" if lang in ("en", "hinglish") else f"**{rec['generic']}**"
        lines = [title, "• " + T(lang, "used_for", use=i18n.medicine(rec, "use", lang))]
        if not dosage:
            lines.append("• " + T(lang, "common_brands", brands=", ".join(rec["brands"][:4])))
        caution = i18n.medicine(rec, "caution", lang)
        if not (dosage and re.search(r"\d", caution)):
            lines.append("• " + T(lang, "caution", text=caution))
        blocks.append("\n".join(lines))
    tail = T(lang, "dose_tail") if dosage else T(lang, "med_tail")
    two = len(hits) >= 2 and any(w in text.lower() for w in ["with", "saath", "sath", "together", "साथ", " aur ", " and "])
    if two:
        tail = T(lang, "interaction_note") + " " + tail
    return dict(reply="\n\n".join(blocks) + "\n\n" + tail, intent="MEDICINE_INFORMATION",
                confidence=0.6 if two else 0.9, sources=["SwasthyaSaaS medicine knowledge base"], dosage_question=dosage)


def _diet_for_disease(d: dict, lang: str, state: ChatState):
    if d["id"] not in guides.DIET:
        return None
    state.last_disease = d["id"]
    h = T(lang, "diet_tips_for", name=_dname(d, lang))
    return dict(reply=f"{h}\n{_bullets(i18n.diet(d['id'], lang)[:5])}\n\n{T(lang, 'disclaimer')}", intent="DIET",
                confidence=0.88, sources=["SwasthyaSaaS diet guide"])


def _diet(text, lang, state: ChatState):
    d = find_disease_mention(text)
    if d:
        return _diet_for_disease(d, lang, state)
    topic = guides.find_health_topic(text)
    if topic:
        return _topic_reply(topic, lang)
    return None


def _first_aid(text, lang):
    g = guides.find_first_aid(text)
    if not g:
        return None
    return dict(reply=f"{T(lang, 'first_aid_steps')}\n{_bullets(i18n.first_aid(g['id'], lang)[:5])}\n\n{T(lang, 'first_aid_call')}",
                intent="FIRST_AID", confidence=0.9, sources=["SwasthyaSaaS first-aid guide"])


def _report(text, lang):
    tests = analyze_text_values(text)
    if not tests:
        return dict(reply=T(lang, "report_upload_hint"), intent="MEDICAL_REPORT", confidence=0.7,
                    sources=["SwasthyaSaaS report analyzer"])
    status_key = {"NORMAL": "status_normal", "NEEDS_ATTENTION": "status_outside", "CRITICAL": "status_far"}
    rows = []
    for t in tests[:6]:
        name, expl = i18n.lab_test(t["name"], t["explanation"], lang)
        rows.append(f"• **{name}**: {t['value']} {t['unit']} — {T(lang, status_key[t['status']])} ({t['referenceRange']}). {expl}")
    crit = any(t["status"] == "CRITICAL" for t in tests)
    return dict(reply="\n".join(rows) + "\n\n" + T(lang, "report_note"), intent="MEDICAL_REPORT", confidence=0.88,
                red_flag=crit, sources=["SwasthyaSaaS report analyzer"])


def _disease_info(d: dict, lang: str, state: ChatState):
    state.last_disease = d["id"]
    spec = T(lang, "doctor_to_see", specialist=i18n.disease(d, "specialist", lang))
    return dict(reply=f"**{_dname(d, lang)}**: {_first_sentences(i18n.disease(d, 'desc', lang))}\n\n{T(lang, 'key_steps')}\n"
                      f"{_bullets(i18n.disease(d, 'care', lang)[:4])}\n\n{spec}\n\n{T(lang, 'disclaimer')}",
                intent="GENERAL_HEALTH", confidence=0.85, sources=["SwasthyaSaaS disease knowledge base"])


def _topic_reply(topic: tuple[str, dict], lang: str):
    t = i18n.topic(topic[0], lang)
    return dict(reply=f"**{t['name']}**\n{_bullets(t['lines'])}\n\n{T(lang, 'disclaimer')}", intent="GENERAL_HEALTH",
                confidence=0.85, sources=["SwasthyaSaaS wellbeing guide"])


def _general(text, lang, state: ChatState):
    d = find_disease_mention(text)
    if d:
        return _disease_info(d, lang, state)
    topic = guides.find_health_topic(text)
    if topic:
        return _topic_reply(topic, lang)
    norm, _ = normalize_symptom_text(text)
    hits = medquad().search(norm, k=3)
    best = hits[0]
    if best["score"] < MEDQUAD_SIMILARITY_THRESHOLD:
        # Never just "I'm not confident": a safe answer with example questions (online, Gemini answers instead).
        examples = _bullets([f'"{T(lang, f"example_{i}")}"' for i in range(1, 5)])
        return dict(reply=f"{T(lang, 'no_offline_answer')}\n{examples}\n\n{T(lang, 'urgent_call')}", intent="GENERAL_HEALTH",
                    confidence=round(best["score"], 3), sources=["SwasthyaSaaS"], retrieval=hits, no_answer=True)
    # Summarise the MedQuAD answer: at most 3 sentences, never the raw paragraph. The source is English only.
    summary = _first_sentences(best["answer"], n=3, max_chars=480)
    topic_name = re.sub(r"^\s*what (is|are) (\(are\) )?", "", best["question"], flags=re.IGNORECASE).rstrip(" ?")
    conf = min(0.9, 0.45 + best["score"])
    if lang != "en":
        conf = min(conf, 0.55)  # English source for a non-English user -> answered in their language online
    return dict(reply=f"**{topic_name}**\n{summary}\n\n{T(lang, 'disclaimer')}", intent="GENERAL_HEALTH",
                confidence=round(conf, 3), sources=[f"MedQuAD ({best['source']})", best.get("url") or "NIH"],
                retrieval=hits, english_only=lang != "en")


# --- context follow-ups ----------------------------------------------------------------------------
def _followup(kind: str, lang: str, state: ChatState):
    if state.last_disease:
        d = diseases()[state.last_disease]
        name = _dname(d, lang)
        if kind == "diet":
            return _diet_for_disease(d, lang, state) or dict(
                reply=f"**{name}**\n{_bullets(i18n.disease(d, 'care', lang)[:4])}\n\n{T(lang, 'disclaimer')}", intent="DIET",
                confidence=0.8, sources=["SwasthyaSaaS disease knowledge base"])
        if kind == "doctor":
            txt = T(lang, "see_specialist", name=name, specialist=i18n.disease(d, "specialist", lang))
            if "general physician" not in d["specialist"].lower():
                txt += " " + T(lang, "gp_can_refer")
            return dict(reply=txt, intent="GENERAL_HEALTH", confidence=0.85, sources=["SwasthyaSaaS disease knowledge base"])
        # duration
        return dict(reply=f"{T(lang, 'recovery', name=name)}\n\n{T(lang, 'see_doctor_urgently')}\n"
                          f"{_bullets(i18n.disease(d, 'urgent', lang)[:3])}\n\n{T(lang, 'disclaimer')}",
                    intent="GENERAL_HEALTH", confidence=0.8, sources=["SwasthyaSaaS disease knowledge base"])
    if state.last_symptoms:
        c = i18n.care(state.last_symptoms[0], lang)
        name = c["name"]
        if kind == "diet":
            return dict(reply=f"{T(lang, 'what_to_eat', name=name)}\n{_bullets(c['food'])}\n\n{T(lang, 'disclaimer')}",
                        intent="DIET", confidence=0.8, sources=["SwasthyaSaaS symptom care"])
        if kind == "doctor":
            return dict(reply=T(lang, "gp_first", name=name), intent="GENERAL_HEALTH", confidence=0.85,
                        sources=["SwasthyaSaaS symptom care"])
        return dict(reply=f"{T(lang, 'how_long', name=name)}\n\n{T(lang, 'see_doctor_if')} {c['doctor']}\n\n{T(lang, 'disclaimer')}",
                    intent="GENERAL_HEALTH", confidence=0.8, sources=["SwasthyaSaaS symptom care"])
    return None


def _understood_partly(text: str) -> bool:
    """A message in another script is understood offline when symptom words in it were recognised."""
    return bool(recognise_symptoms(text))


def _add_soft_emergency_line(reply: str, lang: str) -> str:
    """One 'call 108 if…' line, placed before the disclaimer when there is one."""
    line, disc = T(lang, "soft_emergency"), T(lang, "disclaimer")
    if reply.endswith(disc):
        return reply[: -len(disc)] + line + "\n\n" + disc
    return f"{reply}\n\n{line}"


# ---------------------------------------------------------------------------
def _route(text: str, lang: str, state: ChatState) -> dict:
    low = text.lower().strip()
    symptoms = recognise_symptoms(text)
    care_keys = guides.care_keys_for(symptoms, text)
    meds = find_medicines_in_text(text)
    disease = find_disease_mention(text)
    new_topic = bool(symptoms or meds or disease or care_keys)

    # 1. Short thanks / ok / bye -> short reply (not the welcome message)
    if _THANKS_RE.match(low):
        return _thanks(low, lang)
    # 2. Dosage questions -> explain the medicine, no numbers
    is_dose = bool(_DOSE_RE.search(low))
    if is_dose and meds:
        return _medicine(meds, text, lang, state, dosage=True)
    if is_dose and state.last_medicine and not new_topic:
        rec = next((m for m in medicines() if m["generic"] == state.last_medicine), None)
        if rec:
            return _medicine([(rec, rec["generic"].lower())], text, lang, state, dosage=True)
    # 3. Medicine requests without a named medicine -> symptom care + consult line
    if _MED_WORD_RE.search(text) and not meds:
        return _medicine_request(text, lang, state, care_keys, disease)
    # 4. Context follow-ups about the last disease / symptom
    if not new_topic and (state.last_disease or state.last_symptoms):
        for kind, rx in (("duration", _FOLLOW_DURATION_RE), ("diet", _FOLLOW_DIET_RE), ("doctor", _FOLLOW_DOCTOR_RE)):
            if rx.search(text):
                out = _followup(kind, lang, state)
                if out:
                    out["followup"] = kind
                    return out

    # 5. Intent classifier + rule overrides
    top = intent_classifier().predict_top(text, 2)
    intent, iconf = top[0]
    soft_emergency = None
    if intent == "EMERGENCY" and iconf < EMERGENCY_INTENT_MIN_CONFIDENCE:
        # Only the intent model thinks this is an emergency (the safety rules already ran and did not fire), and it is
        # unsure: answer by the next most likely intent and add one "call 108 if…" line instead of the full alarm.
        soft_emergency = round(iconf, 3)
        intent, iconf = top[1] if len(top) > 1 else ("GENERAL_HEALTH", iconf)
        if intent == "EMERGENCY":  # defensive: never re-enter the full alarm through the fallback
            intent = "SYMPTOM" if symptoms else "GENERAL_HEALTH"
        if intent == "MEDICINE_REQUEST" and symptoms:
            intent = "SYMPTOM"  # no medicine word (real medicine requests are caught by rule 3 above)
    if len(symptoms) >= 2 and intent in ("GENERAL_HEALTH", "GREETING", "DIET", "THANKS"):
        intent = "SYMPTOM"
    if meds and intent in ("GENERAL_HEALTH", "SYMPTOM", "GREETING", "MEDICINE_REQUEST") and len(symptoms) < 2:
        intent = "MEDICINE_INFORMATION"
    if state.last_intent in ("SYMPTOM", "MEDICINE_REQUEST") and symptoms and intent in ("GENERAL_HEALTH", "GREETING", "THANKS"):
        intent = "SYMPTOM"  # follow-up answer to a clarifying question
    if intent in ("GREETING", "THANKS") and (disease or symptoms or len(low.split()) > _GENERIC_GREETING_MAX_WORDS or soft_emergency):
        intent = "SYMPTOM" if symptoms and not disease else "GENERAL_HEALTH"
    if intent == "SYMPTOM" and not symptoms and disease:
        intent = "GENERAL_HEALTH"
    # Other scripts (Gujarati, Tamil, …): offline only the symptom words are understood (not words like "medicine"),
    # so answer as symptoms — care advice plus follow-up questions.
    if symptoms and detect_language(text) not in ("en", "hinglish", "hi") and intent != "EMERGENCY":
        intent = "SYMPTOM"

    handlers = {
        "GREETING": lambda: _greeting(lang),
        "THANKS": lambda: _thanks(low, lang),
        "SYMPTOM": lambda: _symptom(text, lang, state),
        "MEDICINE_REQUEST": lambda: _medicine_request(text, lang, state, care_keys, disease),
        "MEDICINE_INFORMATION": lambda: _medicine(meds, text, lang, state) if meds else None,
        "DIET": lambda: _diet(text, lang, state),
        "FIRST_AID": lambda: _first_aid(text, lang),
        "MEDICAL_REPORT": lambda: _report(text, lang),
        "GENERAL_HEALTH": lambda: _general(text, lang, state),
        "EMERGENCY": lambda: dict(reply=emergency_message(lang), intent="EMERGENCY", confidence=0.9,
                                  red_flag=True, sources=["SwasthyaSaaS intent model"],
                                  prelocalized=lang in EMERGENCY_MESSAGES or lang == "bho"),
    }
    out = handlers.get(intent, handlers["GENERAL_HEALTH"])() or _general(text, lang, state)
    out["intent_confidence"] = round(iconf, 3)
    if iconf < INTENT_CONFIDENCE_THRESHOLD and out.get("confidence", 0) > 0.6 and out["intent"] not in ("SYMPTOM", "MEDICINE_REQUEST"):
        out["confidence"] = 0.55
    if soft_emergency is not None:
        out["reply"] = _add_soft_emergency_line(out["reply"], lang)
        out["soft_emergency"] = soft_emergency  # the intent model's EMERGENCY probability
    return out


def respond(text: str, target_lang: str, state: ChatState) -> dict:
    """Local answer, written in `target_lang` (see resolve_language) — English where a translation is missing."""
    lang = target_lang if target_lang in SUPPORTED_REPLY_LANGS else "en"

    flags = check_red_flags(text)
    if flags["is_emergency"]:
        # Ready-made message in the user's own language from safety.py (works offline, instantly).
        table = SELF_HARM_MESSAGES if flags["self_harm"] else EMERGENCY_MESSAGES
        out = dict(reply=emergency_message(lang, flags["self_harm"]), intent="EMERGENCY", confidence=0.99,
                   red_flag=True, sources=["SwasthyaSaaS safety rules"], safety=flags,
                   prelocalized=lang in table or lang == "bho")  # ready-made in safety.py (bho has its own since Nov 2026)
    else:
        out = _route(text, lang, state)

    # Clear remembered symptoms when the topic changes (keep them for symptom / medicine talk and follow-ups).
    if out["intent"] not in ("SYMPTOM", "MEDICINE_REQUEST", "MEDICINE_INFORMATION") and not out.get("followup"):
        state.clear_symptoms()
    if out["intent"] in ("EMERGENCY", "FIRST_AID", "MEDICAL_REPORT", "GREETING"):
        state.last_disease = None

    out.setdefault("red_flag", False)
    out.setdefault("english_only", False)
    det = detect_language(text)
    out["language"] = target_lang
    out["local_language"] = lang
    out["detected_language"] = det
    out["needs_translation"] = bool(out["english_only"]) or (out["intent"] == "EMERGENCY" and not out.get("prelocalized", True))
    # How well can the offline engine read this message?
    # - fully: English / Hinglish, or Hindi (Marathi is also written in Devanagari, so not with Marathi chosen)
    # - partly: other scripts where symptom words were recognised (text_normalizer maps them to English) — answered
    #   offline when the online model is not available
    # - not at all: everything else — the online model answers, or the user is asked to say it more simply
    fully = det in ("en", "hinglish") or (det == "hi" and target_lang != "mr")
    out["partial"] = not fully and _understood_partly(text)
    out["readable"] = fully or out["partial"]
    state.last_intent = out["intent"]
    state.history.append({"role": "user", "message": text})
    state.history.append({"role": "assistant", "message": out["reply"]})
    state.history[:] = state.history[-20:]
    return out


def offline_reply(local: dict, target_lang: str) -> str:
    """What the user sees when no online model is available (or it failed).
    - Emergency text always stays first and complete.
    - A message the offline engine could not read -> ask (in their language) to write in English / Hindi / Hinglish.
    - English-only content -> the local answer plus a short "full translation needs internet" note."""
    if local["intent"] == "EMERGENCY":
        if local.get("prelocalized", True) or target_lang == "en":
            return local["reply"]
        return f"{local['reply']}\n\n{T(target_lang, 'note_translation')}"
    if not local.get("readable", True):
        return T(target_lang, "ask_again")
    if local.get("english_only"):
        return f"({T(target_lang, 'note_translation')})\n\n{local['reply']}"
    return local["reply"]
