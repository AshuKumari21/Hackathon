"""
Everyday-care pages: diet guides, specialists (Find a specialist near you), and re-showing saved health records in the
current app language. No sample / fake data: everything comes from the knowledge files or the user's own records.
"""
from __future__ import annotations

from functools import lru_cache
from urllib.parse import quote_plus

from ml import guides, i18n
from ml.i18n import T
from ml.knowledge import diseases
from ml.report_analyzer import build_summary, document_label, localise_tests
from services.router import localise_medicine


# ---------------------------------------------------------------------------
# Diet guides
# ---------------------------------------------------------------------------
def diet_conditions(language: str) -> list[dict]:
    """Conditions that have a diet guide: [{id, name}] (name in `language`)."""
    lang = i18n.norm(language)
    kb = diseases()
    return [{"id": k, "name": i18n.disease(kb[k], "name", lang) if k in kb else k} for k in guides.DIET]


def diet_guide(disease_id: str, language: str) -> dict | None:
    if disease_id not in guides.DIET:
        return None
    lang = i18n.norm(language)
    d = diseases().get(disease_id)
    return {"id": disease_id, "name": i18n.disease(d, "name", lang) if d else disease_id,
            "tips": i18n.diet(disease_id, lang), "language": lang}


# ---------------------------------------------------------------------------
# Specialists
# ---------------------------------------------------------------------------
def _parts(s: str | None) -> list[str]:
    return [p.strip() for p in (s or "").split("/") if p.strip()]


@lru_cache(maxsize=32)
def _specialists(lang: str) -> tuple[tuple[str, str], ...]:
    """(English name, translated name) for every individual specialist in diseases.json."""
    names: dict[str, str] = {}
    kb = list(diseases().values())
    # single-specialist diseases give the cleanest translation; combined ones ("A / B") are split part by part
    for d in sorted(kb, key=lambda d: len(_parts(d["specialist"]))):
        en_parts = _parts(d["specialist"])
        tr_parts = _parts(i18n.disease(d, "specialist", lang))
        for i, en in enumerate(en_parts):
            if en not in names:
                names[en] = tr_parts[i] if len(tr_parts) == len(en_parts) else en
    return tuple(sorted(names.items(), key=lambda kv: (kv[0] != "General Physician", kv[0])))


def maps_url(specialist_en: str) -> str:
    """Google Maps search for the specialist near the user (opened in a new tab; nothing is sent from our server)."""
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(f'{specialist_en.lower()} near me')}"


def specialists(language: str) -> list[dict]:
    lang = i18n.norm(language)
    return [{"key": en, "label": tr, "maps_url": maps_url(en)} for en, tr in _specialists(lang)]


def specialist_for(disease_id: str) -> str | None:
    """The first specialist to see for a condition (English key), e.g. dengue -> 'General Physician'."""
    d = diseases().get(disease_id)
    return _parts(d["specialist"])[0] if d else None


# ---------------------------------------------------------------------------
# Saved records -> shown again in the current language
# ---------------------------------------------------------------------------
def render_record(kind: str, data: dict, language: str) -> dict:
    """Re-build the readable result of a saved prescription / lab report from its stored (language-neutral) data."""
    lang = i18n.norm(language)
    if kind == "report":
        tests = [dict(t, explanation=t.get("explanation_en") or t.get("explanation") or "",
                      referenceRange=t.get("referenceRange_en") or t.get("referenceRange") or "",
                      direction=t.get("direction") or "in range", status=t.get("status") or "NORMAL",
                      value=t.get("value", ""), unit=t.get("unit", ""), numericValue=t.get("numericValue"))
                 for t in data.get("tests", []) if isinstance(t, dict) and t.get("name")]
        # the summary's pattern notes compare numbers, so only tests with a number take part (all are still listed)
        patient = {"gender": data.get("patientSex"), "age": data.get("patientAge")}  # kept with the record (browser only)
        summary = build_summary([t for t in tests if isinstance(t["numericValue"], (int, float))], lang, patient)
        label = document_label(data.get("label_en") or "Blood Report", lang)
        return {"type": "report", "document_type_label": label, "test_results": localise_tests(tests, lang),
                "overall_summary": {k: v for k, v in summary.items() if k != "doctorQuestions"},
                "doctor_questions": summary["doctorQuestions"], "language": lang}
    if kind == "prescription":
        meds = []
        for m in data.get("medicines", []):
            if not isinstance(m, dict):
                continue
            base = dict(m, frequency=m.get("frequency_en") or m.get("frequency") or "",
                        timing=m.get("timing_en") or m.get("timing") or "", duration=m.get("duration_en") or m.get("duration") or "",
                        specialInstructions=m.get("specialInstructions_en") or m.get("specialInstructions") or "",
                        commonUse=m.get("commonUse_en") or m.get("commonUse") or "")
            meds.append(localise_medicine(base, lang))
        return {"type": "prescription", "document_type_label": T(lang, "doc_PRESCRIPTION"), "medicines": meds,
                "overall_summary": {"plainLanguageOverview": T(lang, "rx_overview", n=len(meds)) if meds else T(lang, "rx_none")},
                "doctor_questions": [T(lang, "rx_q1"), T(lang, "rx_q2"), T(lang, "rx_q3")], "language": lang}
    raise ValueError(f"unknown record type {kind!r}")
