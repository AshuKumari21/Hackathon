"""Server-generated text in the user's language (offline translation files, backend/ml/i18n.py) and the
"soft emergency" rule for the intent model.  Run from the project root:  pytest -q"""
import base64
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml import chat_engine, i18n  # backend/ is on sys.path once backend.main is imported
from ml.i18n import T
from ml.knowledge import diseases

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = {"ta": r"[஀-௿]", "te": r"[ఀ-౿]", "bn": r"[ঀ-৿]", "ur": r"[؀-ۿ]", "hi": r"[ऀ-ॿ]"}
LANGS = ["hi", "bn", "te", "mr", "ta", "gu", "kn", "ml", "pa", "or", "as", "ur", "bho"]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def chat(c, msg, cid, reply_language="en", mode="local", lang="en"):
    r = c.post("/api/health/chat", json={"message": msg, "language": lang, "conversation_id": cid, "mode": mode,
                                         "reply_language": reply_language})
    assert r.status_code == 200
    return r.json()


def _b64(name):
    return base64.b64encode((ROOT / "samples" / name).read_bytes()).decode()


# --- Part A: the intent model alone must be sure before the full emergency message is shown ---------------------
def test_low_confidence_model_emergency_is_not_an_alarm(client):
    r = chat(client, "tez sir dard aur badan dard", "soft-1")
    assert r["intent"] != "EMERGENCY" and not r["red_flag"]
    assert r["intent"] == "SYMPTOM"
    assert T("en", "soft_emergency") in r["reply"] and "108" in r["reply"]
    assert "This may be a medical emergency" not in r["reply"]


@pytest.mark.parametrize("lang", ["hi", "ta", "te", "ur"])
def test_soft_emergency_line_is_in_users_language(client, lang):
    r = chat(client, "tez sir dard aur badan dard", f"soft-{lang}", reply_language=lang)
    assert r["intent"] != "EMERGENCY"
    assert T(lang, "soft_emergency") in r["reply"] and "108" in r["reply"]


def _fake_intents(monkeypatch, top):
    class Fake:
        def predict_top(self, text, k=2):
            return top[:k]
    monkeypatch.setattr(chat_engine, "intent_classifier", lambda: Fake())


def test_confident_model_emergency_keeps_full_message(monkeypatch):
    _fake_intents(monkeypatch, [("EMERGENCY", 0.75), ("SYMPTOM", 0.2)])
    out = chat_engine.respond("mera dost ajeeb sa ho gaya hai", "en", chat_engine.ChatState())
    assert out["intent"] == "EMERGENCY" and out["red_flag"] and "soft_emergency" not in out
    assert "108" in out["reply"] and "112" in out["reply"]


def test_threshold_is_exactly_060(monkeypatch):
    _fake_intents(monkeypatch, [("EMERGENCY", 0.60), ("SYMPTOM", 0.3)])
    assert chat_engine.respond("kuch theek nahi lag raha", "en", chat_engine.ChatState())["intent"] == "EMERGENCY"
    _fake_intents(monkeypatch, [("EMERGENCY", 0.59), ("GENERAL_HEALTH", 0.3)])
    out = chat_engine.respond("kuch theek nahi lag raha", "en", chat_engine.ChatState())
    assert out["intent"] != "EMERGENCY" and out["soft_emergency"] == 0.59 and "108" in out["reply"]


def test_rule_based_emergency_unchanged(client):
    r = chat(client, "seene me tez dard aur pasina", "rule-1")
    assert r["intent"] == "EMERGENCY" and r["red_flag"] and "108" in r["reply"]


# --- predict-disease in Tamil / Telugu ------------------------------------------------------------------------
@pytest.mark.parametrize("lang", ["ta", "te"])
def test_predict_disease_translated(client, lang):
    r = client.post("/api/ml/predict-disease", json={"symptoms": "tez bukhar, aankhon ke peeche dard, jodo me dard",
                                                     "language": lang}).json()
    dengue = diseases()["dengue"]
    top = r["predictions"][0]
    assert top["id"] == "dengue" and top["name"] == dengue["name_en"]  # English kept for matching
    assert top["display_name"] == dengue[f"name_{lang}"] and re.search(SCRIPT[lang], top["display_name"])
    assert r["top_info"]["self_care"] == dengue[f"care_{lang}"]
    assert all(re.search(SCRIPT[lang], s) for s in r["top_info"]["self_care"] + r["top_info"]["urgent_signs"])
    assert re.search(SCRIPT[lang], r["top_info"]["description"]) and re.search(SCRIPT[lang], r["top_info"]["specialist"])


@pytest.mark.parametrize("lang", ["ta", "te", "ur"])
def test_recognised_symptoms_shown_in_users_language(client, lang):
    r = client.post("/api/ml/predict-disease", json={"symptoms": "tez bukhar, aankhon ke peeche dard, jodo me dard",
                                                     "language": lang}).json()
    assert "pain behind the eyes" in r["matched_symptoms"]  # English kept for logic
    assert len(r["matched_symptoms_display"]) == len(r["matched_symptoms"])
    assert all(re.search(SCRIPT[lang], s) for s in r["matched_symptoms_display"])


def test_standard_range_label_translated(client):
    r = client.post("/api/health/analyze-document", json={"base64_image": _b64("sample_cbc_report.jpg"), "mime_type": "image/jpeg",
                                                         "language": "bn", "mode": "local"}).json()
    standard = [t for t in r["test_results"] if t.get("referenceSource") == "standard"]
    assert standard, "the sample report has at least one value without a printed range"
    for t in standard:
        assert "standard adult range" not in t["referenceRange"] and T("bn", "ref_standard") in t["referenceRange"]
        assert t["referenceRange_en"].endswith("(standard adult range)")


@pytest.mark.parametrize("lang", ["ta", "te"])
def test_predict_common_symptoms_care_translated(client, lang):
    r = client.post("/api/ml/predict-disease", json={"symptoms": "bukhar aur sar dard", "language": lang}).json()
    assert r["needs_more_info"]
    for c in r["symptom_care"]:
        assert re.search(SCRIPT[lang], c["name"]) and all(re.search(SCRIPT[lang], s) for s in c["care"])
    assert len(r["follow_up_questions"]) == 3 and all(re.search(SCRIPT[lang], q) for q in r["follow_up_questions"])


# --- analyze-document in Bengali ------------------------------------------------------------------------------
def test_analyze_document_bengali(client):
    r = client.post("/api/health/analyze-document", json={"base64_image": _b64("sample_cbc_report.jpg"), "mime_type": "image/jpeg",
                                                         "language": "bn", "mode": "local"}).json()
    tests = {t["name"]: t for t in r["test_results"]}
    assert {"Hemoglobin", "Platelet Count", "HbA1c"} <= set(tests)  # English names kept for logic / boxes
    bn = json.loads((ROOT / "backend/knowledge/i18n/content/bn.json").read_text(encoding="utf-8"))["lab_tests"]
    for name in ("Hemoglobin", "Platelet Count", "HbA1c"):
        assert tests[name]["explanation"] == bn[name]["explanation"] and re.search(SCRIPT["bn"], tests[name]["explanation"])
        assert tests[name]["explanation_en"] and not re.search(SCRIPT["bn"], tests[name]["explanation_en"])
        assert tests[name]["displayName"] == bn[name]["name"]
    s = r["overall_summary"]
    assert re.search(SCRIPT["bn"], s["plainLanguageOverview"]) and re.search(SCRIPT["bn"], r["document_type_label"])
    assert all(re.search(SCRIPT["bn"], x["text"]) for x in s["whatStandsOut"])
    assert all(re.search(SCRIPT["bn"], q) for q in r["doctor_questions"])


def test_scan_prescription_telugu(client):
    r = client.post("/api/health/scan-prescription", json={"base64_image": _b64("sample_prescription.jpg"), "mime_type": "image/jpeg",
                                                          "language": "te", "mode": "local"}).json()
    meds = r["medicines"]
    assert len(meds) >= 3
    for m in meds:
        assert not re.search(SCRIPT["te"], m["genericName"] + m["brandName"])  # names never translated
        assert re.search(SCRIPT["te"], m["commonUse"]) and re.search(SCRIPT["te"], m["specialInstructions"])
        if m["frequency"]:
            assert re.search(SCRIPT["te"], m["frequency"]) and m["frequency_en"]
        if m["duration"]:
            assert re.findall(r"\d+", m["duration"]) == re.findall(r"\d+", m["duration_en"])


# --- English fallback: never an empty field -------------------------------------------------------------------
def test_missing_translation_falls_back_to_english(monkeypatch):
    real = i18n._load

    def without_tamil(kind, lang):
        return {} if lang == "ta" else real(kind, lang)
    monkeypatch.setattr(i18n, "_load", without_tamil)
    assert T("ta", "soft_emergency") == T("en", "soft_emergency")
    assert i18n.care("fever", "ta") == i18n.care("fever", "en")
    assert i18n.first_aid("burn", "ta") == i18n.first_aid("burn", "en")
    assert i18n.lab_test("Hemoglobin", "Oxygen carrier.", "ta") == ("Hemoglobin", "Oxygen carrier.")
    reply = chat_engine.respond("mujhe bukhar hai", "ta", chat_engine.ChatState())["reply"]
    assert reply.strip() and T("en", "disclaimer") in reply


def test_partial_translation_falls_back_per_field():
    d = {"name_en": "Dengue", "desc_en": "A viral fever.", "care_en": ["Rest", "Fluids"], "urgent_en": ["Bleeding"],
         "specialist": "General Physician", "name_te": "డెంగ్యూ", "care_te": ["విశ్రాంతి"], "desc_te": ""}
    assert i18n.disease(d, "name", "te") == "డెంగ్యూ"
    assert i18n.disease(d, "care", "te") == ["Rest", "Fluids"]  # wrong length -> English
    assert i18n.disease(d, "desc", "te") == "A viral fever."  # empty -> English
    assert i18n.disease(d, "specialist", "te") == "General Physician"
    assert i18n.medicine({"use_en": "Fever", "caution_en": "Liver"}, "use", "bn") == "Fever"


def test_unknown_language_gets_english(client):
    r = client.post("/api/ml/predict-disease", json={"symptoms": "burning urination and lower abdominal pain", "language": "xx"}).json()
    top = r["predictions"][0]
    assert top["display_name"] == top["name"] and r["top_info"]["self_care"] == diseases()[top["id"]]["care_en"]


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_has_complete_core_strings(lang):
    for key in ("disclaimer", "soft_emergency", "note_translation", "ask_again", "closest_match", "rep_overview", "rx_unclear",
                "ref_standard"):
        assert i18n.has(lang, key), (lang, key)
    for n in ("108",):
        assert n in T(lang, "soft_emergency")


# --- chat offline in other languages -------------------------------------------------------------------------
def test_chat_offline_reply_in_telugu(client):
    r = chat(client, "mujhe 2 din se bukhar hai", "te-1", reply_language="te")
    assert r["engine"].startswith("local") and re.search(SCRIPT["te"], r["reply"])
    assert T("te", "note_translation") not in r["reply"]  # fully translated offline


def test_unreadable_message_offline_asks_in_users_language(client):
    # no symptom words in it ("where is this hospital?") — symptom sentences are understood offline now
    r = chat(client, "ఈ ఆసుపత్రి ఎక్కడ ఉంది?", "te-2", reply_language="te")
    assert r["reply"] == T("te", "ask_again") and "108" in r["reply"]


def test_english_only_answer_offline_gets_note(client):
    # MedQuAD answers exist only in English: offline, the user gets them with a short note in their language.
    r = chat(client, "what is glaucoma", "ur-1", reply_language="ur")
    assert "MedQuAD" in " ".join(r["sources"])
    assert r["reply"].startswith(f"({T('ur', 'note_translation')})")
