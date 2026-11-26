"""
SwasthyaSaaS — BharatAI Healthcare API (hybrid edition)

Self-trained models are the PRIMARY layer; Google Gemini is only a FALLBACK
for low-confidence or unsupported cases (PDF slide 10).

Run (from project root):   uvicorn backend.main:app --reload --port 8000
"""
from __future__ import annotations

import base64
import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # allow `from ml import ...` when run as backend.main

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")  # before ML imports so TESSERACT_CMD etc. apply

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.responses import JSONResponse, Response  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from ml import checkup, guides, i18n, knowledge  # noqa: E402
from ml.i18n import T  # noqa: E402
from ml.models import disease_predictor, load_metrics, warmup  # noqa: E402
from ml.ocr_engine import tesseract_available  # noqa: E402
from ml.safety import check_red_flags, emergency_message  # noqa: E402
from services import gemini_service as gemini  # noqa: E402
from services import router  # noqa: E402
from services import care, voice  # noqa: E402
from ml.reminders import suggest_times  # noqa: E402
from ml import quick_checks  # noqa: E402

MODEL_STATUS: dict = {}


@asynccontextmanager
async def lifespan(_app):
    MODEL_STATUS.update(warmup())
    print(f"[STARTUP] Local models: {MODEL_STATUS}")
    print(f"[STARTUP] Tesseract OCR: {'available' if tesseract_available() else 'NOT installed'}")
    print(f"[STARTUP] Gemini fallback: {'configured' if gemini.available() else 'not configured (offline-only)'}")
    yield


app = FastAPI(title="SwasthyaSaaS Hybrid Healthcare API", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

MAX_UPLOAD_BYTES = 12 * 1024 * 1024
ALLOWED_MIMES = {"image/jpeg", "image/png", "image/webp", "image/heic", "application/pdf"}


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    language: str = "hi"          # app interface language (hint for plain-English messages)
    conversation_id: str = "default"
    mode: str = "auto"  # auto | local | gemini
    # Chat language chosen in the assistant: "auto" or en / hinglish / hi / bn / ta / te / mr / gu / kn / ml / pa / or / as / ur / bho.
    reply_language: str | None = None


class PrescriptionScanRequest(BaseModel):
    base64_image: str
    mime_type: str = "image/jpeg"
    language: str = "hi"
    mode: str = "auto"


class MedicalDocumentAnalyzeRequest(BaseModel):
    base64_image: str
    mime_type: str = "image/jpeg"
    language: str = "hi"
    document_hint: str = "auto"
    mode: str = "auto"


class UrgencyRequest(BaseModel):
    symptoms: list[str] = Field(default_factory=list, max_length=60)   # English symptom phrases (check-up keys)
    text: str = Field("", max_length=2000)                             # "describe in your own words"
    days: int | None = Field(None, ge=0, le=3650)
    severity: str | None = None    # mild | moderate | severe
    age_group: str | None = None   # child | adult | older
    red_flags: dict[str, bool] = Field(default_factory=dict)  # breathing, chest_pain, confusion, bleeding, baby_fever
    condition: str | None = None   # id of the closest match, only when the model is sure
    language: str = "en"


class ReminderMedicine(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    frequency: str = Field("", max_length=200)   # as read from the prescription, e.g. "Twice daily (BD)" or "1-0-1"


class ReminderSuggestRequest(BaseModel):
    medicines: list[ReminderMedicine] = Field(..., min_length=1, max_length=30)


class RecordRenderRequest(BaseModel):
    type: str                      # prescription | report
    data: dict                     # the saved (language-neutral) record data
    language: str = "en"


class QuickCheckRequest(BaseModel):
    systolic: float | None = None      # bp
    diastolic: float | None = None     # bp
    value: float | None = None         # sugar, mg/dL
    timing: str | None = None          # sugar: fasting | after_meal
    height_cm: float | None = None     # bmi
    weight_kg: float | None = None     # bmi


class VoiceSpeakRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)  # only the first ~600 characters are read aloud
    language: str = "en"


class VoiceTranscribeRequest(BaseModel):
    audio: str = Field(..., min_length=10, max_length=6_000_000)  # base64 recording (max 30 seconds)
    mime_type: str = "audio/webm"
    language: str = "en"


class DiseasePredictRequest(BaseModel):
    symptoms: str = Field(..., min_length=2, max_length=2000)
    language: str = "en"
    top_k: int = Field(5, ge=1, le=10)


def _decode(b64: str, mime: str) -> bytes:
    if mime not in ALLOWED_MIMES:
        raise HTTPException(400, f"Unsupported MIME type '{mime}'. Supported: {sorted(ALLOWED_MIMES)}")
    try:
        if "," in b64[:100]:
            b64 = b64.split(",", 1)[1]
        data = base64.b64decode(b64)
    except Exception:
        raise HTTPException(400, "Invalid base64 data.")
    if len(data) < 100:
        raise HTTPException(400, "File is too small to be a valid image/PDF.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File is larger than 12 MB.")
    return data


# ---------------------------------------------------------------------------
# Status & metrics
# ---------------------------------------------------------------------------
@app.get("/api/health/status")
async def health_status():
    return {
        "status": "ok",
        "architecture": "self-trained primary + Gemini fallback",
        "local_models": MODEL_STATUS,
        "ocr_engine": "tesseract" if tesseract_available() else None,
        "gemini_key_configured": gemini.available(),
        "model": gemini.GEMINI_MODEL if gemini.available() else None,
        "thresholds": {"chat": router.CHAT_THRESHOLD, "document": router.DOC_THRESHOLD},
        "message": "Ready (hybrid)" if gemini.available() else "Ready (offline — local models only)",
    }


@app.get("/api/ml/metrics")
async def ml_metrics():
    return load_metrics()


@app.get("/api/system/stats")
async def system_stats():
    return router.STATS.snapshot()


@app.get("/api/ml/diseases")
async def list_diseases(language: str = "en"):
    lang = i18n.norm(language)
    return [{"id": d["id"], "name": d["name_en"], "name_hi": d["name_hi"], "display_name": i18n.disease(d, "name", lang),
             "specialist": d["specialist"], "specialist_display": i18n.disease(d, "specialist", lang),
             "public_dataset": bool(d["kaggle"] or d["s2d"])} for d in knowledge.diseases().values()]


# ---------------------------------------------------------------------------
# Disease prediction (fully local)
# ---------------------------------------------------------------------------
@app.post("/api/ml/predict-disease")
async def predict_disease(req: DiseasePredictRequest):
    """All text comes back in req.language (English where a translation is missing). English names stay in
    `name` / `specialist`; the translated ones are `display_name` / `specialist_display`."""
    lang = i18n.norm(req.language)
    flags = check_red_flags(req.symptoms)
    res = disease_predictor().predict(req.symptoms, top_k=req.top_k)
    kb = knowledge.diseases()
    for p in res["predictions"]:
        d = kb[p["id"]]
        p["display_name"] = i18n.disease(d, "name", lang)
        p["specialist_display"] = i18n.disease(d, "specialist", lang)
    top = kb[res["predictions"][0]["id"]]
    res["top_info"] = {"name": i18n.disease(top, "name", lang), "description": i18n.disease(top, "desc", lang),
                       "self_care": i18n.disease(top, "care", lang), "urgent_signs": i18n.disease(top, "urgent", lang),
                       "specialist": i18n.disease(top, "specialist", lang), "specialist_en": top["specialist"]}
    res["red_flag"] = flags["is_emergency"]
    res["language"] = lang
    res["matched_symptoms_display"] = [i18n.symptom(s, lang) for s in res["matched_symptoms"]]
    # Not enough (or only common) symptoms: no disease is named — give care advice and follow-up questions instead.
    res["symptom_care"] = []
    res["follow_up_questions"] = []
    if res["needs_more_info"]:
        for key in guides.care_keys_for(res["matched_symptoms"], req.symptoms)[:2]:
            c = i18n.care(key, lang)
            res["symptom_care"].append({"key": key, "name": c["name"], "care": c["care"], "medicines": c["otc"],
                                        "caution": c["caution"][0], "see_doctor_if": c["doctor"]})
        res["follow_up_questions"] = [T(lang, "triage_q1"), T(lang, "triage_q2"), T(lang, "triage_q3")]
    if flags["is_emergency"]:
        res["emergency_message"] = emergency_message(lang, flags["self_harm"])
    res["engine"] = "local"
    router.STATS.record("disease", "local", res["latency_ms"])
    return res


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------
@app.post("/api/health/chat")
async def chat(req: ChatRequest):
    return await router.route_chat(req.message, req.language, req.conversation_id, req.mode, req.reply_language)


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------
@app.post("/api/health/analyze-document")
async def analyze_document(req: MedicalDocumentAnalyzeRequest):
    data = _decode(req.base64_image, req.mime_type)
    try:
        return await router.route_document(data, req.mime_type, req.language, req.document_hint, req.mode)
    except RuntimeError as e:
        raise HTTPException(503, str(e))


@app.post("/api/health/scan-prescription")
async def scan_prescription(req: PrescriptionScanRequest):
    data = _decode(req.base64_image, req.mime_type)
    try:
        r = await router.route_document(data, req.mime_type, req.language, "prescription", req.mode, module="prescription")
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    note = None
    if r.get("is_low_confidence"):
        note = T(req.language, "rx_unclear")
    return {
        "is_prescription": r["is_prescription"] and (bool(r["medicines"]) or r["engine"] == "gemini"),
        "patient_name": r["patient_info"].get("name"),
        "clinic_name": r["doctor_info"].get("clinicName") or r["doctor_info"].get("doctorName"),
        "date": r["doctor_info"].get("date"),
        "raw_ocr_text": r["raw_ocr_text"], "confidence_score": r["confidence_score"],
        "is_low_confidence": r["is_low_confidence"], "detected_conditions": r.get("detected_conditions", []),
        "medicines": r["medicines"], "pharmacist_note": note, "engine": r["engine"], "routing": r["routing"],
    }


# ---------------------------------------------------------------------------
# Health check-up (guided) and Medicine search
# ---------------------------------------------------------------------------
@app.get("/api/checkup/symptoms")
async def checkup_symptoms(language: str = "en"):
    """Body areas with the symptoms to tick, translated (the English phrase is the `key` sent back)."""
    return {"language": i18n.norm(language), "areas": checkup.symptom_catalog(language)}


@app.post("/api/checkup/urgency")
async def checkup_urgency(req: UrgencyRequest):
    """Urgency level from simple conservative rules (not the ML model): emergency / doctor / home."""
    return checkup.assess_urgency(symptoms=req.symptoms, text=req.text, days=req.days, severity=req.severity,
                                  age_group=req.age_group, red_flags=req.red_flags, condition=req.condition,
                                  language=req.language)


@app.get("/api/medicines/search")
async def medicines_search(q: str = "", language: str = "en"):
    """Up to 10 medicines matching a brand or generic name (spelling mistakes allowed). Use and caution text in
    `language`; names are never translated and no dose is ever returned."""
    lang = i18n.norm(language)
    results = [{"generic": rec["generic"], "brands": rec["brands"], "matched": name, "score": round(score),
                "use": i18n.medicine(rec, "use", lang), "caution": i18n.medicine(rec, "caution", lang)}
               for rec, name, score in knowledge.search_medicines(q[:80])]
    return {"query": q, "language": lang, "results": results}


# ---------------------------------------------------------------------------
# Everyday care: diet guides, specialists, reminder times, saved records
# ---------------------------------------------------------------------------
@app.get("/api/guides/diet")
async def diet_conditions(language: str = "en"):
    """Conditions that have a diet guide, names in `language`."""
    return {"language": i18n.norm(language), "conditions": care.diet_conditions(language)}


@app.get("/api/guides/diet/{disease_id}")
async def diet_guide(disease_id: str, language: str = "en"):
    """Diet tips for one condition (backend/ml/guides.py DIET), in `language` (English where not translated)."""
    g = care.diet_guide(disease_id, language)
    if g is None:
        raise HTTPException(404, "No diet guide for this condition.")
    return g


@app.get("/api/specialists")
async def specialists(language: str = "en"):
    """Every specialist type in the disease knowledge, translated, with a Google Maps "near me" search link."""
    return {"language": i18n.norm(language), "specialists": care.specialists(language)}


@app.post("/api/reminders/suggest")
async def reminder_suggest(req: ReminderSuggestRequest):
    """Suggested reminder TIMES from each medicine's frequency (never a dose); the user edits them before saving."""
    return {"suggestions": [{"name": m.name, "frequency": m.frequency, **suggest_times(m.frequency)} for m in req.medicines]}


@app.post("/api/records/render")
async def record_render(req: RecordRenderRequest):
    """Show a saved prescription / lab report again in the current language (records are stored in the browser)."""
    try:
        return care.render_record(req.type, req.data, req.language)
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/quick-checks/{kind}")
async def quick_check(kind: str, req: QuickCheckRequest):
    """Home page quick checks (educational, not a diagnosis): kind = bp | sugar | bmi -> a category key.
    Impossible values -> 422 with the allowed range of each wrong field."""
    try:
        if kind == "bp":
            return quick_checks.blood_pressure(req.systolic, req.diastolic)
        if kind == "sugar":
            return quick_checks.blood_sugar(req.value, req.timing or "")
        if kind == "bmi":
            return quick_checks.bmi(req.height_cm, req.weight_kg)
    except quick_checks.InvalidInput as e:
        raise HTTPException(422, {"error": "invalid", "fields": e.fields})
    raise HTTPException(404, "Unknown quick check")


# ---------------------------------------------------------------------------
# Voice (fallback when the device has no voice / speech recognition for the language)
# ---------------------------------------------------------------------------
@app.post("/api/voice/speak")
async def voice_speak(req: VoiceSpeakRequest):
    """WAV audio of the text read aloud in `language` (Gemini text-to-speech, cached for identical text)."""
    t0 = time.perf_counter()
    try:
        audio, cached, spoken = await voice.speak(req.text, req.language)
    except voice.VoiceError as e:
        return JSONResponse(voice.error_body(e.kind, req.language), status_code=voice.ERROR_STATUS.get(e.kind, 503))
    router.STATS.record("voice", "gemini" if not cached else "local", (time.perf_counter() - t0) * 1000)
    return Response(content=audio, media_type="audio/wav", headers={
        "X-Voice-Cache": "hit" if cached else "miss", "X-Voice-Engine": "gemini",
        "X-Voice-Chars": str(len(spoken)), "Cache-Control": "no-store"})


@app.post("/api/voice/transcribe")
async def voice_transcribe(req: VoiceTranscribeRequest):
    """Text of a recording (Gemini speech-to-text). The recording is never stored — it lives only in this request."""
    try:
        out = await voice.transcribe(req.audio, req.mime_type, req.language)
    except voice.VoiceError as e:
        return JSONResponse(voice.error_body(e.kind, req.language), status_code=voice.ERROR_STATUS.get(e.kind, 503))
    router.STATS.record("voice", "gemini", out["latency_ms"])
    return out


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
