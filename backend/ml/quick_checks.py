"""Quick checks on the Home page — blood pressure, blood sugar and BMI categories.

Educational only (never a diagnosis). Cut-offs:
  * Blood pressure (mmHg), ACC/AHA categories: normal <120 and <80 · elevated 120-129 and <80 ·
    high stage 1 130-139 or 80-89 · high stage 2 >=140 or >=90 · urgent >180 or >120.
  * Blood sugar (mg/dL): below 70 low (any time) · fasting <100 normal, 100-125 above normal, >=126 high ·
    2 hours after a meal <140 normal, 140-199 above normal, >=200 high.
  * BMI with the Asian / Indian cut-offs: <18.5 underweight · 18.5-22.9 normal · 23-24.9 overweight · >=25 obese.

Impossible values are rejected with the allowed range, so the page can tell the user what to fix.
The frontend only shows the category key; the words come from the locale files.
"""
from __future__ import annotations

# allowed ranges (inclusive) — wide enough for real readings, narrow enough to catch typos
LIMITS = {
    "systolic": (50, 300), "diastolic": (30, 200),
    "sugar": (10, 1000),
    "height_cm": (50, 250), "weight_kg": (2, 350),
}
SUGAR_TIMINGS = ("fasting", "after_meal")


class InvalidInput(ValueError):
    """Raised with {field: [min, max]} for values outside the possible range; 'order' = the top BP number is not
    the larger one; 'together' = height and weight are each possible but not together."""

    def __init__(self, fields: dict):
        super().__init__(f"invalid: {sorted(fields)}")
        self.fields = fields


def _check(values: dict) -> None:
    bad = {}
    for name, v in values.items():
        lo, hi = LIMITS[name]
        if v is None or not isinstance(v, (int, float)) or v != v or not lo <= v <= hi:  # v != v catches NaN
            bad[name] = [lo, hi]
    if bad:
        raise InvalidInput(bad)


def blood_pressure(systolic: float, diastolic: float) -> dict:
    _check({"systolic": systolic, "diastolic": diastolic})
    if systolic <= diastolic:
        raise InvalidInput({"order": ["systolic", "diastolic"]})  # the top number is always the larger one
    if systolic > 180 or diastolic > 120:
        category = "urgent"
    elif systolic >= 140 or diastolic >= 90:
        category = "high_stage_2"
    elif systolic >= 130 or diastolic >= 80:
        category = "high_stage_1"
    elif systolic >= 120:
        category = "elevated"
    else:
        category = "normal"
    return {"check": "bp", "category": category, "urgent": category == "urgent",
            "systolic": systolic, "diastolic": diastolic}


def blood_sugar(value: float, timing: str) -> dict:
    if timing not in SUGAR_TIMINGS:
        raise InvalidInput({"timing": list(SUGAR_TIMINGS)})
    _check({"sugar": value})
    if value < 70:
        category = "low"
    elif timing == "fasting":
        category = "normal" if value < 100 else "above_normal" if value < 126 else "high"
    else:
        category = "normal" if value < 140 else "above_normal" if value < 200 else "high"
    return {"check": "sugar", "category": category, "value": value, "timing": timing}


def bmi(height_cm: float, weight_kg: float) -> dict:
    _check({"height_cm": height_cm, "weight_kg": weight_kg})
    value = round(weight_kg / (height_cm / 100) ** 2, 1)  # the category follows the number the user sees
    if not 8 <= value <= 90:  # e.g. 250 cm and 2 kg: each number is possible, together they are not
        raise InvalidInput({"together": ["height_cm", "weight_kg"]})
    if value < 18.5:
        category = "underweight"
    elif value < 23:
        category = "normal"
    elif value < 25:
        category = "overweight"
    else:
        category = "obese"
    return {"check": "bmi", "category": category, "bmi": value}
