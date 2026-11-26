"""
Export the English source text that translators work from, for server-generated content.

Writes (never overwrites an existing translation; English is always refreshed):
  backend/knowledge/i18n/content/en.json   symptom care, first aid, diet, wellbeing topics, lab tests, prescription phrases
  backend/knowledge/i18n/content/hi.json   same, pre-filled with the Hindi already in the code ("" = still to translate)
  training/data/i18n/diseases/en.json      30 diseases: name, description, care, urgent signs, specialist
  training/data/i18n/diseases/hi.json      pre-filled from the existing Hindi fields
  training/data/i18n/medicines/en.json     medicine "use" and "caution" text
  training/data/i18n/medicines/hi.json     pre-filled with the existing Hindi "use" text
  backend/knowledge/i18n/symptoms/en.json  the symptom phrases the recogniser can report ("pain behind the eyes")

Other languages: translate the en.json files into <lang>.json with exactly the same structure, then run
  python training/scripts/disease_knowledge.py     (merges diseases/<lang>.json into backend/knowledge/diseases.json)
  python training/scripts/medicine_knowledge.py    (merges medicines/<lang>.json into backend/knowledge/medicines.json)
Content files are read by the backend directly (backend/ml/i18n.py).

Run: python training/scripts/export_i18n_sources.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from ml import guides  # noqa: E402
from ml.prescription_ocr import FREQ_PATTERNS, TIMING_PATTERNS  # noqa: E402
from ml.models import _symptom_patterns  # noqa: E402
from ml.report_analyzer import LAB_TESTS  # noqa: E402

CONTENT = ROOT / "backend/knowledge/i18n/content"
SYMPTOMS = ROOT / "backend/knowledge/i18n/symptoms"
DIS = ROOT / "training/data/i18n/diseases"
MED = ROOT / "training/data/i18n/medicines"
DIET_ALIASES = {"peptic_ulcer", "gastritis"}  # share the GERD guide


def content(lang: str) -> dict:
    def pick(d: dict, key: str):
        return d.get(key) if lang == "en" else d.get(lang, None)

    sc = {}
    for key, c in guides.SYMPTOM_CARE.items():
        src = c.get(lang) or {}
        sc[key] = {"name": c["name"].get(lang, "") if lang != "en" else c["name"]["en"],
                   "care": src.get("care", [""] * len(c["en"]["care"])), "otc": src.get("otc", ""),
                   "caution": src.get("caution", [""] * len(c["en"]["caution"])), "doctor": src.get("doctor", ""),
                   "ask": src.get("ask", [""] * len(c["en"]["ask"])), "food": src.get("food", [""] * len(c["en"]["food"]))}
    fa = {k: (g.get(lang) or [""] * len(g["en"])) for k, g in guides.FIRST_AID.items()}
    diet = {k: (g.get(lang) or [""] * len(g["en"])) for k, g in guides.DIET.items() if k not in DIET_ALIASES}
    topics = {k: {"name": t["name"].get(lang, "") if lang != "en" else t["name"]["en"], "lines": t.get(lang) or [""] * len(t["en"])}
              for k, t in guides.HEALTH_TOPICS.items()}
    tests = {t["name"]: {"name": t["name"] if lang == "en" else "", "explanation": t["exp_en"] if lang == "en" else (t["exp_hi"] if lang == "hi" else "")}
             for t in LAB_TESTS}
    freq = {label: (label if lang == "en" else "") for _, label in FREQ_PATTERNS}
    timing = {label: (label if lang == "en" else "") for _, label in TIMING_PATTERNS}
    del pick
    return {"symptom_care": sc, "first_aid": fa, "diet": diet, "topics": topics, "lab_tests": tests,
            "rx_frequency": freq, "rx_timing": timing}


def diseases(lang: str) -> dict:
    kb = json.loads((ROOT / "backend/knowledge/diseases.json").read_text(encoding="utf-8"))
    out = {}
    for d in kb:
        if lang == "en":
            out[d["id"]] = {"name": d["name_en"], "description": d["desc_en"], "care": d["care_en"], "urgent": d["urgent_en"],
                            "specialist": d["specialist"]}
        else:  # Hindi pre-fill
            out[d["id"]] = {"name": d.get("name_hi", ""), "description": d.get("desc_hi", ""), "care": d.get("care_hi", []),
                            "urgent": d.get("urgent_hi", []), "specialist": d.get("specialist_hi", "")}
    return out


def medicines(lang: str) -> dict:
    meds = json.loads((ROOT / "backend/knowledge/medicines.json").read_text(encoding="utf-8"))
    if lang == "en":
        return {m["generic"]: {"use": m["use_en"], "caution": m["caution_en"]} for m in meds}
    return {m["generic"]: {"use": m.get("use_hi", ""), "caution": m.get("caution_hi", "")} for m in meds}


def write(path: Path, data: dict, overwrite: bool):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        print("kept existing", path.relative_to(ROOT))
        return
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", path.relative_to(ROOT))


if __name__ == "__main__":
    write(CONTENT / "en.json", content("en"), overwrite=True)
    write(CONTENT / "hi.json", content("hi"), overwrite=False)
    write(DIS / "en.json", diseases("en"), overwrite=True)
    write(DIS / "hi.json", diseases("hi"), overwrite=False)
    write(MED / "en.json", medicines("en"), overwrite=True)
    write(MED / "hi.json", medicines("hi"), overwrite=False)
    write(SYMPTOMS / "en.json", {p: p for p in sorted(p for p, _ in _symptom_patterns())}, overwrite=True)
