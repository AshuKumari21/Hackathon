"""Backend tests — run from the project root:  pytest -q"""
import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def chat(c, msg, cid="t", mode="local", lang="en"):
    r = c.post("/api/health/chat", json={"message": msg, "language": lang, "conversation_id": cid, "mode": mode})
    assert r.status_code == 200
    return r.json()


def test_status(client):
    s = client.get("/api/health/status").json()
    assert s["status"] == "ok"
    assert all(v["loaded"] for v in s["local_models"].values())


@pytest.mark.parametrize("text,expected", [
    ("tez bukhar, aankhon ke peeche dard, jodo me dard", "dengue"),
    ("मुझे बार बार पेशाब आता है और बहुत प्यास लगती है, थकान भी", "diabetes"),
    ("burning urination and lower abdominal pain, cloudy urine", "uti"),
    ("loss of smell, loss of taste, fever and dry cough", "covid19"),
    ("cough for more than two weeks, night sweats, weight loss, blood in sputum", "tuberculosis"),
])
def test_disease_prediction(client, text, expected):
    r = client.post("/api/ml/predict-disease", json={"symptoms": text, "language": "en"}).json()
    assert r["predictions"][0]["id"] == expected
    assert r["is_confident"]


def test_single_symptom_is_not_confident(client):
    r = client.post("/api/ml/predict-disease", json={"symptoms": "sir dard", "language": "hi"}).json()
    assert r["needs_more_info"] and not r["is_confident"]


@pytest.mark.parametrize("msg", ["seene me tez dard aur pasina", "he is unconscious", "I want to kill myself", "saans nahi aa rahi"])
def test_emergency_always_local_and_flagged(client, msg):
    r = chat(client, msg, mode="auto")
    assert r["intent"] == "EMERGENCY" and r["red_flag"] and r["engine"] == "local"


def test_self_harm_gives_helpline(client):
    assert "14416" in chat(client, "I want to end my life")["reply"]


def test_multi_turn_symptom_memory(client):
    first = chat(client, "mujhe sir dard hai", cid="mt")
    assert first["routing"]["reason"].startswith("safety rule / clarifying")
    second = chat(client, "aur tez bukhar, aankhon ke peeche dard aur jodo me dard", cid="mt")
    assert second["intent"] == "SYMPTOM" and "Dengue" in second["reply"]


@pytest.mark.parametrize("msg,intent", [
    ("Dolo 650 kis kaam aati hai", "MEDICINE_INFORMATION"),
    ("diabetes me kya khana chahiye", "DIET"),
    ("first aid for burns", "FIRST_AID"),
    ("my hemoglobin is 9.1 and tsh 7", "MEDICAL_REPORT"),
    ("namaste", "GREETING"),
])
def test_intents(client, msg, intent):
    assert chat(client, msg, cid=f"i-{intent}")["intent"] == intent


def test_offline_mode_never_uses_gemini(client):
    r = chat(client, "what is glaucoma", mode="local")
    assert r["engine"].startswith("local") and "offline" in r["routing"]["reason"]


def _b64(name):
    return base64.b64encode((ROOT / "samples" / name).read_bytes()).decode()


def test_prescription_ocr(client):
    r = client.post("/api/health/analyze-document", json={"base64_image": _b64("sample_prescription.jpg"), "mime_type": "image/jpeg",
                                                         "document_hint": "prescription", "mode": "local"}).json()
    assert r["is_prescription"] and len(r["medicines"]) >= 3
    assert all(m["genericName"] for m in r["medicines"])


def test_lab_report_ocr(client):
    r = client.post("/api/health/analyze-document", json={"base64_image": _b64("sample_cbc_report.jpg"), "mime_type": "image/jpeg",
                                                         "mode": "local"}).json()
    assert r["document_type"] == "CBC_REPORT"
    names = {t["name"] for t in r["test_results"]}
    assert {"Hemoglobin", "Platelet Count", "HbA1c"} <= names
    assert "plainLanguageOverview" in r["overall_summary"]  # camelCase contract with the frontend


def test_scan_prescription_legacy_schema(client):
    r = client.post("/api/health/scan-prescription", json={"base64_image": _b64("sample_prescription.jpg"), "mime_type": "image/jpeg", "mode": "local"}).json()
    for key in ("is_prescription", "medicines", "confidence_score", "raw_ocr_text", "engine"):
        assert key in r


def test_rejects_bad_upload(client):
    r = client.post("/api/health/analyze-document", json={"base64_image": "abc", "mime_type": "text/plain"})
    assert r.status_code == 400


def test_metrics_and_stats(client):
    m = client.get("/api/ml/metrics").json()
    assert m["disease"]["selected_model"] and len(m["disease"]["labels"]) == 30
    assert "modules" in client.get("/api/system/stats").json()
