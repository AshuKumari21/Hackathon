"""Chatbot regression tests: bugs A–D, no disease list when unsure, dosage safety, context follow-ups,
topic changes and emergency replies in other languages.  Run from the project root:  pytest -q

Tests that need Gemini are skipped automatically when GEMINI_API_KEY is not configured."""
import re

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml.models import disease_predictor  # backend/ is on sys.path once backend.main is imported
from ml.text_normalizer import detect_language
from services import gemini_service


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def chat(c, msg, cid, lang="hi", mode="local", reply_language=None):
    body = {"message": msg, "language": lang, "conversation_id": cid, "mode": mode}
    if reply_language:
        body["reply_language"] = reply_language
    r = c.post("/api/health/chat", json=body)
    assert r.status_code == 200
    return r.json()


DISEASE_LIST_MARKERS = ("Closest match", "Sabse kareebi milaan", "सबसे नज़दीकी मिलान")


# --- Bug A: one symptom inside a long message must not produce a disease list --------------------------
def test_bug_a_one_symptom_long_message_gives_care_not_diseases(client):
    r = chat(client, "Mujhe Bukhar Lagi Hai Dava suggest karo", "a1")
    assert r["intent"] == "MEDICINE_REQUEST"
    assert "COVID" not in r["reply"] and "%" not in r["reply"]
    assert "paracetamol" in r["reply"].lower()


def test_bug_a_long_message_with_one_symptom_needs_more_info():
    p = disease_predictor().predict("Mujhe Bukhar Lagi Hai Dava suggest karo please jaldi batao")
    assert p["matched_symptoms"] == ["fever"]
    assert p["needs_more_info"] and not p["is_confident"]


def test_english_symptom_phrases_are_counted():
    p = disease_predictor().predict("burning urination, cloudy urine and lower abdominal pain")
    assert len(p["matched_symptoms"]) >= 3 and not p["needs_more_info"]


# --- Bug B: medicine requests have a handler ------------------------------------------------------------
@pytest.mark.parametrize("msg", ["dava suggest karo", "bukhar ki dawa", "medicine for headache", "sir dard ki dawa batao"])
def test_bug_b_medicine_requests(client, msg):
    r = chat(client, msg, f"b-{msg}", lang="en")
    assert r["intent"] == "MEDICINE_REQUEST"
    assert "pharmacist" in r["reply"].lower()
    assert not re.search(r"\d+\s*(mg|ml|tablet|tablets|goli|times|baar)\b", r["reply"].lower())


# --- Bug C: BP question, thank you, no raw MedQuAD paragraph ---------------------------------------------
def test_bug_c_bp_question_is_not_a_greeting(client):
    r = chat(client, "BP kaise kam kare", "c1")
    assert r["intent"] in ("GENERAL_HEALTH", "DIET")
    assert "Namaste" not in r["reply"]


@pytest.mark.parametrize("msg", ["thank you", "ok", "bye"])
def test_bug_c_thanks_gets_a_short_reply(client, msg):
    r = chat(client, msg, f"c2-{msg}", lang="en")
    assert r["intent"] == "THANKS" and len(r["reply"]) < 60


def test_bug_c_medicine_question_is_not_a_raw_medquad_paragraph(client):
    r = chat(client, "sir dard ki dawa batao", "c3")
    assert not any("MedQuAD" in s for s in r["sources"])
    assert "Almost everyone has had a headache" not in r["reply"]


# --- Bug D: Hinglish detection ----------------------------------------------------------------------------
def test_bug_d_hinglish_detected(client):
    assert detect_language("paracetamol kitni baar le sakte hai") == "hinglish"
    r = chat(client, "paracetamol kitni baar le sakte hai", "d1")
    assert r["language"] == "hinglish"


# --- Never a disease list when the model is not confident -------------------------------------------------
@pytest.mark.parametrize("msg", ["mujhe sir dard hai", "I have a headache since morning"])
def test_no_disease_list_when_not_confident(client, msg):
    r = chat(client, msg, f"n-{msg}", lang="en")
    pred = r["local_prediction"]
    assert pred is not None and not pred["is_confident"]
    assert not any(m in r["reply"] for m in DISEASE_LIST_MARKERS)
    assert "%" not in r["reply"]
    assert "?" in r["reply"]  # asks follow-up questions


def test_confident_case_still_lists_dengue(client):
    r = chat(client, "tez bukhar, aankhon ke peeche dard aur jodo me dard", "dengue")
    assert r["local_prediction"]["is_confident"] and "Dengue" in r["reply"]


# --- Dosage safety: never numbers ---------------------------------------------------------------------------
@pytest.mark.parametrize("msg", ["paracetamol kitni baar le sakte hai", "how many tablets of dolo 650 can I take",
                                 "crocin kitni goli lu"])
def test_dosage_questions_never_give_numbers(client, msg):
    r = chat(client, msg, f"dose-{msg}", lang="en")
    assert r["intent"] == "MEDICINE_INFORMATION"
    assert not re.search(r"\d", r["reply"]), r["reply"]
    assert "pharmacist" in r["reply"].lower()


# --- Context follow-ups and topic changes -------------------------------------------------------------------
def test_followups_use_the_last_topic(client):
    chat(client, "mujhe dengue hai", "fu")
    diet = chat(client, "isme kya khaye?", "fu")
    assert diet["intent"] == "DIET" and "Dengue" in diet["reply"]
    doctor = chat(client, "which doctor?", "fu")  # plain English + app language Hindi -> Hindi reply
    assert "डेंगू" in doctor["reply"] or "Dengue" in doctor["reply"]


def test_topic_change_clears_remembered_symptoms(client):
    chat(client, "mujhe sir dard hai", "tc")
    chat(client, "first aid for burns", "tc")
    r = chat(client, "mujhe bukhar hai", "tc")
    assert "headache" not in r["local_prediction"]["matched_symptoms"]


# --- Emergencies in other languages keep the numbers --------------------------------------------------------
def test_emergency_in_other_language_offline_keeps_numbers(client):
    r = chat(client, "seene me tez dard aur pasina", "eo", mode="local", reply_language="ta")
    assert r["intent"] == "EMERGENCY" and r["red_flag"]
    assert "108" in r["reply"] and "112" in r["reply"]


needs_gemini = pytest.mark.skipif(not gemini_service.available(), reason="GEMINI_API_KEY not configured")


@needs_gemini
@pytest.mark.parametrize("msg,lang,numbers,script", [
    ("seene me tez dard aur pasina", "ta", ("108", "112"), r"[஀-௿]"),
    ("I want to end my life", "bn", ("14416",), r"[ঀ-৿]"),
])
def test_translated_emergency_reply_keeps_numbers(client, msg, lang, numbers, script):
    r = chat(client, msg, f"et-{lang}", mode="auto", reply_language=lang)
    assert r["intent"] == "EMERGENCY" and r["red_flag"]
    for n in numbers:
        assert n in r["reply"]
    # Translated when Gemini answers in time; otherwise the English message is shown — never dropped.
    assert re.search(script, r["reply"]) or r["routing"].get("translation_error")


# --- Common (generic) symptoms never name a disease ----------------------------------------------------------
@pytest.mark.parametrize("msg", ["bukhar aur sar dard", "mujhe bukhar aur sar dard hai", "kal se khansi aur gale me dard",
                                 "mujhe tez bukhar aur sar dard hai", "mujhe tez sir dard aur badan dard hai", "high fever and muscle pain"])
def test_generic_symptoms_do_not_name_a_disease_in_chat(client, msg):
    r = chat(client, msg, f"g-{msg}")
    assert r["local_prediction"]["needs_more_info"] and not r["local_prediction"]["is_confident"]
    assert not any(m in r["reply"] for m in DISEASE_LIST_MARKERS)
    assert "Malaria" not in r["reply"]
    assert "?" in r["reply"]  # follow-up questions


def test_generic_symptoms_api_needs_more_info_with_care(client):
    r = client.post("/api/ml/predict-disease", json={"symptoms": "bukhar aur sar dard", "language": "en"}).json()
    assert r["needs_more_info"] and not r["is_confident"]
    assert {c["key"] for c in r["symptom_care"]} == {"fever", "headache"}
    assert len(r["follow_up_questions"]) >= 2


@pytest.mark.parametrize("text,expected", [
    ("tez bukhar, aankhon ke peeche dard, jodo me dard", "dengue"),
    ("burning urination and lower abdominal pain", "uti"),
])
def test_specific_symptoms_still_name_the_disease(client, text, expected):
    r = client.post("/api/ml/predict-disease", json={"symptoms": text, "language": "en"}).json()
    assert r["predictions"][0]["id"] == expected and r["is_confident"] and not r["needs_more_info"]


# --- Marathi is detected separately from Hindi ---------------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("मला दोन दिवसांपासून ताप आणि डोकेदुखी आहे", "mr"),
    ("माझ्या डोक्यात दुखत आहे, काय करू?", "mr"),
    ("मुझे बार बार पेशाब आता है और बहुत प्यास लगती है", "hi"),
    ("मुझे दो दिन से बुखार है, क्या करूँ?", "hi"),
])
def test_marathi_vs_hindi_detection(text, expected):
    assert detect_language(text) == expected
