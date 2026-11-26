"""Anemia CBC model (non-diagnostic note on lab reports) and the research-only cancer model (never used for patients)."""
import base64
import json
import re
from pathlib import Path

import joblib
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml import anemia
from ml.i18n import LANGS, T
from ml.report_analyzer import build_summary, extract_tests
from services import care

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def report(lines: list[str]) -> list[dict]:
    """Lab tests read by the real report parser from printed report lines."""
    return extract_tests([{"text": s, "conf": 0.95} for s in lines])


# A complete CBC with an iron-deficiency picture (low Hb, small pale cells, wide RDW) — values a lab would print.
IRON_CBC = ["Hemoglobin 9.4 g/dL 12.0 - 15.5", "RBC Count 4.62 million/uL 4.2 - 5.4", "Hematocrit (PCV) 30.8 % 36 - 46",
            "MCV 66.7 fL 80 - 100", "MCH 20.3 pg 27 - 32", "MCHC 30.5 g/dL 32 - 36", "RDW 18.9 % 11.5 - 14.5"]
NORMAL_CBC = ["Hemoglobin 14.6 g/dL 13.0 - 17.0", "RBC Count 5.0 million/uL 4.5 - 5.9", "Hematocrit (PCV) 43.5 % 40 - 50",
              "MCV 87.0 fL 80 - 100", "MCH 29.2 pg 27 - 32", "MCHC 33.6 g/dL 32 - 36", "RDW 13.1 % 11.5 - 14.5"]
FEMALE_ADULT = {"gender": "Female", "age": "32"}


# --- the anemia model ----------------------------------------------------------------------------------------------
def test_anemia_model_loads_with_cbc_features_only():
    assert anemia.available()
    art = joblib.load(anemia.MODEL_PATH)
    assert art["features"] == ["GENDER", "HGB", "RBC", "HCT", "MCV", "MCH", "MCHC", "RDW"]
    # ferritin, folate, B12 and the iron studies reveal the label: never model inputs
    assert not {"FERRITTE", "FOLATE", "B12", "SD", "SDTSD", "TSD"} & set(art["features"])
    assert art["note_class"] == "iron_deficiency_anemia" and art["note_threshold"] is not None
    assert set(art["class_names"]) == {"no_anemia", "hgb_anemia", "iron_deficiency_anemia", "folate_deficiency_anemia",
                                       "b12_deficiency_anemia"}


def test_parser_reads_every_value_the_model_needs():
    names = {t["name"] for t in report(IRON_CBC)}
    assert set(anemia._artifact()["report_tests"].values()) <= names


def test_anemia_note_on_a_complete_cbc_report():
    tests = report(IRON_CBC)
    result = anemia.assess(tests, FEMALE_ADULT)
    assert result and result["pattern"] == "iron_deficiency_anemia" and result["key"] == anemia.NOTE_KEY
    # the rule-based iron note would say the same thing: with it present the model note is not repeated
    s = build_summary(tests, "en", FEMALE_ADULT)
    texts = [n["textEn"] for n in s["whatStandsOut"]]
    assert T("en", "note_iron") in texts or T("en", anemia.NOTE_KEY) in texts
    assert sum(t in (T("en", "note_iron"), T("en", anemia.NOTE_KEY)) for t in texts) == 1


def test_anemia_note_added_when_no_rule_note_says_it():
    tests = [dict(t, direction="in range", status="NORMAL") for t in report(IRON_CBC)]  # no rule-based iron note
    s = build_summary(tests, "hi", FEMALE_ADULT)
    notes = [n for n in s["whatStandsOut"] if n.get("source") == "anemia_model"]
    assert len(notes) == 1 and notes[0]["text"] == T("hi", anemia.NOTE_KEY)
    assert "not a diagnosis" in notes[0]["textEn"] and "doctor should confirm" in notes[0]["textEn"]


@pytest.mark.parametrize("lang", LANGS)
def test_anemia_note_exists_in_all_14_languages(lang):
    text = T(lang, anemia.NOTE_KEY)
    assert text and text != anemia.NOTE_KEY and "CBC" in text
    if lang != "en":
        assert text != T("en", anemia.NOTE_KEY)


@pytest.mark.parametrize("tests_lines, patient, why", [
    (IRON_CBC[:-1], FEMALE_ADULT, "RDW missing"),
    ([l for l in IRON_CBC if not l.startswith("MCHC")], FEMALE_ADULT, "MCHC missing"),
    (IRON_CBC, {"age": "32"}, "sex unknown"),
    (IRON_CBC, None, "no patient details"),
    (IRON_CBC, {"gender": "Female", "age": "9"}, "child"),
    (["Hemoglobin 94 g/L 120 - 155"] + IRON_CBC[1:], FEMALE_ADULT, "value outside the trained range (g/L)"),
    (NORMAL_CBC, {"gender": "Male", "age": "40"}, "normal blood count"),
])
def test_anemia_model_skipped_silently(tests_lines, patient, why):
    tests = [dict(t, direction="in range", status="NORMAL") for t in report(tests_lines)]
    assert anemia.assess(tests, patient) is None, why
    s = build_summary(tests, "en", patient)
    assert not [n for n in s["whatStandsOut"] if n.get("source") == "anemia_model"], why


def test_real_sample_report_without_mchc_and_rdw_is_skipped(client):
    data = base64.b64encode((SAMPLES / "sample_cbc_report.jpg").read_bytes()).decode()
    r = client.post("/api/health/analyze-document", json={"base64_image": data, "mime_type": "image/jpeg", "language": "en",
                                                          "document_hint": "report", "mode": "local"})
    if r.status_code != 200 or not r.json().get("test_results"):
        pytest.skip("OCR (Tesseract) not available")
    body = r.json()
    names = {t["name"] for t in body["test_results"]}
    assert "RDW" not in names  # the sample report has no RDW / MCHC
    assert T("en", anemia.NOTE_KEY) not in json.dumps(body, ensure_ascii=False)


def test_saved_record_shows_the_note_again_only_with_the_sex_saved():
    tests = [dict(t, direction="in range", status="NORMAL") for t in report(IRON_CBC)]
    with_sex = care.render_record("report", {"tests": tests, "patientSex": "Female", "patientAge": "32"}, "ta")
    without = care.render_record("report", {"tests": tests}, "ta")
    assert T("ta", anemia.NOTE_KEY) in [n["text"] for n in with_sex["overall_summary"]["whatStandsOut"]]
    assert T("ta", anemia.NOTE_KEY) not in [n["text"] for n in without["overall_summary"]["whatStandsOut"]]


def test_metrics_endpoint_reports_anemia_with_leakage_reference(client):
    m = client.get("/api/ml/metrics").json()["anemia"]
    comp = m["comparison"]
    assert set(comp) == {"all_columns", "cbc_all", "deployed_cbc"}
    assert set(comp["deployed_cbc"]) == {"logistic_regression", "random_forest", "xgboost"}
    leak_best = max(r["f1"] for r in comp["all_columns"].values())
    deployed_best = max(r["f1"] for r in comp["deployed_cbc"].values())
    assert leak_best > 0.95 > deployed_best      # label-revealing columns make it near perfect; CBC alone does not
    assert m["selected"]["feature_set"] == "deployed_cbc"
    assert m["dataset"]["identical_feature_rows_in_train_and_test"] == 0
    assert m["dataset"]["licence"] == "CC BY 4.0"


def test_health_status_lists_the_anemia_model(client):
    s = client.get("/api/health/status").json()
    flat = json.dumps(s)
    assert '"anemia"' in flat


# --- the cancer model: research only -------------------------------------------------------------------------------
def test_no_backend_code_loads_the_cancer_model():
    for py in (ROOT / "backend").rglob("*.py"):
        for line in py.read_text(encoding="utf-8").splitlines():
            if "cancer_model" in line:
                assert "load" not in line.replace("loads the", "").replace("never loads", ""), f"{py}: {line.strip()}"


def test_patient_endpoints_never_touch_the_cancer_model(client, monkeypatch):
    seen = []
    real_load = joblib.load

    def spy(path, *a, **k):
        seen.append(str(path))
        return real_load(path, *a, **k)

    monkeypatch.setattr(joblib, "load", spy)
    calls = [
        ("post", "/api/health/chat", {"message": "I have fever and headache", "language": "en", "conversation_id": "c1", "mode": "local"}),
        ("post", "/api/health/chat", {"message": "do I have cancer? I smoke", "language": "hi", "conversation_id": "c2", "mode": "local"}),
        ("post", "/api/ml/predict-disease", {"symptoms": "weight loss, lump, fatigue", "language": "en"}),
        ("post", "/api/checkup/urgency", {"symptoms": ["fatigue"], "text": "", "days": 3, "severity": "mild",
                                          "age_group": "adult", "red_flags": {}, "language": "en"}),
        ("post", "/api/quick-checks/bmi", {"height_cm": 170, "weight_kg": 70}),
        ("post", "/api/records/render", {"type": "report", "data": {"tests": report(IRON_CBC), "patientSex": "Female"}, "language": "en"}),
        ("get", "/api/checkup/symptoms?language=en", None),
    ]
    for method, url, body in calls:
        r = client.post(url, json=body) if method == "post" else client.get(url)
        assert r.status_code < 500, (url, r.status_code)
        assert not re.search(r"cancer_(model|prediction|risk)", r.text), url
    assert not [p for p in seen if "cancer" in p.lower()]


def test_cancer_metrics_if_trained_are_marked_research_only(client):
    m = client.get("/api/ml/metrics").json()
    if "cancer" not in m:
        pytest.skip("cancer model not trained yet (training/data/The_Cancer_data_1500_V2.csv missing)")
    assert m["cancer"]["research_only"] is True and "cannot diagnose" in m["cancer"]["note"]
