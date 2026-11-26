"""Bhojpuri users are answered in Bhojpuri — offline (translation files) and online (Gemini is asked for Bhojpuri)."""
import asyncio

import pytest

import backend.main  # noqa: F401  (puts backend/ on sys.path)
from ml import chat_engine
from ml.i18n import T
from services import gemini_service, router

BHO_MSG = "हमरा के दू दिन से बुखार आ सिर दरद बा"   # Devanagari — the same script as Hindi


@pytest.mark.parametrize("ui, reply, expected", [
    ("bho", "bho", "bho"),     # Bhojpuri chosen in the chat-language chips
    ("bho", "auto", "bho"),    # Auto-detect: Devanagari from a Bhojpuri user is Bhojpuri, not Hindi
    ("bho", None, "bho"),      # older clients without a chat language
    ("hi", "auto", "hi"),      # a Hindi user stays Hindi
    ("en", "auto", "hi"),
    ("bho", "hi", "hi"),       # the user explicitly chose Hindi
])
def test_resolve_language_bhojpuri(ui, reply, expected):
    assert chat_engine.resolve_language(ui, reply, BHO_MSG) == expected


@pytest.mark.parametrize("message", ["namaste", BHO_MSG, "डेंगू का होला?"])
def test_offline_reply_is_bhojpuri_not_hindi(message):
    bho = chat_engine.respond(message, "bho", chat_engine.ChatState())
    hi = chat_engine.respond(message, "hi", chat_engine.ChatState())
    assert bho["reply"].strip() and bho["reply"] != hi["reply"]
    assert not bho.get("needs_translation")


def test_offline_greeting_uses_bhojpuri_strings():
    assert T("bho", "greeting") != T("hi", "greeting")
    out = chat_engine.respond("namaste", "bho", chat_engine.ChatState())
    assert out["intent"] == "GREETING"
    assert "बताईं" in out["reply"]          # Bhojpuri imperative ("tell me"); Hindi would be "बताइए"


def test_chat_endpoint_offline_answers_in_bhojpuri():
    out = asyncio.run(router.route_chat("namaste", "bho", "bho-offline", mode="local", reply_language="bho"))
    assert out["language"] == "bho" and out["routing"]["reply_language"] == "bho"
    assert out["reply"] == chat_engine.respond("namaste", "bho", chat_engine.ChatState())["reply"]


def test_gemini_is_asked_to_reply_in_bhojpuri(monkeypatch):
    seen = {}

    async def fake_generate(prompt, *args, **kwargs):
        seen["prompt"] = prompt
        return {"reply": "रउआ आराम करीं आ खूब पानी पीहीं।", "intent": "GENERAL_HEALTH", "confidence": 0.9}

    monkeypatch.setattr(gemini_service, "available", lambda: True)
    monkeypatch.setattr(gemini_service, "_generate", fake_generate)
    out = asyncio.run(router.route_chat(BHO_MSG, "bho", "bho-online", mode="gemini", reply_language="auto"))
    assert out["engine"] == "gemini" and out["language"] == "bho"
    assert "REPLY LANGUAGE: Bhojpuri" in seen["prompt"] and "not Hindi" in seen["prompt"]


# --- Bhojpuri ready-made safety messages (safety.py additions) ----------------------------------------------------
from ml.safety import MESSAGES, SELF_HARM_MESSAGES, emergency_message  # noqa: E402


def test_bhojpuri_emergency_message_has_108_and_112_only():
    msg = emergency_message("bho")
    assert msg == MESSAGES["bho"] and msg != MESSAGES["hi"]
    assert "108" in msg and "112" in msg and "14416" not in msg
    assert "करीं" in msg  # Bhojpuri imperative, not Hindi "करें"


def test_bhojpuri_self_harm_message_has_14416():
    msg = emergency_message("bho", self_harm=True)
    assert msg == SELF_HARM_MESSAGES["bho"] and msg != SELF_HARM_MESSAGES["hi"]
    assert "14416" in msg and "112" in msg and "Tele-MANAS" in msg


def test_other_languages_unchanged_by_the_bhojpuri_addition():
    assert emergency_message("mr") == MESSAGES["mr"]          # Marathi keeps its own message
    assert emergency_message("xx") == MESSAGES["en"]          # unknown language -> English, as before
    assert emergency_message("hi") == MESSAGES["hi"]


@pytest.mark.parametrize("text, self_harm", [
    ("I have severe chest pain and cannot breathe", False),
    ("I want to kill myself", True),
])
def test_bhojpuri_chat_shows_bhojpuri_safety_message(text, self_harm):
    out = asyncio.run(router.route_chat(text, "bho", f"bho-safety-{self_harm}", mode="local", reply_language="bho"))
    assert out["intent"] == "EMERGENCY" and out["red_flag"]
    expected = SELF_HARM_MESSAGES["bho"] if self_harm else MESSAGES["bho"]
    assert out["reply"].startswith(expected)
