"""Voice endpoints (/api/voice/speak, /api/voice/transcribe) with Gemini mocked — the real API is never called.
Run from the project root:  pytest -q"""
import base64
import builtins
import io
import json
import os
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml.i18n import T  # backend/ is on sys.path once backend.main is imported
from services import gemini_service, voice

PCM = b"\x01\x00" * 4800  # 0.2 s of 24 kHz 16-bit audio
RECORDING = b"\x1aE\xdf\xa3" + b"FAKE-WEBM-RECORDING" * 50  # looks like a WebM file


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


class FakeModels:
    def __init__(self, behaviour):
        self.behaviour, self.calls, self.contents = behaviour, [], []

    async def generate_content(self, model, contents, config):
        self.calls.append(model)
        self.contents.append(contents)
        return await self.behaviour(model, len(self.calls))


def audio_response(data=PCM, mime="audio/L16;codec=pcm;rate=24000"):
    blob = SimpleNamespace(data=data, mime_type=mime)
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=blob)]))])


async def speaks(model, n):
    return audio_response()


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    voice.CACHE.clear()
    monkeypatch.setattr(gemini_service, "_cooldown", {})
    monkeypatch.setattr(gemini_service, "_RATE_LIMIT_RETRY_WAIT_S", 0.2)
    monkeypatch.setattr(gemini_service, "GEMINI_TTS_MODEL", "tts-main")
    monkeypatch.setattr(gemini_service, "GEMINI_TTS_FALLBACK_MODEL", "tts-fallback")
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "main-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "fallback-model")


def fake_tts(monkeypatch, behaviour):
    models = FakeModels(behaviour)
    monkeypatch.setattr(gemini_service, "_tts_client", SimpleNamespace(aio=SimpleNamespace(models=models)))
    return models


def fake_text_model(monkeypatch, behaviour):
    models = FakeModels(behaviour)
    monkeypatch.setattr(gemini_service, "_client", SimpleNamespace(aio=SimpleNamespace(models=models)))
    return models


def speak(c, text="Please drink plenty of water and rest.", language="hi"):
    return c.post("/api/voice/speak", json={"text": text, "language": language})


def transcribe(c, audio=RECORDING, mime="audio/webm;codecs=opus", language="ta"):
    return c.post("/api/voice/transcribe", json={"audio": base64.b64encode(audio).decode(), "mime_type": mime,
                                                 "language": language})


# --- /api/voice/speak ------------------------------------------------------------------------------------------
def test_speak_success_returns_wav(client, monkeypatch):
    models = fake_tts(monkeypatch, speaks)
    r = speak(client)
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    assert r.content[:4] == b"RIFF" and r.content[8:12] == b"WAVE"  # raw PCM wrapped in a WAV header
    assert r.headers["x-voice-cache"] == "miss" and models.calls == ["tts-main"]


def test_speak_cache_hit_uses_no_quota(client, monkeypatch):
    models = fake_tts(monkeypatch, speaks)
    first, second = speak(client, language="ta"), speak(client, language="ta")
    assert first.headers["x-voice-cache"] == "miss" and second.headers["x-voice-cache"] == "hit"
    assert first.content == second.content and len(models.calls) == 1
    other = speak(client, language="te")  # same text, other language -> new audio
    assert other.headers["x-voice-cache"] == "miss" and len(models.calls) == 2


def test_speak_reads_only_the_first_600_characters(client, monkeypatch):
    models = fake_tts(monkeypatch, speaks)
    long_text = "**Rest well.** " + "Drink plenty of water and take rest at home. " * 60
    r = speak(client, text=long_text)
    assert r.status_code == 200 and int(r.headers["x-voice-chars"]) <= voice.MAX_SPEAK_CHARS
    prompt = models.contents[0]
    spoken = prompt.split("\n\n", 1)[1]
    assert len(spoken) <= voice.MAX_SPEAK_CHARS and "**" not in spoken and spoken.endswith(".")


def test_speak_rate_limit_retries_once_then_busy(client, monkeypatch):
    async def always_429(model, n):
        raise Exception("429 RESOURCE_EXHAUSTED. quota exceeded")
    models = fake_tts(monkeypatch, always_429)
    t0 = time.perf_counter()
    r = speak(client, language="gu")
    assert time.perf_counter() - t0 < 10
    assert models.calls == ["tts-main", "tts-main"]  # one retry, then give up quickly
    assert r.status_code == 503
    body = r.json()
    assert body == {"error_kind": "rate_limit", "message": T("gu", "online_busy"), "retry": True}


def test_speak_daily_quota_used_up_goes_straight_to_fallback(client, monkeypatch):
    async def main_out_of_quota(model, n):
        if model == "tts-main":
            raise Exception("429 RESOURCE_EXHAUSTED. {'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier', 'quotaValue': '10'}")
        return audio_response()
    models = fake_tts(monkeypatch, main_out_of_quota)
    t0 = time.perf_counter()
    r = speak(client, language="bn")
    assert r.status_code == 200 and models.calls == ["tts-main", "tts-fallback"]  # no pointless 2 s retry
    assert time.perf_counter() - t0 < 2
    assert gemini_service._cooldown["tts-main"] - time.monotonic() > 3000  # rested for about an hour


def test_speak_overloaded_model_uses_fallback(client, monkeypatch):
    async def main_503(model, n):
        if model == "tts-main":
            raise Exception("503 UNAVAILABLE high demand")
        return audio_response()
    models = fake_tts(monkeypatch, main_503)
    r = speak(client)
    assert r.status_code == 200 and models.calls == ["tts-main", "tts-fallback"]


def test_speak_no_audio_from_main_model_uses_fallback(client, monkeypatch):
    async def main_silent(model, n):
        if model == "tts-main":  # e.g. a model that cannot speak Odia
            return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[]))])
        return audio_response(data=b"RIFF....WAVEfmt " + b"\x00" * 200, mime="audio/wav")
    models = fake_tts(monkeypatch, main_silent)
    r = speak(client, language="or")
    assert r.status_code == 200 and models.calls == ["tts-main", "tts-fallback"] and r.content.startswith(b"RIFF")


def test_speak_unsupported_language(client, monkeypatch):
    models = fake_tts(monkeypatch, speaks)
    r = speak(client, language="xx")
    assert r.status_code == 400 and r.json()["error_kind"] == "unsupported" and r.json()["retry"] is False
    assert models.calls == []


def test_speak_without_gemini_key(client, monkeypatch):
    monkeypatch.setattr(gemini_service, "_tts_client", None)
    r = speak(client)
    assert r.status_code == 503 and r.json()["error_kind"] == "not_configured" and r.json()["retry"] is False


def test_speak_rejects_markup_only_text(client, monkeypatch):
    fake_tts(monkeypatch, speaks)
    assert speak(client, text="** • **").status_code == 400


# --- /api/voice/transcribe -------------------------------------------------------------------------------------
def heard(text):
    async def _(model, n):
        return SimpleNamespace(text=json.dumps({"text": text}, ensure_ascii=False))
    return _


def test_transcribe_success(client, monkeypatch):
    models = fake_text_model(monkeypatch, heard("எனக்கு காய்ச்சல் இருக்கிறது"))
    r = transcribe(client)
    assert r.status_code == 200 and r.json()["text"] == "எனக்கு காய்ச்சல் இருக்கிறது" and r.json()["language"] == "ta"
    audio_part = models.contents[0][0]
    assert audio_part.inline_data.data == RECORDING and audio_part.inline_data.mime_type == "audio/webm"
    assert "Tamil" in models.contents[0][1].text


def test_transcribe_busy_after_one_429_retry(client, monkeypatch):
    async def always_429(model, n):
        raise Exception("429 RESOURCE_EXHAUSTED")
    models = fake_text_model(monkeypatch, always_429)
    r = transcribe(client, language="ur")
    assert r.status_code == 503 and r.json() == {"error_kind": "rate_limit", "message": T("ur", "online_busy"), "retry": True}
    assert models.calls == ["main-model", "main-model"]


def test_transcribe_overloaded_model_uses_fallback(client, monkeypatch):
    async def main_503(model, n):
        if model == "main-model":
            raise Exception("503 UNAVAILABLE")
        return await heard("मुझे बुखार है")(model, n)
    models = fake_text_model(monkeypatch, main_503)
    r = transcribe(client, language="hi")
    assert r.status_code == 200 and r.json()["text"] == "मुझे बुखार है" and models.calls == ["main-model", "fallback-model"]


@pytest.mark.parametrize("kwargs,status,kind", [
    ({"language": "xx"}, 400, "unsupported"),
    ({"mime": "video/mp4"}, 400, "bad_request"),
    ({"audio": b"x" * (voice.MAX_AUDIO_BYTES + 1)}, 413, "too_large"),
    ({"audio": b"too-short-recording"}, 400, "bad_request"),
])
def test_transcribe_rejects_bad_input(client, monkeypatch, kwargs, status, kind):
    models = fake_text_model(monkeypatch, heard("x"))
    r = transcribe(client, **kwargs)
    assert r.status_code == status and r.json()["error_kind"] == kind and models.calls == []


def test_recorded_audio_is_never_written_to_disk(client, monkeypatch):
    fake_text_model(monkeypatch, heard("ok"))
    writes = []
    real_open, real_os_open = builtins.open, os.open

    def spy_open(file, mode="r", *a, **kw):
        if any(c in mode for c in "wax+"):
            writes.append(str(file))
        return real_open(file, mode, *a, **kw)

    def spy_os_open(path, flags, *a, **kw):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            writes.append(str(path))
        return real_os_open(path, flags, *a, **kw)

    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(io, "open", spy_open)
    monkeypatch.setattr(os, "open", spy_os_open)
    cached_before = len(voice.CACHE)
    r = transcribe(client)
    assert r.status_code == 200
    assert writes == []  # no file was created or written while handling the recording
    assert len(voice.CACHE) == cached_before  # recordings are never cached


def test_speech_text_cuts_at_sentence_end():
    text = "मुझे बुखार है। " * 80
    out = voice.speech_text(text)
    assert len(out) <= voice.MAX_SPEAK_CHARS and out.endswith("।")
