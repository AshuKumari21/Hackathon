"""Health check-up (body areas, symptom lists, urgency rules) and Medicine search.
Run from the project root:  pytest -q"""
import re

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml import checkup  # backend/ is on sys.path once backend.main is imported

DEVANAGARI = r"[ऀ-ॿ]"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def urgency(c, **answers):
    body = {"language": "en", **answers}
    r = c.post("/api/checkup/urgency", json=body)
    assert r.status_code == 200
    return r.json()


# --- urgency rules -----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("flag", checkup.RED_FLAGS)
def test_any_red_flag_is_an_emergency_with_108_and_112(client, flag):
    r = urgency(client, symptoms=["runny nose"], days=1, severity="mild", age_group="adult", red_flags={flag: True})
    assert r["level"] == "emergency" and f"red_flag:{flag}" in r["reasons"]
    assert {"108", "112"} <= set(r["call"]) and "108" in r["message"] and "112" in r["message"]


def test_safety_rules_alone_make_it_an_emergency(client):
    r = urgency(client, text="seene me tez dard aur pasina", days=1, severity="mild", age_group="adult", language="hi")
    assert r["level"] == "emergency" and "safety_rules" in r["reasons"]
    assert "108" in r["message"] and "112" in r["message"] and re.search(DEVANAGARI, r["message"])


def test_child_with_fever_for_3_days_sees_a_doctor(client):
    r = urgency(client, symptoms=["fever"], days=3, severity="moderate", age_group="child")
    assert r["level"] == "doctor" and "child" in r["reasons"]


def test_mild_one_day_adult_is_home_care(client):
    r = urgency(client, symptoms=["runny nose", "sneezing"], days=1, severity="mild", age_group="adult")
    assert r["level"] == "home" and r["reasons"] == [] and r["call"] == []


def test_severe_sees_a_doctor(client):
    r = urgency(client, symptoms=["headache"], days=1, severity="severe", age_group="adult")
    assert r["level"] == "doctor" and r["reasons"] == ["severe"]


@pytest.mark.parametrize("answers,reason", [
    ({"days": 5}, "long_duration"), ({"age_group": "older"}, "older"), ({"condition": "dengue"}, "condition"),
])
def test_other_doctor_reasons(client, answers, reason):
    base = {"symptoms": ["fever"], "days": 1, "severity": "mild", "age_group": "adult"}
    r = urgency(client, **{**base, **answers})
    assert r["level"] == "doctor" and reason in r["reasons"]


def test_home_care_conditions_do_not_force_a_doctor(client):
    r = urgency(client, symptoms=["runny nose"], days=2, severity="mild", age_group="adult", condition="common_cold")
    assert r["level"] == "home"


# --- symptom lists for the check-up --------------------------------------------------------------------------------
def test_catalog_has_all_areas_and_translated_labels(client):
    r = client.get("/api/checkup/symptoms", params={"language": "hi"}).json()
    areas = {a["area"]: a["symptoms"] for a in r["areas"]}
    assert list(areas) == list(checkup.AREAS) and all(areas.values())
    fever = next(s for s in areas["body"] if s["key"] == "fever")
    assert re.search(DEVANAGARI, fever["label"])
    assert any(s["key"] == "burning urination" for s in areas["urine"])
    assert any(s["key"] == "chest pain" for s in areas["chest"])
    keys = [s["key"] for syms in areas.values() for s in syms]
    assert len(keys) == len(set(keys))  # every symptom appears in exactly one area


@pytest.mark.parametrize("phrase,area", [("sweating", "body"), ("headache", "head"), ("skin rash", "skin"),
                                         ("joint pain", "joints"), ("vomiting", "stomach"), ("cough", "chest")])
def test_area_of(phrase, area):
    assert checkup.area_of(phrase) == area


# --- medicine search -----------------------------------------------------------------------------------------------
def search(c, q, language="en"):
    r = c.get("/api/medicines/search", params={"q": q, "language": language})
    assert r.status_code == 200
    return r.json()["results"]


def test_exact_brand(client):
    r = search(client, "Dolo")
    assert r[0]["generic"] == "Paracetamol" and "Dolo" in " ".join(r[0]["brands"]) and r[0]["score"] == 100


@pytest.mark.parametrize("q,generic", [("glycomit", "Metformin"), ("paracetamal", "Paracetamol"), ("pantop", "Pantoprazole"),
                                       ("amoxicilin", "Amoxicillin")])
def test_misspelled_or_partial_names(client, q, generic):
    assert search(client, q)[0]["generic"] == generic


def test_generic_name(client):
    r = search(client, "metformin")
    assert r[0]["generic"] == "Metformin" and r[0]["use"] and r[0]["caution"]


def test_hindi_output(client):
    r = search(client, "dolo", language="hi")[0]
    assert r["generic"] == "Paracetamol"  # names are never translated
    assert re.search(DEVANAGARI, r["use"]) and re.search(DEVANAGARI, r["caution"])


@pytest.mark.parametrize("q", ["xyzabc", "asdfgh", "", "a"])
def test_no_match(client, q):
    assert search(client, q) == []


def test_at_most_10_results_and_never_a_dose(client):
    r = search(client, "an")
    assert len(r) <= 10
    for x in search(client, "met"):
        assert set(x) == {"generic", "brands", "matched", "score", "use", "caution"}
