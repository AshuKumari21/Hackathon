"""
Voice for languages the user's device cannot speak or listen to (fallback only — the browser's own voices and speech
recognition are always tried first, in the frontend).

  POST /api/voice/speak       {text, language}            -> audio/wav   (Gemini text-to-speech)
  POST /api/voice/transcribe  {audio, mime_type, language} -> {text}     (Gemini speech-to-text)

- Same Gemini rules as chat: fallback model on 503 / timeout, one retry on 429, at most ~10 s (gemini_service).
- Speech: only the first ~600 characters of a reply are read; identical text + language is served from an in-memory
  cache so repeated plays do not use quota (the cache holds generated speech only, never anything the user recorded).
- Privacy: recorded audio is processed in memory only — never written to disk — and dropped right after transcription.
"""
from __future__ import annotations

import base64
import hashlib
import re
import time
from collections import OrderedDict

from ml import i18n
from services import gemini_service as gemini

MAX_SPEAK_CHARS = 600
MAX_AUDIO_BYTES = 4 * 1024 * 1024          # ~30 s of compressed speech is far smaller; 30 s of 48 kHz WAV is ~2.9 MB
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/wav", "audio/x-wav", "audio/wave", "audio/mp4", "audio/mpeg",
               "audio/aac", "audio/flac", "audio/m4a", "audio/x-m4a"}
VOICE_LANGS = set(i18n.LANGS) | {"hinglish"}
_CACHE_MAX_ITEMS = 300
_CACHE_MAX_BYTES = 80 * 1024 * 1024


class VoiceError(Exception):
    """kind: unsupported | bad_request | too_large | not_configured | busy | timeout | rate_limit | network | auth | …"""

    def __init__(self, kind: str, message: str = ""):
        super().__init__(message or kind)
        self.kind = kind


class _AudioCache:
    """Small LRU cache of generated speech (WAV bytes) keyed by language + text."""

    def __init__(self):
        self._items: OrderedDict[str, bytes] = OrderedDict()
        self._bytes = 0

    @staticmethod
    def key(text: str, language: str) -> str:
        return hashlib.sha256(f"{language}\n{text}".encode("utf-8")).hexdigest()

    def get(self, key: str) -> bytes | None:
        audio = self._items.get(key)
        if audio is not None:
            self._items.move_to_end(key)
        return audio

    def put(self, key: str, audio: bytes) -> None:
        if key in self._items:
            return
        self._items[key] = audio
        self._bytes += len(audio)
        while self._items and (len(self._items) > _CACHE_MAX_ITEMS or self._bytes > _CACHE_MAX_BYTES):
            _, old = self._items.popitem(last=False)
            self._bytes -= len(old)

    def clear(self) -> None:
        self._items.clear()
        self._bytes = 0

    def __len__(self) -> int:
        return len(self._items)


CACHE = _AudioCache()


def speech_text(text: str, limit: int = MAX_SPEAK_CHARS) -> str:
    """Plain text to read aloud: markdown and bullets removed, cut to about `limit` characters at a sentence end."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text or "")
    t = re.sub(r"[*_#`~>•]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) <= limit:
        return t
    cut = t[:limit]
    ends = [m.end() for m in re.finditer(r"[.!?।॥۔](\s|$)", cut)]
    if ends and ends[-1] >= limit * 0.5:
        return cut[:ends[-1]].strip()
    return cut.rsplit(" ", 1)[0].strip() + "…"


def _lang(language: str | None) -> str:
    lang = (language or "").strip().lower()
    if lang not in VOICE_LANGS:
        raise VoiceError("unsupported", f"voice is not available for language {language!r}")
    return lang


async def speak(text: str, language: str) -> tuple[bytes, bool, str]:
    """(wav bytes, served from cache, the text that was spoken)."""
    lang = _lang(language)
    spoken = speech_text(text)
    if not spoken:
        raise VoiceError("bad_request", "nothing to read")
    key = CACHE.key(spoken, lang)
    cached = CACHE.get(key)
    if cached is not None:
        return cached, True, spoken
    try:
        audio = await gemini.speak(spoken, lang)
    except gemini.GeminiUnavailable as e:
        raise VoiceError(e.kind, str(e)) from e
    CACHE.put(key, audio)
    return audio, False, spoken


def decode_audio(b64: str, mime_type: str) -> tuple[bytes, str]:
    mime = (mime_type or "").split(";")[0].strip().lower()
    if mime not in AUDIO_TYPES:
        raise VoiceError("bad_request", f"unsupported audio type {mime_type!r}")
    try:
        if "," in b64[:100]:
            b64 = b64.split(",", 1)[1]
        audio = base64.b64decode(b64, validate=False)
    except (ValueError, TypeError) as e:
        raise VoiceError("bad_request", "invalid base64 audio") from e
    if len(audio) < 100:
        raise VoiceError("bad_request", "the recording is empty")
    if len(audio) > MAX_AUDIO_BYTES:
        raise VoiceError("too_large", "recordings can be at most 30 seconds")
    return audio, mime


async def transcribe(b64: str, mime_type: str, language: str) -> dict:
    """Transcribe a recording. The audio exists only in memory for the duration of this call."""
    lang = _lang(language)
    audio, mime = decode_audio(b64, mime_type)
    t0 = time.perf_counter()
    try:
        text = await gemini.transcribe(audio, mime, lang)
    except gemini.GeminiUnavailable as e:
        raise VoiceError(e.kind, str(e)) from e
    finally:
        del audio  # nothing of the recording is kept after this request
    return {"text": text, "language": lang, "engine": "gemini", "latency_ms": round((time.perf_counter() - t0) * 1000, 1)}


ERROR_STATUS = {"unsupported": 400, "bad_request": 400, "too_large": 413, "not_configured": 503, "busy": 503,
                "timeout": 503, "rate_limit": 503, "network": 503, "bad_model": 503, "auth": 503, "error": 503}
RETRYABLE = {"busy", "timeout", "rate_limit", "network"}


def error_body(kind: str, language: str | None) -> dict:
    """JSON body for a failed voice request: the reason in plain words in the user's language + whether to retry."""
    lang = language if language in VOICE_LANGS else "en"
    key = {"busy": "online_busy", "timeout": "online_busy", "rate_limit": "online_busy",
           "network": "online_unreachable"}.get(kind, "online_unavailable")
    return {"error_kind": kind, "message": i18n.T(lang, key), "retry": kind in RETRYABLE}
