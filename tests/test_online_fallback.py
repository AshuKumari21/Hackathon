"""Online helper (Gemini) failures: fallback model on 503 / timeout, one retry on 429, and the user is told the real
reason ("busy, try again") — never "no internet" when it is not a network problem. Gemini is replaced by a fake client,
so these tests never call the real API.  Run from the project root:  pytest -q"""
import asyncio
import json
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml.i18n import T  # backend/ is on sys.path once backend.main is imported
from services import gemini_service, router

NOT_UNDERSTOOD_GU = "આ હોસ્પિટલ ક્યાં છે?"  # "where is this hospital?" — no symptom words
GOOD = {"reply": "• ઓનલાઇન જવાબ", "intent": "GENERAL_HEALTH", "confidence": 0.9, "red_flag": False, "sources": []}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


class FakeModels:
    def __init__(self, behaviour):
        self.behaviour, self.calls = behaviour, []

    async def generate_content(self, model, contents, config):
        self.calls.append(model)
        return await self.behaviour(model, len(self.calls))


def fake_gemini(monkeypatch, behaviour):
    models = FakeModels(behaviour)
    monkeypatch.setattr(gemini_service, "_client", SimpleNamespace(aio=SimpleNamespace(models=models)))
    monkeypatch.setattr(gemini_service, "_cooldown", {})
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "main-model")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(gemini_service, "_RATE_LIMIT_RETRY_WAIT_S", 0.2)
    return models


def ok(model, n):
    async def _():
        return SimpleNamespace(text=json.dumps(GOOD, ensure_ascii=False))
    return _()


def chat(c, msg, cid, lang="gu"):
    r = c.post("/api/health/chat", json={"message": msg, "language": lang, "conversation_id": cid, "mode": "auto",
                                         "reply_language": lang})
    assert r.status_code == 200
    return r.json()


def test_rate_limit_retries_once_then_shows_busy(client, monkeypatch):
    async def always_429(model, n):
        raise Exception("429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'Quota exceeded'}}")
    models = fake_gemini(monkeypatch, always_429)
    t0 = time.perf_counter()
    r = chat(client, NOT_UNDERSTOOD_GU, "f-429")
    assert time.perf_counter() - t0 < 10
    assert models.calls == ["main-model", "main-model"]  # one retry of the same model, then give up quickly
    assert r["reply"] == T("gu", "online_busy") and r["retry"] is True and r["error_kind"] == "rate_limit"
    assert r["reply"] != T("gu", "ask_again") and r["reply"] != T("gu", "online_unreachable")
    assert "internet" not in r["reply"].lower() and "ઇન્ટરનેટ" not in r["reply"]


def test_rate_limit_then_success_on_retry(client, monkeypatch):
    async def first_429(model, n):
        if n == 1:
            raise Exception("429 RESOURCE_EXHAUSTED")
        return await ok(model, n)
    models = fake_gemini(monkeypatch, first_429)
    r = chat(client, NOT_UNDERSTOOD_GU, "f-429-ok")
    assert r["engine"] == "gemini" and r["reply"] == GOOD["reply"] and models.calls == ["main-model", "main-model"]


def test_overloaded_model_uses_fallback_model(client, monkeypatch):
    async def main_503(model, n):
        if model == "main-model":
            raise Exception("503 UNAVAILABLE. {'error': {'code': 503, 'message': 'high demand'}}")
        return await ok(model, n)
    models = fake_gemini(monkeypatch, main_503)
    r = chat(client, NOT_UNDERSTOOD_GU, "f-503")
    assert models.calls == ["main-model", "fallback-model"]
    assert r["engine"] == "gemini" and r["reply"] == GOOD["reply"]


def test_slow_model_times_out_to_fallback_within_10s(client, monkeypatch):
    async def main_hangs(model, n):
        if model == "main-model":
            await asyncio.sleep(30)
        return await ok(model, n)
    models = fake_gemini(monkeypatch, main_hangs)
    t0 = time.perf_counter()
    r = chat(client, NOT_UNDERSTOOD_GU, "f-timeout")
    assert time.perf_counter() - t0 < 10.5
    assert models.calls == ["main-model", "fallback-model"] and r["engine"] == "gemini"


def test_both_models_busy_shows_busy_with_retry(client, monkeypatch):
    async def all_503(model, n):
        raise Exception("503 UNAVAILABLE")
    fake_gemini(monkeypatch, all_503)
    r = chat(client, NOT_UNDERSTOOD_GU, "f-503-all")
    assert r["reply"] == T("gu", "online_busy") and r["retry"] and r["error_kind"] == "busy"


def test_network_error_says_connection(client, monkeypatch):
    async def offline(model, n):
        raise ConnectionError("[Errno 11001] getaddrinfo failed")
    models = fake_gemini(monkeypatch, offline)
    r = chat(client, NOT_UNDERSTOOD_GU, "f-net")
    assert r["reply"] == T("gu", "online_unreachable") and r["error_kind"] == "network" and r["retry"]
    assert models.calls == ["main-model"]  # another model would fail the same way


def test_symptoms_still_answered_offline_when_gemini_busy(client, monkeypatch):
    async def all_503(model, n):
        raise Exception("503 UNAVAILABLE")
    fake_gemini(monkeypatch, all_503)
    r = chat(client, "મને 2 દિવસથી તાવ અને શરીરમાં દુખાવો છે", "f-503-sym")
    assert r["intent"] == "SYMPTOM" and r["engine"] == "local" and not r.get("retry")
    assert T("gu", "triage_q1") in r["reply"]


def test_regional_message_goes_to_gemini_first_when_available(client, monkeypatch):
    models = fake_gemini(monkeypatch, ok)
    for lang, msg in [("ta", "எனக்கு 2 நாளாக காய்ச்சல் இருக்கிறது"), ("gu", "મને તાવ છે"), ("ur", "مجھے بخار ہے")]:
        r = chat(client, msg, f"f-first-{lang}", lang=lang)
        assert r["engine"] == "gemini", lang
    assert len(models.calls) == 3


def test_model_chain_never_repeats_the_same_model(monkeypatch):
    monkeypatch.setattr(gemini_service, "GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setattr(gemini_service, "GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
    chain = gemini_service.model_chain()
    assert chain[0] == "gemini-3.5-flash-lite" and len(chain) == 2 and len(set(chain)) == 2


@pytest.mark.parametrize("msg,kind", [
    ("429 RESOURCE_EXHAUSTED", "rate_limit"), ("503 UNAVAILABLE high demand", "busy"), ("deadline exceeded", "timeout"),
    ("404 NOT_FOUND model", "bad_model"), ("ConnectError getaddrinfo failed", "network"), ("400 API key not valid", "auth"),
])
def test_error_classification(msg, kind):
    assert gemini_service.classify_error(msg) == kind


def test_router_message_table_never_blames_internet_for_busy():
    for kind in ("busy", "timeout", "rate_limit"):
        assert router.ONLINE_ERROR_STRING[kind] == "online_busy"
    assert "internet" not in T("en", "online_busy").lower() and "internet" in T("en", "online_unreachable").lower()
