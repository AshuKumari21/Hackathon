"""
Anemia pattern from a lab report's complete blood count (CBC) — a NON-DIAGNOSTIC note, never a diagnosis.

The model (training/scripts/train_anemia_model.py, metrics in backend/models/anemia_metrics.json) was trained on the
CBC values of 15,300 adults (Tokat Gaziosmanpaşa University anemia dataset, CC BY 4.0). It uses only values a patient's
report gives us — haemoglobin, RBC, haematocrit, MCV, MCH, MCHC, RDW and the patient's sex — never ferritin, folate or
B12 (those reveal the label).

It runs ONLY when the report has every value it needs (in the units and ranges it was trained on) and the sex is known;
otherwise it is skipped silently. Reports of children are skipped (the dataset had adults only). Of the five classes only
iron-deficiency anemia is separated reliably from CBC values, so that is the only pattern ever mentioned, and only above
the probability chosen during training (precision about 0.88 on held-out reports).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "anemia_model.joblib"
NOTE_KEY = "note_anemia_iron_model"  # i18n string, all 14 languages


@lru_cache(maxsize=1)
def _artifact() -> dict | None:
    try:
        return joblib.load(MODEL_PATH)
    except Exception:  # model file missing / unreadable: the report is analysed without the note
        return None


def available() -> bool:
    return _artifact() is not None


def _sex(patient: dict | None) -> int | None:
    g = str((patient or {}).get("gender") or (patient or {}).get("sex") or "").strip().lower()
    return {"female": 0, "f": 0, "male": 1, "m": 1}.get(g)


def _adult_or_unknown(patient: dict | None) -> bool:
    m = re.search(r"\d{1,3}", str((patient or {}).get("age") or ""))
    return not m or int(m.group()) >= 18


def features(tests: list[dict], patient: dict | None) -> list[float] | None:
    """The model's input in its feature order, or None when anything it needs is missing or out of range."""
    art = _artifact()
    if art is None or not _adult_or_unknown(patient):
        return None
    sex = _sex(patient)
    if sex is None:
        return None
    by = {t.get("name"): t for t in tests}
    row = []
    for f in art["features"]:
        if f == "GENDER":
            row.append(float(sex))
            continue
        t = by.get(art["report_tests"][f])
        v = t.get("numericValue") if t else None
        if not isinstance(v, (int, float)) or isinstance(v, bool) or t.get("valueSuspect"):
            return None
        lo, hi = art["feature_ranges"][f]
        if not lo <= v <= hi:  # outside what the model has seen (e.g. a unit mix-up): do not guess
            return None
        row.append(float(v))
    return row


def assess(tests: list[dict], patient: dict | None) -> dict | None:
    """{'pattern': 'iron_deficiency_anemia', 'probability': p, 'key': NOTE_KEY} when the note should be shown, else None.
    Never raises: any problem means no note."""
    try:
        row = features(tests, patient)
        if row is None:
            return None
        art = _artifact()
        proba = art["model"].predict_proba(np.array([row], dtype=float))[0]
        cls = art["classes"].index(art["note_class"])
        th = art.get("note_threshold")
        if th is None or proba[cls] < th:
            return None
        return {"pattern": art["note_class"], "probability": round(float(proba[cls]), 3), "key": NOTE_KEY}
    except Exception:
        return None
