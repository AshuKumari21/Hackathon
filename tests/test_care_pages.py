"""Diet guides, reminder times, specialists, saved-record rendering and the conditional home-care rules.
Run from the project root:  pytest -q"""
import base64
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml import checkup  # backend/ is on sys.path once backend.main is imported
from ml.reminders import suggest_times

ROOT = Path(__file__).resolve().parents[1]
DEVANAGARI, TELUGU = r"[ऀ-ॿ]", r"[ఀ-౿]"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# --- diet guides -------------------------------------------------------------------------------------------------
def test_diet_condition_list(client):
    r = client.get("/api/guides/diet", params={"language": "hi"}).json()
    ids = [c["id"] for c in r["conditions"]]
    assert "diabetes" in ids and "gastritis" in ids and "common_cold" not in ids  # only conditions with a guide
    diabetes = next(c for c in r["conditions"] if c["id"] == "diabetes")
    assert re.search(DEVANAGARI, diabetes["name"])


def test_diet_guide_translated(client):
    r = client.get("/api/guides/diet/diabetes", params={"language": "hi"}).json()
    assert r["id"] == "diabetes" and len(r["tips"]) >= 3 and all(re.search(DEVANAGARI, t) for t in r["tips"])


def test_diet_guide_english_and_alias(client):
    en = client.get("/api/guides/diet/gastritis", params={"language": "en"}).json()
    gerd = client.get("/api/guides/diet/gerd", params={"language": "en"}).json()
    assert en["tips"] == gerd["tips"]  # gastritis shares the GERD guide


def test_diet_guide_unknown_condition(client):
    assert client.get("/api/guides/diet/common_cold").status_code == 404


# --- frequency -> reminder times ----------------------------------------------------------------------------------
@pytest.mark.parametrize("frequency,times", [
    ("OD", ["08:00"]), ("Once daily (OD)", ["08:00"]),
    ("BD", ["08:00", "20:00"]), ("Twice daily (BD)", ["08:00", "20:00"]),
    ("TDS", ["08:00", "14:00", "20:00"]), ("tid", ["08:00", "14:00", "20:00"]),
    ("QID", ["08:00", "12:00", "16:00", "20:00"]),
    ("1-0-1", ["08:00", "21:00"]), ("Twice daily — morning & night (1-0-1)", ["08:00", "21:00"]),
    ("0-0-1", ["21:00"]), ("1-1-1", ["08:00", "14:00", "21:00"]), ("1-0-0", ["08:00"]),
    ("HS", ["21:30"]), ("At bedtime (HS)", ["21:30"]),
])
def test_frequency_to_times(frequency, times):
    r = suggest_times(frequency)
    assert r["times"] == times and r["known"] and not r["as_needed"]


@pytest.mark.parametrize("frequency", ["SOS", "Only when needed (SOS)", "prn"])
def test_sos_has_no_fixed_times(frequency):
    r = suggest_times(frequency)
    assert r["as_needed"] and r["times"] == []


@pytest.mark.parametrize("frequency", ["", "after food", "as advised"])
def test_unknown_frequency_invents_nothing(frequency):
    r = suggest_times(frequency)
    assert not r["known"] and r["times"] == []


def test_reminder_suggest_endpoint(client):
    r = client.post("/api/reminders/suggest", json={"medicines": [{"name": "Augmentin 625", "frequency": "Twice daily (BD)"},
                                                                 {"name": "Montair LC", "frequency": "At bedtime (HS)"}]}).json()
    s = r["suggestions"]
    assert s[0]["times"] == ["08:00", "20:00"] and s[1]["times"] == ["21:30"]
    assert all("dose" not in k and "dosage" not in k for x in s for k in x)  # never a dose


# --- conditional home care ---------------------------------------------------------------------------------------
NO_FLAGS = {k: False for k in checkup.RED_FLAGS}
MILDEST = dict(symptoms=["skin rash"], days=1, severity="mild", age_group="adult", red_flags=NO_FLAGS)


@pytest.mark.parametrize("condition", sorted(checkup.CONDITIONAL_HOME_CARE))
def test_conditional_home_care_mildest_case(condition):
    r = checkup.assess_urgency(**MILDEST, condition=condition)
    assert r["level"] == "home", condition


@pytest.mark.parametrize("condition", sorted(checkup.CONDITIONAL_HOME_CARE))
@pytest.mark.parametrize("change", [
    {"severity": "moderate"}, {"days": 3}, {"age_group": "child"}, {"age_group": "older"},
    {"red_flags": {k: False for k in checkup.RED_FLAGS[:-1]}},  # one warning-sign question not answered
    {"days": None},
])
def test_conditional_home_care_otherwise_doctor(condition, change):
    r = checkup.assess_urgency(**{**MILDEST, **change}, condition=condition)
    assert r["level"] == "doctor" and "condition" in r["reasons"], (condition, change)


def test_conditional_home_care_red_flag_is_emergency():
    r = checkup.assess_urgency(**{**MILDEST, "red_flags": {**NO_FLAGS, "bleeding": True}}, condition="gastroenteritis")
    assert r["level"] == "emergency" and {"108", "112"} <= set(r["call"])


def test_gastroenteritis_home_care_has_ors_advice(client):
    r = client.post("/api/checkup/urgency", json={**MILDEST, "symptoms": ["diarrhoea"], "condition": "gastroenteritis"}).json()
    assert r["level"] == "home" and r["advice"] == "ors_and_warning_signs"
    other = checkup.assess_urgency(**MILDEST, condition="eczema")
    assert other["level"] == "home" and other["advice"] is None


@pytest.mark.parametrize("condition", ["dengue", "typhoid", "uti", "diabetes", "migraine", "psoriasis"])
def test_other_conditions_still_see_a_doctor(condition):
    assert checkup.assess_urgency(**MILDEST, condition=condition)["level"] == "doctor"


# --- specialists ---------------------------------------------------------------------------------------------------
def test_specialists_translated_with_maps_link(client):
    r = client.get("/api/specialists", params={"language": "hi"}).json()["specialists"]
    keys = [s["key"] for s in r]
    assert keys[0] == "General Physician" and "Cardiologist" in keys and len(keys) == len(set(keys))
    assert not any("/" in k for k in keys)  # combined entries are split into single specialists
    cardio = next(s for s in r if s["key"] == "Cardiologist")
    assert re.search(DEVANAGARI, cardio["label"])
    assert cardio["maps_url"].startswith("https://www.google.com/maps/search/") and "cardiologist+near+me" in cardio["maps_url"]


# --- saved records shown again in another language -----------------------------------------------------------------
def _b64(name):
    return base64.b64encode((ROOT / "samples" / name).read_bytes()).decode()


def test_saved_report_rendered_in_another_language(client):
    doc = client.post("/api/health/analyze-document", json={"base64_image": _b64("sample_cbc_report.jpg"), "mime_type": "image/jpeg",
                                                           "language": "en", "mode": "local"}).json()
    data = {"label_en": "Complete Blood Count (CBC) Report", "tests": doc["test_results"]}
    r = client.post("/api/records/render", json={"type": "report", "data": data, "language": "hi"}).json()
    assert re.search(DEVANAGARI, r["document_type_label"]) and re.search(DEVANAGARI, r["overall_summary"]["plainLanguageOverview"])
    hb = next(t for t in r["test_results"] if t["name"] == "Hemoglobin")
    assert re.search(DEVANAGARI, hb["displayName"]) and re.search(DEVANAGARI, hb["explanation"])


def test_saved_prescription_rendered_in_another_language(client):
    doc = client.post("/api/health/analyze-document", json={"base64_image": _b64("sample_prescription.jpg"), "mime_type": "image/jpeg",
                                                           "document_hint": "prescription", "language": "en", "mode": "local"}).json()
    r = client.post("/api/records/render", json={"type": "prescription", "data": {"medicines": doc["medicines"]}, "language": "te"}).json()
    assert len(r["medicines"]) >= 3 and all(re.search(TELUGU, m["commonUse"]) for m in r["medicines"])
    assert all(not re.search(TELUGU, m["genericName"]) for m in r["medicines"])  # names never translated


def test_render_rejects_unknown_type(client):
    assert client.post("/api/records/render", json={"type": "xray", "data": {}, "language": "en"}).status_code == 400


def test_render_report_without_numbers_lists_names(client):
    """Tests saved without a number (e.g. HbA1c, Platelet Count) must not break the summary; names are still translated."""
    tests = [{"name": n, "value": "", "numericValue": None, "unit": "", "referenceRange": "", "status": "NORMAL"}
             for n in ("Hemoglobin", "HbA1c", "Platelet Count")]
    r = client.post("/api/records/render", json={"type": "report", "data": {"tests": tests}, "language": "ur"})
    assert r.status_code == 200
    names = {t["name"]: t["displayName"] for t in r.json()["test_results"]}
    assert set(names) == {"Hemoglobin", "HbA1c", "Platelet Count"}
    assert names["Hemoglobin"] != "Hemoglobin"  # shown in Urdu
