"""Home page quick checks: blood pressure, blood sugar and BMI categories — every boundary on both sides."""
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml import quick_checks as qc


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# --- blood pressure ----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("sys_, dia, expected", [
    (119, 79, "normal"),
    (90, 60, "normal"),
    (120, 79, "elevated"),        # systolic 120 leaves normal
    (129, 79, "elevated"),
    (130, 79, "high_stage_1"),    # systolic 130 leaves elevated
    (119, 80, "high_stage_1"),    # diastolic 80 leaves normal / elevated
    (129, 80, "high_stage_1"),
    (139, 89, "high_stage_1"),
    (140, 70, "high_stage_2"),    # systolic 140
    (125, 90, "high_stage_2"),    # diastolic 90
    (180, 120, "high_stage_2"),   # 180 / 120 are still stage 2 ...
    (181, 100, "urgent"),         # ... above 180 systolic is urgent
    (170, 121, "urgent"),         # ... above 120 diastolic is urgent
    (220, 130, "urgent"),
])
def test_blood_pressure_categories(sys_, dia, expected):
    r = qc.blood_pressure(sys_, dia)
    assert r["category"] == expected
    assert r["urgent"] is (expected == "urgent")


@pytest.mark.parametrize("sys_, dia, bad", [
    (49, 40, "systolic"), (301, 90, "systolic"), (120, 29, "diastolic"), (250, 201, "diastolic"),
    (None, 80, "systolic"), (120, None, "diastolic"), (float("nan"), 80, "systolic"),
    (80, 90, "order"), (100, 100, "order"),   # the top number must be larger than the bottom one
])
def test_blood_pressure_rejects_impossible_values(sys_, dia, bad):
    with pytest.raises(qc.InvalidInput) as e:
        qc.blood_pressure(sys_, dia)
    assert bad in e.value.fields


# --- blood sugar -------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("value, timing, expected", [
    (69, "fasting", "low"), (70, "fasting", "normal"), (99, "fasting", "normal"),
    (100, "fasting", "above_normal"), (125, "fasting", "above_normal"), (125.9, "fasting", "above_normal"),
    (126, "fasting", "high"), (300, "fasting", "high"),
    (69, "after_meal", "low"), (70, "after_meal", "normal"), (139, "after_meal", "normal"),
    (140, "after_meal", "above_normal"), (199, "after_meal", "above_normal"),
    (200, "after_meal", "high"), (450, "after_meal", "high"),
    (40, "after_meal", "low"),
])
def test_blood_sugar_categories(value, timing, expected):
    assert qc.blood_sugar(value, timing)["category"] == expected


@pytest.mark.parametrize("value, timing, bad", [
    (9, "fasting", "sugar"), (1001, "after_meal", "sugar"), (None, "fasting", "sugar"), (110, "random", "timing"),
    (110, "", "timing"),
])
def test_blood_sugar_rejects_impossible_values(value, timing, bad):
    with pytest.raises(qc.InvalidInput) as e:
        qc.blood_sugar(value, timing)
    assert bad in e.value.fields


# --- BMI (Asian / Indian cut-offs) ---------------------------------------------------------------------------------
@pytest.mark.parametrize("weight, expected", [  # height 100 cm -> BMI equals the weight
    (18.4, "underweight"), (18.5, "normal"), (22.9, "normal"), (23, "overweight"), (24.9, "overweight"),
    (25, "obese"), (40, "obese"), (12, "underweight"),
])
def test_bmi_categories(weight, expected):
    r = qc.bmi(100, weight)
    assert r["bmi"] == weight
    assert r["category"] == expected


def test_bmi_category_follows_the_shown_number():
    r = qc.bmi(170, 66.4)          # 22.98 -> shown as 23.0 -> overweight, not normal
    assert r["bmi"] == 23.0 and r["category"] == "overweight"
    assert qc.bmi(165, 60)["category"] == "normal"         # 22.0
    assert qc.bmi(160, 64)["category"] == "obese"          # 25.0


@pytest.mark.parametrize("h, w, bad", [
    (49, 60, "height_cm"), (251, 60, "height_cm"), (170, 1, "weight_kg"), (170, 351, "weight_kg"),
    (None, 60, "height_cm"), (170, None, "weight_kg"),
    (250, 3, "together"),       # each number possible, together impossible (BMI below 8)
    (60, 340, "together"),      # BMI far above 90
])
def test_bmi_rejects_impossible_values(h, w, bad):
    with pytest.raises(qc.InvalidInput) as e:
        qc.bmi(h, w)
    assert bad in e.value.fields


# --- endpoint ----------------------------------------------------------------------------------------------------
def test_endpoint_categories(client):
    assert client.post("/api/quick-checks/bp", json={"systolic": 185, "diastolic": 95}).json()["category"] == "urgent"
    assert client.post("/api/quick-checks/sugar", json={"value": 126, "timing": "fasting"}).json()["category"] == "high"
    r = client.post("/api/quick-checks/bmi", json={"height_cm": 170, "weight_kg": 70}).json()
    assert r == {"check": "bmi", "category": "overweight", "bmi": 24.2}


def test_endpoint_rejects_impossible_values_with_ranges(client):
    r = client.post("/api/quick-checks/bp", json={"systolic": 400, "diastolic": 80})
    assert r.status_code == 422
    assert r.json()["detail"] == {"error": "invalid", "fields": {"systolic": [50, 300]}}
    r = client.post("/api/quick-checks/bmi", json={"height_cm": 170})
    assert r.status_code == 422 and "weight_kg" in r.json()["detail"]["fields"]
    assert client.post("/api/quick-checks/sugar", json={"value": "abc", "timing": "fasting"}).status_code == 422


def test_endpoint_unknown_check(client):
    assert client.post("/api/quick-checks/cholesterol", json={}).status_code == 404
