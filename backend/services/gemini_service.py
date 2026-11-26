"""
Google Gemini — FALLBACK layer only.

Called by the hybrid router when the self-trained model's confidence is below
threshold, the input is unsupported (e.g. a language without local templates,
messy handwriting), or the client explicitly asks for mode="gemini".
Prompts are carried over from the original prototype.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import re
import time
import wave

from dotenv import load_dotenv

load_dotenv()

try:
    from google import genai
    from google.genai import types
    _SDK_OK = True
except Exception:  # pragma: no cover - SDK optional for fully-offline installs
    genai = None
    types = None
    _SDK_OK = False

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Tried automatically when the main model is overloaded (503), times out or is retired (404). It must be a DIFFERENT
# model: overload is per model. If both settings name the same model, _EXTRA_FALLBACK_MODEL is used instead.
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.1-flash-lite")
_EXTRA_FALLBACK_MODEL = "gemini-3.1-flash-lite"
_PLACEHOLDERS = {"", "your_actual_key", "YOUR_KEY_HERE", "your_gemini_api_key_here"}
KEY_VALID = bool(GEMINI_API_KEY and GEMINI_API_KEY not in _PLACEHOLDERS and _SDK_OK)
_client = genai.Client(api_key=GEMINI_API_KEY) if KEY_VALID else None
# Text-to-speech models are only served by the v1beta API (the default v1 API has no speechConfig).
# Tested Nov 2026: gemini-3.8-flash-lite-tts and gemini-3.8-flash-tts speak all 14 app languages;
# gemini-2.5-flash-preview-tts returned no audio for Odia and allows only 10 requests a day on the free tier.
GEMINI_TTS_MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")
GEMINI_TTS_FALLBACK_MODEL = os.getenv("GEMINI_TTS_FALLBACK_MODEL", "gemini-3.8-flash-tts")
GEMINI_TTS_VOICE = os.getenv("GEMINI_TTS_VOICE", "Kore")
_tts_client = (genai.Client(api_key=GEMINI_API_KEY, http_options=types.HttpOptions(api_version="v1beta"))
               if KEY_VALID else None)
# Time budgets (seconds). A chat answer never waits more than CHAT_TIMEOUT_S for Gemini in total, retries included.
CHAT_TIMEOUT_S = 25.0
TRANSLATE_TIMEOUT_S = 20.0
SPEAK_TIMEOUT_S = 15.0
TRANSCRIBE_TIMEOUT_S = 20.0
_RATE_LIMIT_RETRY_WAIT_S = 2.0   # 429: wait this long, retry the same model once, then give up
# model -> time until which it is skipped after an error (the other model is tried first meanwhile)
_COOLDOWN_S = 300.0              # retired / not found
_QUOTA_DAY_COOLDOWN_S = 3600.0   # daily quota used up (free tier: e.g. 10 speech requests per model per day)
_BUSY_COOLDOWN_S = 60.0          # overloaded (503) or timed out — demand spikes are usually short
_RATE_LIMIT_COOLDOWN_S = 30.0
_cooldown: dict[str, float] = {}

LANG_NAMES = {
    "en": "English", "hi": "Hindi (Devanagari script)",
    "hinglish": "Hinglish — Hindi written in Latin/English letters (do NOT use Devanagari)",
    "bn": "Bengali (Bangla script)", "ta": "Tamil", "te": "Telugu", "mr": "Marathi (Devanagari script)",
    "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam", "pa": "Punjabi (Gurmukhi script)", "or": "Odia",
    "as": "Assamese (Assamese/Bengali script)", "ur": "Urdu (Perso-Arabic script)", "bho": "Bhojpuri (Devanagari script, Bhojpuri grammar — not Hindi)",
}


def language_name(code: str) -> str:
    return LANG_NAMES.get((code or "en").lower(), code or "English")


class GeminiUnavailable(RuntimeError):
    """`kind` says why, so the user can be told the real reason:
    not_configured | busy (503 / overloaded) | timeout | rate_limit (429) | network | bad_model (404) | auth | error"""

    def __init__(self, message: str, kind: str = "error"):
        super().__init__(message)
        self.kind = kind


def classify_error(message: str) -> str:
    m = message.lower()
    if ("429" in m or "resource_exhausted" in m) and "perday" in m.replace("_", ""):
        return "quota_day"  # this model's daily quota is used up: waiting will not help, another model may
    if "429" in m or "resource_exhausted" in m or "quota" in m or "rate limit" in m:
        return "rate_limit"
    if any(s in m for s in ("503", "unavailable", "overloaded", "high demand", "500 ", "internal error")):
        return "busy"
    if any(s in m for s in ("timed out", "timeout", "deadline")):
        return "timeout"
    if any(s in m for s in ("404", "not found", "no longer available")):
        return "bad_model"
    if any(s in m for s in ("401", "403", "api key", "api_key", "permission_denied", "unauthenticated")):
        return "auth"
    if any(s in m for s in ("getaddrinfo", "name or service", "nodename", "connecterror", "connection", "network is unreachable",
                            "ssl", "temporary failure in name resolution", "no route to host")):
        return "network"
    return "error"


def available() -> bool:
    return _client is not None


def redact(msg: str) -> str:
    return msg.replace(GEMINI_API_KEY, "[REDACTED]") if GEMINI_API_KEY else msg


SYSTEM_INSTRUCTION = """
You are BharatAI — a multilingual Indian healthcare information assistant.

RULES:
1. Answer the user's CURRENT message using the conversation history for context.
2. NEVER restart with a welcome message. NEVER repeat your introduction.
3. NEVER invent diagnoses, prescriptions, dosages, or medical facts you are unsure of.
4. NEVER provide unsafe medical instructions.
5. If the user's message is unclear, ask a relevant clarifying question.
6. If emergency symptoms are detected (chest pain, stroke, severe bleeding, etc.),
   clearly advise urgent professional medical attention and set red_flag: true.
7. Write the WHOLE reply in the REPLY LANGUAGE given below (Hindi, English, Tamil, etc.). For Hinglish use Latin letters.
   Do not add English words in brackets after translated words; only medicine and brand names stay in English letters.
8. Keep responses medically responsible, practical, and easy to understand.
9. Be short: 3 to 6 bullet points ("• ") and one short final line saying this is general information, not a diagnosis.
10. NEVER give a dose, number of tablets, or how often to take a medicine. Say the dose must follow the prescription
    or the medicine label, and suggest asking a pharmacist or doctor.
11. Write emergency and helpline numbers as plain digits: 108 (ambulance), 112 (emergency), 14416 (Tele-MANAS).

OUTPUT FORMAT — respond ONLY in this exact JSON:
{
  "reply": "Your conversational response in the user's language",
  "language": "detected language code (e.g. hi, en, ta, te, bn, mr, pa)",
  "intent": "one of: SYMPTOM | MEDICINE_INFORMATION | DIET | MEDICAL_REPORT | FIRST_AID | GREETING | GENERAL_HEALTH | EMERGENCY",
  "confidence": 0.95,
  "red_flag": false,
  "sources": ["BharatAI"]
}
"""

PRESCRIPTION_VISION_PROMPT = """
You are an expert clinical OCR system specializing in reading handwritten and printed Indian medical prescriptions.

TASK: Analyze the provided prescription image and extract all medicine information.

STRICT RULES:
1. Extract ONLY what is clearly visible in the image. Do NOT invent or assume medicine names.
2. If the handwriting is unclear or a field is unreadable, use null for that field and lower the confidence score.
3. If the image does NOT appear to be a prescription (e.g. it's a blood report, food photo, or random image), set is_prescription: false.
4. Detected conditions must be inferred only from clearly stated diagnoses or medicine classes (e.g. Metformin → Type 2 Diabetes).
5. Assign a per-medicine confidence score (0.0–1.0) based on how clearly each line was read.
6. Overall confidence_score is the average of all medicine confidences.
7. is_low_confidence = true when overall confidence_score < 0.70.

OUTPUT FORMAT — respond ONLY in this exact JSON (no markdown, no extra text):
{
  "is_prescription": true,
  "patient_name": "Name from Rx or null",
  "clinic_name": "Doctor/Clinic name from Rx or null",
  "date": "Date from Rx or null",
  "raw_ocr_text": "The full raw text extracted from the image verbatim",
  "confidence_score": 0.92,
  "is_low_confidence": false,
  "detected_conditions": ["Type 2 Diabetes", "Hypertension"],
  "medicines": [
    {
      "brand_name": "Glycomet",
      "generic_name": "Metformin",
      "dosage": "500mg",
      "frequency": "Twice daily",
      "timing": "After food",
      "duration": "30 days",
      "confidence": 0.97
    }
  ],
  "pharmacist_note": "Any note if something was unclear or safety concern"
}
"""

MEDICAL_DOCUMENT_ANALYZE_PROMPT = """
You are an expert clinical OCR and medical document analysis system specializing in reading Indian medical prescriptions, diagnostic reports, and laboratory test reports (CBC, Blood tests, Diabetes panels, Lipid profiles, Thyroid panels, LFT, KFT, Urine analysis, Vitamin profiles, etc.).

TASK:
1. Classify the document type accurately.
   Possible document_type values:
   "PRESCRIPTION", "BLOOD_REPORT", "CBC_REPORT", "DIABETES_REPORT", "LIPID_PROFILE", "LIVER_FUNCTION_TEST", "KIDNEY_FUNCTION_TEST", "THYROID_REPORT", "URINE_TEST", "VITAMIN_REPORT", "X_RAY_REPORT", "OTHER_LAB_REPORT", "UNKNOWN".
2. Extract Patient & Doctor/Clinic information if present (name, age, gender, date, doctor/clinic name).
3. If it is a PRESCRIPTION:
   - is_prescription: true, is_lab_report: false
   - Extract all medicines (brand_name, generic_name, dosage, frequency, timing, duration, confidence 0.0-1.0, special_instructions).
   - Extract important instructions printed on the Rx.
4. If it is a MEDICAL / LAB REPORT:
   - is_prescription: false, is_lab_report: true
   - Extract every test item:
     - name: Name of the test (e.g. Hemoglobin, Fasting Blood Glucose, HbA1c, Total Cholesterol, Platelets, SGPT, Creatinine, etc.)
     - value: Extracted test result value (e.g. "11.2", "148", "7.8")
     - unit: Unit of measurement (e.g. "g/dL", "mg/dL", "%", "/cumm")
     - reference_range: The reference range printed on the uploaded report (e.g. "13.0 - 17.0 g/dL"). IMPORTANT: Use the exact range printed on the report. Do NOT invent if missing!
     - status: "NORMAL" if within reference range, "NEEDS_ATTENTION" if outside reference range, or "CRITICAL" if significantly out of range (e.g. Platelets < 50000 or Glucose > 250).
     - explanation: 1 short sentence in simple non-medical educational language explaining what this test measures.
     - confidence: OCR extraction confidence (0.0 to 1.0).
5. Generate Overall Summary:
   - plain_language_overview: Clear, respectful, educational summary. NEVER diagnose diseases ("You definitely have diabetes"). Use wording: "This value is outside the reference range shown on the report. A clinician should interpret it together with your symptoms and history."
   - within_range_count: number of tests within reference range
   - needs_attention_count: number of tests outside reference range
   - important_count: number of critical or urgent tests
   - what_stands_out: 2-5 clear observations highlighting normal, attention, and critical findings.
   - doctor_questions: 3-5 specific questions the patient can ask their doctor based on these results.
   - safety_alert: If critical findings exist, state "PLEASE SEEK MEDICAL ATTENTION: Specific values are significantly outside normal limits. Consult a qualified physician promptly." Otherwise null.
6. Provide raw_ocr_text and confidence_score (average 0.0-1.0).

OUTPUT FORMAT — respond ONLY in this exact JSON (no markdown, no backticks, no extra text):
{
  "document_type": "CBC_REPORT",
  "document_type_label": "Complete Blood Count (CBC) Report",
  "document_type_confidence": 0.94,
  "is_prescription": false,
  "is_lab_report": true,
  "patient_info": {
    "name": "Patient Name or null",
    "age": "Age or null",
    "gender": "Gender or null",
    "date": "Date or null"
  },
  "doctor_info": {
    "doctor_name": "Doctor Name or null",
    "clinic_name": "Lab / Clinic name or null",
    "date": "Date or null"
  },
  "medicines": [],
  "test_results": [
    {
      "name": "Hemoglobin",
      "value": "11.2",
      "unit": "g/dL",
      "reference_range": "13.0 - 17.0 g/dL",
      "status": "NEEDS_ATTENTION",
      "explanation": "Hemoglobin carries oxygen from your lungs to the rest of your body.",
      "confidence": 0.96
    }
  ],
  "important_instructions": [],
  "overall_summary": {
    "plain_language_overview": "Summary text...",
    "within_range_count": 4,
    "needs_attention_count": 1,
    "important_count": 0,
    "what_stands_out": [
      {"level": "attention", "text": "Hemoglobin is below the report's reference range."},
      {"level": "normal", "text": "Platelet count is within the reference range."}
    ],
    "safety_alert": null
  },
  "doctor_questions": [
    "What could explain this result being outside the reference range?",
    "Do I need any follow-up tests or repeat evaluations?"
  ],
  "raw_ocr_text": "Verbatim text extracted from document",
  "confidence_score": 0.94,
  "is_low_confidence": false
}
"""


def _parse_json(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        cleaned = text.replace("```json", "").replace("```", "").strip()
        return json.loads(cleaned)


def model_chain(prefer_fast: bool = False) -> list[str]:
    """Main model, then a different fallback model (never the same model twice)."""
    models = [m for m in dict.fromkeys([GEMINI_MODEL, GEMINI_FALLBACK_MODEL]) if m]
    if len(models) == 1 and models[0] != _EXTRA_FALLBACK_MODEL:
        models.append(_EXTRA_FALLBACK_MODEL)
    return models[::-1] if prefer_fast else models


def _models_to_try(prefer_fast: bool = False) -> list[str]:
    models = model_chain(prefer_fast)
    now = time.monotonic()
    ready = [m for m in models if _cooldown.get(m, 0) <= now]
    cooling = [m for m in models if m not in ready]
    return ready + cooling  # models that failed recently go last, but are still tried if time allows


async def _call(model: str, contents, temperature: float, max_tokens: int):
    return await _client.aio.models.generate_content(
        model=model, contents=contents,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=temperature,
                                           max_output_tokens=max_tokens))


class _NoAudio(Exception):
    """The model answered without audio (e.g. a language it cannot speak) — try the fallback model."""
    kind = "busy"


async def _with_fallback(queue: list[str], timeout: float, call):
    """Run `call(model)` within `timeout` seconds in total (retries included) and return its result.
    - 503 overloaded / timeout / 404 / no audio: the next (fallback) model is tried at once with the remaining time.
    - 429 rate limit: wait _RATE_LIMIT_RETRY_WAIT_S, retry the same model once, then give up.
    - network error / bad key: give up at once (another model would fail the same way).
    Raises GeminiUnavailable with .kind telling why. Shared by chat, translation, documents, speech and transcription."""
    deadline = time.monotonic() + timeout
    queue = list(queue)
    last_error, last_kind = "Gemini unavailable", "error"
    rate_retried = False
    while queue:
        model = queue.pop(0)
        remaining = deadline - time.monotonic()
        if remaining <= 1:
            last_kind = last_kind if last_kind != "error" else "timeout"
            break
        # leave time for the next model when there is one
        budget = remaining if not queue else min(remaining, max(3.0, remaining * 0.6))
        try:
            return await asyncio.wait_for(call(model), timeout=budget)
        except asyncio.TimeoutError:
            last_error, last_kind = f"{model} timed out after {budget:.1f}s", "timeout"
            _cooldown[model] = time.monotonic() + _BUSY_COOLDOWN_S
            continue
        except Exception as e:  # SDK errors (HTTP status in the message) and network errors
            last_error = f"{model}: {redact(str(e))[:300]}"
            last_kind = getattr(e, "kind", None) or classify_error(f"{type(e).__name__} {last_error}")
            if last_kind == "rate_limit":
                if not rate_retried and deadline - time.monotonic() > _RATE_LIMIT_RETRY_WAIT_S + 1:
                    rate_retried = True
                    await asyncio.sleep(_RATE_LIMIT_RETRY_WAIT_S)
                    queue.insert(0, model)  # retry the same model once
                    continue
                _cooldown[model] = time.monotonic() + _RATE_LIMIT_COOLDOWN_S
                break  # give up quickly
            if last_kind == "quota_day":
                # retrying this model today is pointless: rest it for an hour and try the fallback model at once
                _cooldown[model] = time.monotonic() + _QUOTA_DAY_COOLDOWN_S
                last_kind = "rate_limit"
                continue
            if last_kind in ("busy", "timeout", "bad_model"):
                if not isinstance(e, _NoAudio):
                    _cooldown[model] = time.monotonic() + (_COOLDOWN_S if last_kind == "bad_model" else _BUSY_COOLDOWN_S)
                continue  # try the fallback model
            raise GeminiUnavailable(last_error, last_kind) from e
    raise GeminiUnavailable(last_error, last_kind)


async def _generate(contents, temperature: float, max_tokens: int, timeout: float, prefer_fast: bool = False) -> dict:
    """JSON answer from the text models within `timeout` seconds (see _with_fallback).
    prefer_fast=True tries the fallback model first."""
    if not _client:
        raise GeminiUnavailable("Gemini API key not configured", "not_configured")
    resp = await _with_fallback(_models_to_try(prefer_fast), timeout,
                                lambda model: _call(model, contents, temperature, max_tokens))
    try:
        return _parse_json(resp.text or "")
    except json.JSONDecodeError as e:
        raise GeminiUnavailable("Gemini returned non-JSON output", "error") from e


async def chat(message: str, language: str, history: list[dict], local_hint: str | None = None) -> dict:
    history_text = json.dumps(history[-20:], ensure_ascii=False) if history else "No previous messages."
    hint = f"\n\nLOCAL MODEL NOTES (may be wrong, use only as context):\n{local_hint}" if local_hint else ""
    name = language_name(language)
    prompt = (f"SYSTEM INSTRUCTION:\n{SYSTEM_INSTRUCTION}\n\nCONVERSATION HISTORY (context only):\n{history_text}\n\n"
              f"REPLY LANGUAGE: {name}. Write the entire reply in {name}, whatever language the message is in.{hint}\n\n"
              f"CURRENT USER MESSAGE:\n{message}\n\n"
              "Respond ONLY with valid JSON as specified above.")
    data = await _generate(prompt, 0.4, 1024, CHAT_TIMEOUT_S)
    raw = data.get("reply", "")
    if isinstance(raw, str) and raw.strip().startswith("{"):
        try:
            inner = json.loads(raw)
            if isinstance(inner, dict) and "reply" in inner:
                data = inner
        except json.JSONDecodeError:
            pass
    return data


async def vision(image_bytes: bytes, mime_type: str, prompt: str, max_tokens: int = 3072) -> dict:
    contents = [types.Part.from_bytes(data=image_bytes, mime_type=mime_type), types.Part.from_text(text=prompt)]
    return await _generate(contents, 0.1, max_tokens, 45.0)


TRANSLATE_INSTRUCTION = """You translate health information for patients in India.
Translate the TEXT into {name}. Rules:
- Translate faithfully. Do not add, remove or change any medical advice.
- Keep every number exactly as digits in the same form (for example 108, 112, 14416, 1-800-891-4416, 3, 2–3).
  Never convert digits into words or into another numeral script.
- Keep medicine and brand names (e.g. Paracetamol, ORS, Dolo) in English letters. Do not add English words in
  brackets after translated words.
- Keep the formatting: line breaks, "• " bullets and **bold** markers.
- Use simple, everyday words a patient understands.
Respond ONLY with JSON: {{"translation": "..."}}"""


async def translate(text: str, language: str, timeout: float = TRANSLATE_TIMEOUT_S, prefer_fast: bool = False) -> str:
    """Translate a local answer (disease info, symptom care, emergency message) into the user's language."""
    name = language_name(language)
    prompt = f"{TRANSLATE_INSTRUCTION.format(name=name)}\n\nTEXT:\n{text}"
    data = await _generate(prompt, 0.1, 2048, timeout, prefer_fast=prefer_fast)
    out = data.get("translation") if isinstance(data, dict) else None
    if not isinstance(out, str) or not out.strip():
        raise GeminiUnavailable("Gemini returned no translation", "error")
    return out.strip()


# ===========================================================================
# Voice: text-to-speech and speech-to-text (used only when the device has no voice / recognition for a language)
# ===========================================================================
def tts_model_chain() -> list[str]:
    models = [m for m in dict.fromkeys([GEMINI_TTS_MODEL, GEMINI_TTS_FALLBACK_MODEL]) if m]
    now = time.monotonic()
    return [m for m in models if _cooldown.get(m, 0) <= now] + [m for m in models if _cooldown.get(m, 0) > now]


def _pcm_to_wav(pcm: bytes, rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _audio_from_response(resp) -> bytes:
    """WAV bytes from a TTS response (raw 16-bit PCM 'audio/L16;rate=24000' is wrapped in a WAV header)."""
    cand = (getattr(resp, "candidates", None) or [None])[0]
    parts = getattr(getattr(cand, "content", None), "parts", None) or []
    blob = next((p.inline_data for p in parts if getattr(p, "inline_data", None) and p.inline_data.data), None)
    if blob is None:
        raise _NoAudio("the model returned no audio for this text")
    mime = (blob.mime_type or "").lower()
    if "l16" in mime or "pcm" in mime:
        m = re.search(r"rate=(\d+)", mime)
        rate = int(m.group(1)) if m else 24000
        return _pcm_to_wav(blob.data, rate)
    return blob.data  # already a WAV file


async def speak(text: str, language: str) -> bytes:
    """Read `text` aloud in `language` with a Gemini TTS model. Returns WAV bytes (mono, 16-bit).
    Same time budget / fallback / 429 rules as everything else (see _with_fallback)."""
    if not _tts_client:
        raise GeminiUnavailable("Gemini API key not configured", "not_configured")
    name = language_name(language)
    prompt = f"Read the following {name} text aloud, clearly and calmly, in {name}. Read only the text.\n\n{text}"
    cfg = types.GenerateContentConfig(response_modalities=["AUDIO"], speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=GEMINI_TTS_VOICE))))

    async def call(model):
        resp = await _tts_client.aio.models.generate_content(model=model, contents=prompt, config=cfg)
        return _audio_from_response(resp)

    return await _with_fallback(tts_model_chain(), SPEAK_TIMEOUT_S, call)


TRANSCRIBE_INSTRUCTION = """Transcribe this audio recording exactly as spoken. The speaker most likely uses {name}.
Write the words in the script normally used for {name}{latin}. Do not translate, do not answer or explain anything,
do not add words. Write numbers as digits. If there is no clear speech, return an empty text.
Respond ONLY with JSON: {{"text": "..."}}"""


async def transcribe(audio: bytes, mime_type: str, language: str) -> str:
    """Speech-to-text with Gemini. The audio is sent inline and kept only in memory — never written to disk."""
    if not _client:
        raise GeminiUnavailable("Gemini API key not configured", "not_configured")
    name = language_name(language)
    latin = " (Latin letters)" if language in ("en", "hinglish") else ""
    contents = [types.Part.from_bytes(data=audio, mime_type=mime_type),
                types.Part.from_text(text=TRANSCRIBE_INSTRUCTION.format(name=name, latin=latin))]
    data = await _generate(contents, 0.0, 512, TRANSCRIBE_TIMEOUT_S)
    text = data.get("text", "") if isinstance(data, dict) else ""
    return text.strip() if isinstance(text, str) else ""
