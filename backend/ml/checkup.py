"""
Guided Health check-up: body areas, the symptoms to tick for each area, and the urgency rules.

The urgency level is decided by simple, conservative RULES — never by the ML model:
  emergency   any red-flag answer is "yes", or the safety rules (safety.check_red_flags) find an emergency sign
  doctor      severe, more than 3 days, a child or someone older than 60, or the closest match needs a doctor
  home        otherwise — home care is usually enough; watch for warning signs. Fungal infection, dermatitis, eczema,
              GERD, gastritis and gastroenteritis get home care only when mild, at most 2 days, an adult and every
              warning-sign answer "no" (gastroenteritis adds: drink ORS; see a doctor if there is blood in the stool,
              no urine for 8 hours, or it lasts more than 2 days).
"""
from __future__ import annotations

from functools import lru_cache

from . import i18n
from .knowledge import diseases
from .safety import check_red_flags, emergency_message

AREAS = ("head", "chest", "stomach", "skin", "urine", "joints", "body")

# Ordered keyword rules: the first area whose keyword appears in the symptom phrase wins; "body" catches the rest.
_AREA_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("urine", ("urin",)),
    ("skin", ("skin", "rash", "itch", "pimple", "blackhead", "whitehead", "patch", "blister", "hives", "scal", "nail",
              "hair", "pus ", "scar", "oozing", "eruption", "ulcer", "bumps", "spots", "discoloured", "cosmetic")),
    ("stomach", ("stomach", "abdominal", "vomit", "nausea", "diarrh", "constipat", "acidity", "heartburn", "appetite",
                 "bloat", "belch", "stool", "bowel", "indigestion", "meals", "by eating", "sour taste", "swallow", "hunger",
                 "full quickly", "mud or ice", "regurgitation", "yellow")),
    ("chest", ("chest", "breath", "cough", "wheez", "sputum", "palpitation", "heartbeat", "pounding in neck", "snoring",
               "hoarse", "dust or cold air", "left arm", "lying down")),
    ("head", ("head", "eye", "vision", "dizz", "smell", "taste", "throat", "nose", "nasal", "sneez", "jaw", "mouth",
              "gums", "light", "sound", "balance", "visual")),
    ("joints", ("joint", "muscle", "knee", "back pain", "stiffness", "range of motion", "walking", "elbow", "body ache",
                "physical activity", "tingling", "legs", "feet and ankles")),
]

# Diseases whose closest match does not by itself mean "see a doctor" (everything else does — conservative).
HOME_CARE_CONDITIONS = {"common_cold", "acne"}
# Home care is allowed for these ONLY in the mildest case: severity mild, at most 2 days, an adult (not a child or
# older than 60) and every warning-sign answer explicitly "no". Otherwise: see a doctor.
CONDITIONAL_HOME_CARE = {"fungal_infection", "dermatitis", "eczema", "gerd", "gastritis", "gastroenteritis"}
# Extra advice shown with home care (the frontend shows the translated text for the code).
HOME_CARE_ADVICE = {"gastroenteritis": "ors_and_warning_signs"}  # drink ORS; doctor if blood in stool, no urine 8 h, > 2 days

RED_FLAGS = ("breathing", "chest_pain", "confusion", "bleeding", "baby_fever")
EMERGENCY_NUMBERS = ["108", "112"]


_AREA_OVERRIDES = {"white patch in mouth": "head"}


def area_of(phrase: str) -> str:
    if phrase in _AREA_OVERRIDES:
        return _AREA_OVERRIDES[phrase]
    p = f" {phrase.lower()} "
    for area, keys in _AREA_RULES:
        if any(k in p for k in keys):
            return area
    return "body"


@lru_cache(maxsize=1)
def _catalog_en() -> dict[str, list[str]]:
    """Body area -> symptom phrases from diseases.json (core + extra), most common first."""
    count: dict[str, int] = {}
    for d in diseases().values():
        for p in [*d.get("core", []), *d.get("extra", [])]:
            count[p] = count.get(p, 0) + 1
    out: dict[str, list[str]] = {a: [] for a in AREAS}
    for p in sorted(count, key=lambda x: (-count[x], x)):
        out[area_of(p)].append(p)
    return out


def symptom_catalog(language: str) -> list[dict]:
    """[{area, symptoms: [{key, label}]}] — `key` is the English phrase sent to the models, `label` is translated."""
    lang = i18n.norm(language)
    return [{"area": a, "symptoms": [{"key": p, "label": i18n.symptom(p, lang)} for p in phrases]}
            for a, phrases in _catalog_en().items()]


def assess_urgency(*, symptoms: list[str] | None = None, text: str = "", days: int | None = None,
                   severity: str | None = None, age_group: str | None = None, red_flags: dict | None = None,
                   condition: str | None = None, language: str = "en") -> dict:
    """Urgency level from the check-up answers. `condition` = id of the closest match, only when the model is sure."""
    lang = i18n.norm(language)
    red = {k: bool((red_flags or {}).get(k)) for k in RED_FLAGS}
    reasons: list[str] = [f"red_flag:{k}" for k, v in red.items() if v]
    safety = check_red_flags(" . ".join([*(symptoms or []), text or ""]))
    if safety["is_emergency"]:
        reasons.append("safety_rules")
    if reasons:
        numbers = EMERGENCY_NUMBERS + (["14416"] if safety.get("self_harm") else [])
        return {"level": "emergency", "reasons": reasons, "call": numbers,
                "message": emergency_message(lang, bool(safety.get("self_harm"))), "advice": None}
    if severity == "severe":
        reasons.append("severe")
    if days is not None and days > 3:
        reasons.append("long_duration")
    if age_group == "child":
        reasons.append("child")
    elif age_group == "older":
        reasons.append("older")
    if condition and condition in diseases() and condition not in HOME_CARE_CONDITIONS:
        mildest = (severity == "mild" and days is not None and days <= 2 and age_group == "adult"
                   and all((red_flags or {}).get(k) is False for k in RED_FLAGS))
        if condition not in CONDITIONAL_HOME_CARE or not mildest:
            reasons.append("condition")
    if reasons:
        return {"level": "doctor", "reasons": reasons, "call": [], "message": "", "advice": None}
    return {"level": "home", "reasons": [], "call": [], "message": "", "advice": HOME_CARE_ADVICE.get(condition or "")}
