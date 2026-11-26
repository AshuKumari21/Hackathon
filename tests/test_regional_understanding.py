"""Offline understanding of symptom messages written in the other app languages (Gujarati, Tamil, Telugu, …).
The online helper (Gemini) is switched off in these tests, so everything is answered by the local engine, in the user's
language, with the same common-symptom rule as English / Hindi.  Run from the project root:  pytest -q"""
import re

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml import i18n  # backend/ is on sys.path once backend.main is imported
from ml.i18n import T
from ml.knowledge import diseases
from ml.models import recognise_symptoms
from ml.safety import REGIONAL_RED_FLAGS
from services import gemini_service

SCRIPT = {"gu": r"[઀-૿]", "ta": r"[஀-௿]", "te": r"[ఀ-౿]", "bn": r"[ঀ-৿]", "as": r"[ঀ-৿]", "mr": r"[ऀ-ॿ]",
          "bho": r"[ऀ-ॿ]", "ur": r"[؀-ۿ]", "kn": r"[ಀ-೿]", "ml": r"[ഀ-ൿ]", "pa": r"[਀-੿]", "or": r"[଀-୿]"}
GUJARATI = "મને 2 દિવસથી તાવ અને શરીરમાં દુખાવો છે"  # the message from the bug report
# "fever and body ache for 2 days" the way people type it in each language
FEVER_BODY_ACHE = {
    "ta": "எனக்கு 2 நாளா காய்ச்சலும் உடம்பு வலியும் இருக்கு",
    "te": "నాకు 2 రోజులుగా జ్వరం, ఒళ్ళు నొప్పులు ఉన్నాయి",
    "bn": "আমার 2 দিন ধরে জ্বর আর গায়ে ব্যথা",
    "mr": "मला 2 दिवसांपासून ताप आहे आणि अंग दुखतंय",
    "ur": "مجھے 2 دن سے بخار اور جسم میں درد ہے",
    "kn": "ನನಗೆ 2 ದಿನದಿಂದ ಜ್ವರ ಮತ್ತು ಮೈಕೈ ನೋವು ಇದೆ",
    "ml": "എനിക്ക് 2 ദിവസമായി പനിയും ശരീരവേദനയും ഉണ്ട്",
    "pa": "ਮੈਨੂੰ 2 ਦਿਨਾਂ ਤੋਂ ਬੁਖਾਰ ਅਤੇ ਸਰੀਰ ਵਿੱਚ ਦਰਦ ਹੈ",
    "or": "ମୋର 2 ଦିନ ହେଲା ଜ୍ୱର ଆଉ ଦେହ ବିନ୍ଧା",
    "as": "মোৰ 2 দিনৰ পৰা জ্বৰ আৰু গা বিষ",
    "bho": "हमरा 2 दिन से बोखार बा आ देह टूटत बा",
}
TAMIL_DENGUE = "3 நாளா கடுமையான காய்ச்சல், கண்ணுக்குப் பின்னால் வலி, மூட்டு வலியும் இருக்கு"
DISEASE_MARKER_KEYS = ("closest_match", "other_possibilities")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def no_gemini(monkeypatch):
    monkeypatch.setattr(gemini_service, "_client", None)  # online helper not available


def chat(c, msg, lang, cid, mode="auto"):
    r = c.post("/api/health/chat", json={"message": msg, "language": lang, "conversation_id": cid, "mode": mode,
                                         "reply_language": lang})
    assert r.status_code == 200
    return r.json()


def _no_disease_named(reply, lang):
    head = T(lang, "closest_match", name="").replace("*", "").strip()
    return head not in reply.replace("*", "")


def test_gujarati_bug_report_answered_locally_in_gujarati(client):
    r = chat(client, GUJARATI, "gu", "gu-bug")
    assert r["engine"] == "local" and r["intent"] == "SYMPTOM" and not r.get("retry")
    assert {"fever", "body ache"} <= set(r["local_prediction"]["matched_symptoms"])
    reply = r["reply"]
    # fever + body-ache care in Gujarati, follow-up questions, and no disease named (only common symptoms)
    assert i18n.care("fever", "gu")["name"] in reply and i18n.care("body_ache", "gu")["name"] in reply
    assert i18n.care("fever", "gu")["care"][0] in reply
    assert T("gu", "triage_q1") in reply and T("gu", "guide_better") in reply
    assert T("gu", "generic_note") in reply and _no_disease_named(reply, "gu")
    assert reply != T("gu", "ask_again") and T("gu", "online_busy") not in reply
    assert len(re.findall(SCRIPT["gu"], reply)) > 100


@pytest.mark.parametrize("lang", ["ta", "te", "bn", "mr", "ur"])
def test_fever_body_ache_in_other_languages(client, lang):
    r = chat(client, FEVER_BODY_ACHE[lang], lang, f"fb-{lang}")
    assert r["engine"] == "local" and r["intent"] == "SYMPTOM", lang
    assert {"fever", "body ache"} <= set(r["local_prediction"]["matched_symptoms"])
    assert r["local_prediction"]["needs_more_info"] and _no_disease_named(r["reply"], lang)
    assert i18n.care("fever", lang)["name"] in r["reply"] and T(lang, "triage_q1") in r["reply"]
    assert re.search(SCRIPT[lang], r["reply"])


@pytest.mark.parametrize("lang", sorted(FEVER_BODY_ACHE))
def test_every_language_recognises_fever_and_body_ache(lang):
    assert {"fever", "body ache"} <= set(recognise_symptoms(FEVER_BODY_ACHE[lang])), lang


def test_tamil_specific_symptoms_still_name_dengue(client):
    assert {"pain behind the eyes", "joint pain"} <= set(recognise_symptoms(TAMIL_DENGUE))
    p = client.post("/api/ml/predict-disease", json={"symptoms": TAMIL_DENGUE, "language": "ta"}).json()
    assert p["predictions"][0]["id"] == "dengue" and p["is_confident"] and not p["needs_more_info"]
    r = chat(client, TAMIL_DENGUE, "ta", "ta-dengue")
    assert r["intent"] == "SYMPTOM" and T("ta", "closest_match", name=diseases()["dengue"]["name_ta"]) in r["reply"]


def test_not_understood_message_without_online_helper_asks_simply(client):
    r = chat(client, "આ હોસ્પિટલ ક્યાં છે?", "gu", "gu-unknown")  # "where is this hospital?"
    assert r["reply"] == T("gu", "ask_again")
    for lang in ("en", "gu", "ta", "hi"):
        assert "internet" not in T(lang, "ask_again").lower()


@pytest.mark.parametrize("text", ["ઝાડ નીચે બેઠો હતો", "ڈاکٹر کب دستیاب ہیں", "আমি খুব কাহিল", "ਇਸ ਦਾ ਮਤਲਬ ਕੀ ਹੈ", "ഇത് എന്റെ ചുമതലയാണ്"])
def test_everyday_words_are_not_mistaken_for_symptoms(text):
    assert recognise_symptoms(text) == []  # tree, available, exhausted, meaning, responsibility


@pytest.mark.parametrize("lang", sorted(REGIONAL_RED_FLAGS))
def test_emergency_phrases_still_win_with_online_helper_off(client, lang):
    for cat, phrase, _meaning in REGIONAL_RED_FLAGS[lang]:
        if cat in ("cardiac", "breathing", "self_harm"):
            r = chat(client, phrase, lang, f"em-{lang}-{cat}")
            assert r["intent"] == "EMERGENCY" and r["red_flag"], (lang, cat)
            assert ("14416" if cat == "self_harm" else "108") in r["reply"]
