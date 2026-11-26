"""
Self-hosted medical report analysis (PDF slide 8/9 — "Medical Report Analysis").

  image/PDF -> OCR / text extraction -> remove headers -> extract parameters
  -> normalise values & units -> compare with the PRINTED reference range
     (falls back to a standard adult range, clearly labelled) -> status
  -> pattern notes (non-diagnostic) -> plain-language summary in the user's language (backend/ml/i18n.py)

The analyser never diagnoses. It reports whether a value is inside or outside
the reference range and suggests questions for the doctor.
"""
from __future__ import annotations

import re

from . import anemia, i18n
from .i18n import T
from .ocr_engine import clean_ocr_line, extract_document

# name, aliases, unit, default (low, high), critical (low, high), category, explanation_en, explanation_hi
_T = [
    ("Hemoglobin", ["haemoglobin", "hemoglobin", "hb", "hgb", "hb%"], "g/dL", (12.0, 17.0), (7.0, 20.0), "CBC",
     "Protein in red blood cells that carries oxygen.", "लाल रक्त कोशिकाओं का प्रोटीन जो ऑक्सीजन ले जाता है।"),
    ("RBC Count", ["rbc count", "rbc", "red blood cell count", "total rbc", "erythrocytes"], "million/µL", (4.0, 6.0), (2.5, 8.0), "CBC",
     "Number of red blood cells.", "लाल रक्त कोशिकाओं की संख्या।"),
    ("WBC Count", ["total leucocyte count", "total leukocyte count", "tlc", "wbc count", "wbc", "total wbc", "white blood cell count", "leucocytes"], "/µL", (4000, 11000), (2000, 30000), "CBC",
     "White blood cells that fight infection.", "संक्रमण से लड़ने वाली सफ़ेद रक्त कोशिकाएँ।"),
    ("Platelet Count", ["platelet count", "platelets", "plt", "platelet"], "/µL", (150000, 450000), (50000, 1000000), "CBC",
     "Cells that help blood clot.", "खून का थक्का बनाने में मदद करने वाली कोशिकाएँ।"),
    ("Hematocrit (PCV)", ["packed cell volume", "pcv", "hematocrit", "haematocrit", "hct"], "%", (36.0, 50.0), (20.0, 60.0), "CBC",
     "Percentage of blood made up of red cells.", "खून में लाल कोशिकाओं का प्रतिशत।"),
    ("MCV", ["mean corpuscular volume", "mcv"], "fL", (80.0, 100.0), (None, None), "CBC",
     "Average size of red blood cells.", "लाल रक्त कोशिकाओं का औसत आकार।"),
    ("MCH", ["mean corpuscular hemoglobin", "mch"], "pg", (27.0, 33.0), (None, None), "CBC",
     "Average hemoglobin per red cell.", "प्रति लाल कोशिका औसत हीमोग्लोबिन।"),
    ("MCHC", ["mchc"], "g/dL", (32.0, 36.0), (None, None), "CBC",
     "Hemoglobin concentration in red cells.", "लाल कोशिकाओं में हीमोग्लोबिन की सांद्रता।"),
    ("RDW", ["rdw-cv", "rdw"], "%", (11.5, 14.5), (None, None), "CBC",
     "Variation in red blood cell size.", "लाल कोशिकाओं के आकार में भिन्नता।"),
    ("Neutrophils", ["neutrophils", "neutrophil", "polymorphs"], "%", (40.0, 75.0), (None, None), "CBC",
     "Main infection-fighting white cells.", "संक्रमण से लड़ने वाली मुख्य सफ़ेद कोशिकाएँ।"),
    ("Lymphocytes", ["lymphocytes", "lymphocyte"], "%", (20.0, 45.0), (None, None), "CBC",
     "White cells important for viral immunity.", "वायरस से सुरक्षा में ज़रूरी सफ़ेद कोशिकाएँ।"),
    ("Eosinophils", ["eosinophils", "eosinophil"], "%", (1.0, 6.0), (None, None), "CBC",
     "White cells linked to allergy and parasites.", "एलर्जी और परजीवियों से जुड़ी सफ़ेद कोशिकाएँ।"),
    ("ESR", ["erythrocyte sedimentation rate", "esr"], "mm/hr", (0.0, 20.0), (None, None), "CBC",
     "General marker of inflammation.", "सूजन का सामान्य संकेतक।"),
    ("Fasting Blood Sugar", ["fasting blood sugar", "fasting blood glucose", "fasting plasma glucose", "glucose fasting", "fbs", "fbg", "fpg", "blood sugar fasting", "sugar fasting"], "mg/dL", (70.0, 100.0), (50.0, 300.0), "DIABETES",
     "Blood sugar after 8+ hours without food.", "8+ घंटे बिना खाए ब्लड शुगर।"),
    ("Post-Prandial Blood Sugar", ["post prandial blood sugar", "postprandial", "post prandial", "ppbs", "pp blood sugar", "glucose pp", "blood sugar pp"], "mg/dL", (70.0, 140.0), (50.0, 400.0), "DIABETES",
     "Blood sugar 2 hours after a meal.", "खाने के 2 घंटे बाद ब्लड शुगर।"),
    ("Random Blood Sugar", ["random blood sugar", "random blood glucose", "rbs", "glucose random"], "mg/dL", (70.0, 140.0), (50.0, 400.0), "DIABETES",
     "Blood sugar at any time of day.", "दिन में किसी भी समय ब्लड शुगर।"),
    ("HbA1c", ["glycated hemoglobin", "glycosylated hemoglobin", "hba1c", "hb a1c", "a1c"], "%", (4.0, 5.6), (None, 12.0), "DIABETES",
     "Average blood sugar over the past 2–3 months.", "पिछले 2–3 महीनों की औसत ब्लड शुगर।"),
    ("Total Cholesterol", ["total cholesterol", "cholesterol total", "serum cholesterol", "cholesterol"], "mg/dL", (0.0, 200.0), (None, 400.0), "LIPID",
     "Total fat-like substance in blood.", "खून में कुल कोलेस्ट्रॉल।"),
    ("HDL Cholesterol", ["hdl cholesterol", "hdl-c", "hdl"], "mg/dL", (40.0, 100.0), (None, None), "LIPID",
     "'Good' cholesterol — higher is better.", "'अच्छा' कोलेस्ट्रॉल — ज़्यादा बेहतर।"),
    ("LDL Cholesterol", ["ldl cholesterol", "ldl-c", "ldl"], "mg/dL", (0.0, 100.0), (None, 250.0), "LIPID",
     "'Bad' cholesterol linked to heart disease.", "'खराब' कोलेस्ट्रॉल, हृदय रोग से जुड़ा।"),
    ("VLDL Cholesterol", ["vldl cholesterol", "vldl"], "mg/dL", (5.0, 40.0), (None, None), "LIPID",
     "A carrier of triglycerides.", "ट्राइग्लिसराइड ले जाने वाला कोलेस्ट्रॉल।"),
    ("Triglycerides", ["triglycerides", "triglyceride", "tg"], "mg/dL", (0.0, 150.0), (None, 500.0), "LIPID",
     "Blood fats that rise with sugar, alcohol and excess calories.", "खून की चर्बी जो चीनी, शराब और ज़्यादा कैलोरी से बढ़ती है।"),
    ("SGPT (ALT)", ["sgpt", "alt", "alanine aminotransferase", "alanine transaminase"], "U/L", (0.0, 40.0), (None, 400.0), "LFT",
     "Liver enzyme; rises when liver cells are irritated.", "लिवर एंज़ाइम; लिवर कोशिकाओं में परेशानी पर बढ़ता है।"),
    ("SGOT (AST)", ["sgot", "ast", "aspartate aminotransferase", "aspartate transaminase"], "U/L", (0.0, 40.0), (None, 400.0), "LFT",
     "Enzyme found in liver and muscles.", "लिवर और मांसपेशियों में पाया जाने वाला एंज़ाइम।"),
    ("Total Bilirubin", ["total bilirubin", "bilirubin total", "s. bilirubin", "serum bilirubin", "bilirubin"], "mg/dL", (0.2, 1.2), (None, 10.0), "LFT",
     "Yellow pigment; high levels cause jaundice.", "पीला पिगमेंट; ज़्यादा होने पर पीलिया।"),
    ("Direct Bilirubin", ["direct bilirubin", "bilirubin direct", "conjugated bilirubin"], "mg/dL", (0.0, 0.3), (None, None), "LFT",
     "Processed bilirubin cleared by the liver.", "लिवर द्वारा संसाधित बिलीरुबिन।"),
    ("Alkaline Phosphatase", ["alkaline phosphatase", "alp"], "U/L", (44.0, 147.0), (None, None), "LFT",
     "Enzyme from liver and bones.", "लिवर और हड्डियों का एंज़ाइम।"),
    ("Albumin", ["serum albumin", "albumin"], "g/dL", (3.5, 5.0), (2.0, None), "LFT",
     "Main blood protein made by the liver.", "लिवर द्वारा बना मुख्य रक्त प्रोटीन।"),
    ("Total Protein", ["total protein", "serum protein"], "g/dL", (6.0, 8.3), (None, None), "LFT",
     "Total protein in blood.", "खून में कुल प्रोटीन।"),
    ("Serum Creatinine", ["serum creatinine", "s. creatinine", "creatinine"], "mg/dL", (0.6, 1.3), (None, 5.0), "KFT",
     "Waste product filtered by the kidneys.", "किडनी द्वारा छाना जाने वाला अपशिष्ट।"),
    ("Blood Urea", ["blood urea nitrogen", "bun", "blood urea", "serum urea", "urea"], "mg/dL", (15.0, 45.0), (None, 150.0), "KFT",
     "Waste product of protein breakdown.", "प्रोटीन टूटने से बना अपशिष्ट।"),
    ("Uric Acid", ["serum uric acid", "uric acid"], "mg/dL", (3.5, 7.2), (None, None), "KFT",
     "High levels can cause gout.", "ज़्यादा होने पर गाउट हो सकता है।"),
    ("eGFR", ["egfr", "estimated gfr"], "mL/min/1.73m²", (90.0, 200.0), (15.0, None), "KFT",
     "Estimate of how well the kidneys filter.", "किडनी कितनी अच्छी तरह छानती है उसका अनुमान।"),
    ("Sodium", ["serum sodium", "sodium", "na+"], "mmol/L", (135.0, 145.0), (120.0, 160.0), "ELECTROLYTES",
     "Electrolyte for fluid balance and nerves.", "पानी के संतुलन और नसों के लिए इलेक्ट्रोलाइट।"),
    ("Potassium", ["serum potassium", "potassium", "k+"], "mmol/L", (3.5, 5.1), (2.5, 6.5), "ELECTROLYTES",
     "Electrolyte important for heart rhythm.", "दिल की धड़कन के लिए ज़रूरी इलेक्ट्रोलाइट।"),
    ("Calcium", ["serum calcium", "calcium"], "mg/dL", (8.5, 10.5), (6.5, 13.0), "ELECTROLYTES",
     "Mineral for bones, muscles and nerves.", "हड्डियों, मांसपेशियों और नसों के लिए खनिज।"),
    ("TSH", ["thyroid stimulating hormone", "tsh", "s. tsh"], "µIU/mL", (0.4, 4.5), (0.01, 50.0), "THYROID",
     "Signal from the brain to the thyroid; high often means underactive thyroid.", "दिमाग से थायरॉइड को संकेत; ज़्यादा होने पर अक्सर थायरॉइड कम काम करता है।"),
    ("T3", ["total t3", "triiodothyronine", "t3"], "ng/dL", (80.0, 200.0), (None, None), "THYROID",
     "Thyroid hormone.", "थायरॉइड हार्मोन।"),
    ("T4", ["total t4", "thyroxine", "t4"], "µg/dL", (5.0, 12.0), (None, None), "THYROID",
     "Main thyroid hormone.", "मुख्य थायरॉइड हार्मोन।"),
    ("Free T4", ["free t4", "ft4"], "ng/dL", (0.8, 1.8), (None, None), "THYROID",
     "Active, unbound thyroid hormone.", "सक्रिय थायरॉइड हार्मोन।"),
    ("Vitamin D", ["25-oh vitamin d", "25 oh vitamin d", "25-hydroxy vitamin d", "vitamin d3", "vitamin d", "vit d"], "ng/mL", (30.0, 100.0), (10.0, 150.0), "VITAMIN",
     "Needed for bones and immunity; deficiency is very common in India.", "हड्डियों और इम्यूनिटी के लिए ज़रूरी; भारत में कमी बहुत आम।"),
    ("Vitamin B12", ["vitamin b12", "vit b12", "cyanocobalamin", "b12"], "pg/mL", (200.0, 900.0), (150.0, None), "VITAMIN",
     "Needed for nerves and red blood cells.", "नसों और लाल रक्त कोशिकाओं के लिए ज़रूरी।"),
    ("Serum Iron", ["serum iron", "iron"], "µg/dL", (60.0, 170.0), (None, None), "VITAMIN",
     "Iron circulating in blood.", "खून में आयरन।"),
    ("Ferritin", ["serum ferritin", "ferritin"], "ng/mL", (20.0, 300.0), (None, None), "VITAMIN",
     "Iron stores in the body.", "शरीर में जमा आयरन।"),
    ("CRP", ["c-reactive protein", "c reactive protein", "crp"], "mg/L", (0.0, 6.0), (None, None), "INFLAMMATION",
     "Marker of inflammation or infection.", "सूजन या संक्रमण का संकेतक।"),
]

LAB_TESTS = [dict(name=n, aliases=a, unit=u, default=d, critical=c, category=cat, exp_en=e, exp_hi=h)
             for n, a, u, d, c, cat, e, h in _T]
_ALIAS = sorted(((al, t) for t in LAB_TESTS for al in t["aliases"]), key=lambda x: -len(x[0]))

CATEGORY_DOC = {
    "CBC": ("CBC_REPORT", "Complete Blood Count (CBC) Report"),
    "DIABETES": ("DIABETES_REPORT", "Blood Sugar / Diabetes Report"),
    "LIPID": ("LIPID_PROFILE", "Lipid Profile"),
    "LFT": ("LIVER_FUNCTION_TEST", "Liver Function Test (LFT)"),
    "KFT": ("KIDNEY_FUNCTION_TEST", "Kidney Function Test (KFT)"),
    "THYROID": ("THYROID_REPORT", "Thyroid Profile"),
    "VITAMIN": ("VITAMIN_REPORT", "Vitamin / Iron Profile"),
    "ELECTROLYTES": ("BLOOD_REPORT", "Electrolytes Report"),
    "INFLAMMATION": ("BLOOD_REPORT", "Blood Report"),
}

NUM = r"(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
RANGE_RE = re.compile(NUM + r"\s*(?:-|–|to)\s*" + NUM)
LT_RE = re.compile(r"(?:<|less than|upto|up to|below)\s*" + NUM, re.I)
GT_RE = re.compile(r"(?:>|more than|above|greater than)\s*" + NUM, re.I)


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _scale(test: dict, v: float) -> float:
    """Normalise common Indian lab reporting styles (e.g. 2.5 lakh, 7.8 x10^3)."""
    if test["name"] == "Platelet Count" and v < 2000:
        return v * 100000 if v < 10 else v * 1000          # 2.5 lakh / 250 x10^3
    if test["name"] == "WBC Count" and v < 200:
        return v * 1000                                     # 7.8 x10^3/µL
    return v


# Frequent OCR confusions inside test names (1↔l, 0↔o) mapped back before matching.
_OCR_FIXES = [(r"\bhba[il|]c\b", "hba1c"), (r"\bhb\s?a\s?1\s?c\b", "hba1c"), (r"\bb[il]2\b", "b12"), (r"\bvit(?:amin)?\s?b[il]2\b", "vitamin b12"),
              (r"\bt[il]c\b", "tlc"), (r"\bsgpt\b", "sgpt"), (r"\bhdl[\s-]?c\b", "hdl-c"), (r"\bldl[\s-]?c\b", "ldl-c")]


def _parse_line(line: str):
    for pat, rep in _OCR_FIXES:
        line = re.sub(pat, rep, line, flags=re.I)
    low = line.lower()
    for alias, test in _ALIAS:
        m = re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z])", low)
        if not m:
            continue
        rest = line[m.end():]
        rest = re.sub(r"^[\s:.\-=()a-zA-Z/]*?(?=\d)", "", rest, count=1) if re.search(r"\d", rest) else ""
        vm = re.match(r"\s*" + NUM, rest)
        if not vm:
            return None
        raw_val = vm.group(1)
        after = rest[vm.end():]
        unit_m = re.match(r"\s*([a-zA-Zµμ/%\^\d.]+(?:/[a-zA-Z.\d²]+)?)", after)
        unit = unit_m.group(1) if unit_m and not re.match(r"^\d", unit_m.group(1)) else ""
        printed = None
        rm = RANGE_RE.search(after)
        if rm:
            printed = (_num(rm.group(1)), _num(rm.group(2)), rm.group(0))
        else:
            lm, gm = LT_RE.search(after), GT_RE.search(after)
            if lm:
                printed = (None, _num(lm.group(1)), lm.group(0))
            elif gm:
                printed = (_num(gm.group(1)), None, gm.group(0))
        return test, raw_val, unit, printed
    return None


def _status(test: dict, value: float, low, high) -> str:
    cl, ch = test["critical"]
    if (cl is not None and value < cl) or (ch is not None and value > ch):
        return "CRITICAL"
    if (low is not None and value < low) or (high is not None and value > high):
        return "NEEDS_ATTENTION"
    return "NORMAL"


def extract_tests(lines: list[dict]) -> list[dict]:
    results, seen = [], set()
    for ln in lines:
        text = clean_ocr_line(ln["text"])
        parsed = _parse_line(text)
        if not parsed:
            continue
        test, raw_val, unit, printed = parsed
        if test["name"] in seen:
            continue
        val = _scale(test, _num(raw_val))
        conf = float(ln.get("conf", 0.9))
        dlo, dhi = test["default"]
        suspect = False
        # OCR often drops decimal points ("13.3" -> "133"). Values wildly outside any human range are flagged.
        if (dhi and val > dhi * 6) or (dlo and dlo > 0 and val < dlo / 6):
            suspect, conf = True, conf * 0.5
        if printed:
            lo, hi, txt = printed
            if test["name"] in ("Platelet Count", "WBC Count"):
                lo = _scale(test, lo) if lo is not None else None
                hi = _scale(test, hi) if hi is not None else None
            ref_src, ref_txt = "report", txt.strip()
            implausible = ((lo is not None and dhi and lo > dhi * 3) or (hi is not None and dlo and hi < dlo / 3))
            if implausible:  # printed range mis-read -> use standard range instead
                printed = None
        if not printed:
            lo, hi = test["default"]
            ref_src = "standard"
            ref_txt = f"{lo:g} - {hi:g} {test['unit']}" if lo else f"< {hi:g} {test['unit']}"
        status = _status(test, val, lo, hi)
        seen.add(test["name"])
        results.append({
            "id": f"test-{len(results) + 1}", "name": test["name"], "value": raw_val, "numericValue": val,
            "unit": unit or test["unit"], "referenceRange": ref_txt + ("" if ref_src == "report" else " (standard adult range)"),
            "referenceSource": ref_src, "status": status, "confidence": round(conf, 3), "page": ln.get("page", 1),
            "category": test["category"], "valueSuspect": suspect, "explanation": test["exp_en"], "explanation_hi": test["exp_hi"],
            "direction": ("high" if (hi is not None and val > hi) else "low" if (lo is not None and val < lo) else "in range"),
            "boundingBox": ({"id": f"bb-test-{len(results) + 1}", "page": ln.get("page", 1), **ln["bbox"],
                             "label": test["name"], "confidence": conf, "type": "test"} if ln.get("bbox") else None),
        })
    return results


def pattern_notes(tests: list[dict], lang: str = "en") -> list[dict]:
    """Non-diagnostic observations combining several values (text in `lang`, English if not translated)."""
    by = {t["name"]: t for t in tests}
    notes = []  # (level, string key)
    hb, mcv = by.get("Hemoglobin"), by.get("MCV")
    if hb and hb["direction"] == "low":
        if mcv and mcv["direction"] == "low":
            notes.append(("attention", "note_iron"))
        elif mcv and mcv["direction"] == "high":
            notes.append(("attention", "note_b12"))
    a1c = by.get("HbA1c")
    if a1c:
        v = a1c["numericValue"]
        if v >= 6.5:
            notes.append(("attention", "note_a1c_diabetes"))
        elif v >= 5.7:
            notes.append(("attention", "note_a1c_pre"))
    plt = by.get("Platelet Count")
    if plt and plt["numericValue"] < 100000:
        notes.append(("critical" if plt["numericValue"] < 50000 else "attention", "note_platelets"))
    tsh = by.get("TSH")
    if tsh and tsh["direction"] != "in range":
        notes.append(("attention", "note_tsh_high" if tsh["direction"] == "high" else "note_tsh_low"))
    cr = by.get("Serum Creatinine")
    if cr and cr["direction"] == "high":
        notes.append(("attention", "note_creatinine"))
    ldl = by.get("LDL Cholesterol")
    if ldl and ldl["numericValue"] >= 160:
        notes.append(("attention", "note_ldl"))
    vd = by.get("Vitamin D")
    if vd and vd["numericValue"] < 20:
        notes.append(("attention", "note_vitamin_d"))
    return [{"level": lvl, "text": T(lang, key), "textEn": T("en", key), "regionalText": T(lang, key)} for lvl, key in notes]


def localise_tests(tests: list[dict], lang: str = "en") -> list[dict]:
    """Copies of `tests` with `displayName` and `explanation` in `lang` (English kept in `name` / `explanation_en`).
    `name` stays the English LAB_TESTS name: it is used for matching, bounding-box labels and trends."""
    out = []
    for t in tests:
        en_exp = t.get("explanation_en") or t.get("explanation") or ""
        name, exp = i18n.lab_test(t["name"], en_exp, lang)
        ref = t.get("referenceRange") or ""
        if t.get("referenceSource") == "standard" and ref.endswith(f" ({T('en', 'ref_standard')})"):
            ref = ref[: -len(f" ({T('en', 'ref_standard')})")] + f" ({T(lang, 'ref_standard')})"
        out.append(dict(t, displayName=name, explanation=exp, explanation_en=en_exp, referenceRange=ref,
                        referenceRange_en=t.get("referenceRange") or ""))
    return out


def build_summary(tests: list[dict], lang: str = "en", patient: dict | None = None) -> dict:
    """Plain-language summary in `lang` (English where a translation is missing).
    `patient` (sex / age read from the report) lets the anemia model add its non-diagnostic CBC note — see ml/anemia.py;
    without it, or without every CBC value the model needs, the note is skipped silently."""
    within = [t for t in tests if t["status"] == "NORMAL"]
    attn = [t for t in tests if t["status"] == "NEEDS_ATTENTION"]
    crit = [t for t in tests if t["status"] == "CRITICAL"]

    def nm(t):
        return i18n.lab_test(t["name"], "", lang)[0]

    def item(level, key, t=None, **kw):
        en_kw = dict(kw, name=t["name"]) if t else kw
        loc_kw = dict(kw, name=nm(t)) if t else kw
        d = {"level": level, "text": T(lang, key, **loc_kw), "textEn": T("en", key, **en_kw)}
        d["regionalText"] = d["text"]
        if t:
            d["testName"] = t["name"]
        return d

    stands = []
    for t in crit:
        stands.append(item("critical", "rep_far", t, value=t["value"], unit=t["unit"], range=t["referenceRange"]))
    for t in attn:
        stands.append(item("attention", "rep_high" if t["direction"] == "high" else "rep_low", t,
                           value=t["value"], unit=t["unit"], range=t["referenceRange"]))
    if within:
        key = "rep_within_more" if len(within) > 6 else "rep_within"
        d = {"level": "normal", "text": T(lang, key, names=", ".join(nm(t) for t in within[:6])),
             "textEn": T("en", key, names=", ".join(t["name"] for t in within[:6]))}
        d["regionalText"] = d["text"]
        stands.append(d)
    notes = pattern_notes(tests, lang)
    an = anemia.assess(tests, patient) if patient else None
    if an and T("en", "note_iron") not in {n["textEn"] for n in notes}:  # the rule-based note already says it
        notes.append({"level": "attention", "text": T(lang, an["key"]), "textEn": T("en", an["key"]),
                      "regionalText": T(lang, an["key"]), "source": "anemia_model"})
    counts = dict(n=len(tests), within=len(within), outside=len(attn), far=len(crit))
    overview = T(lang, "rep_overview_far" if crit else "rep_overview", **counts)
    safety = T(lang, "rep_safety") if crit else None
    questions = [T(lang, "rep_q_high" if t["direction"] == "high" else "rep_q_low", name=nm(t)) for t in (crit + attn)[:3]]
    questions += [T(lang, "rep_q_repeat"), T(lang, "rep_q_medicines")]
    return {
        "plainLanguageOverview": overview, "withinRangeCount": len(within), "needsAttentionCount": len(attn),
        "importantCount": len(crit), "whatStandsOut": notes + stands, "safetyAlert": safety, "doctorQuestions": questions,
    }


def document_label(english_label: str, lang: str = "en") -> str:
    """Document type label (as returned by classify_document, e.g. "Thyroid Profile") in `lang`."""
    keys = {T("en", k): k for k in i18n.strings("en") if k.startswith("doc_")}
    key = keys.get(english_label)
    return T(lang, key) if key else english_label


def classify_document(tests: list[dict], text: str) -> tuple[str, str, float]:
    if not tests:
        if re.search(r"\b(x-?ray|radiograph|impression|findings)\b", text, re.I):
            return "X_RAY_REPORT", "X-Ray / Imaging Report", 0.6
        if re.search(r"\burine\b", text, re.I):
            return "URINE_TEST", "Urine Test Report", 0.55
        return "UNKNOWN", "Medical Document", 0.3
    counts: dict[str, int] = {}
    for t in tests:
        counts[t["category"]] = counts.get(t["category"], 0) + 1
    top, n = max(counts.items(), key=lambda kv: kv[1])
    share = n / len(tests)
    if share < 0.6 and len(counts) > 1:
        return "BLOOD_REPORT", "Blood Test Report (multiple panels)", round(0.6 + 0.3 * share, 2)
    dt, label = CATEGORY_DOC[top]
    return dt, label, round(min(0.97, 0.6 + 0.4 * share), 2)


def extract_patient_info(text: str) -> dict:
    info = {}
    m = re.search(r"(?:patient(?:'s)?\s*name|pt\.?\s*name|name)\s*[:\-]\s*([A-Za-z][A-Za-z .]{2,40})", text, re.I)
    if m:
        info["name"] = re.split(r"\s{2,}|\bage\b|\bsex\b|\bgender\b", m.group(1), flags=re.I)[0].strip(" .")
    m = re.search(r"\bage\s*[:/\-]?\s*(\d{1,3})", text, re.I)
    if m:
        info["age"] = m.group(1)
    m = re.search(r"\b(?:sex|gender)\s*[:/\-]?\s*(male|female|m|f)\b", text, re.I)
    if m:
        info["gender"] = {"m": "Male", "f": "Female"}.get(m.group(1).lower(), m.group(1).title())
    m = re.search(r"\b(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})\b", text)
    if m:
        info["date"] = m.group(1)
    return info


def analyze_report(data: bytes, mime_type: str, lang: str = "en") -> dict:
    ocr = extract_document(data, mime_type)
    tests = extract_tests(ocr["lines"])
    dt, label, dconf = classify_document(tests, ocr["text"])
    patient = extract_patient_info(ocr["text"])
    summary = build_summary(tests, lang, patient)
    conf = round(sum(t["confidence"] for t in tests) / len(tests), 3) if tests else round(ocr["mean_confidence"] * 0.5, 3)
    lab_m = re.search(r"([A-Z][A-Za-z&.\s]{3,40}(?:lab|labs|laboratory|diagnostics|pathology|hospital))", ocr["text"], re.I)
    return {
        "ocr": ocr, "tests": tests, "document_type": dt, "document_type_label": label, "document_type_confidence": dconf,
        "summary": summary, "patient_info": patient,
        "lab_name": lab_m.group(1).strip() if lab_m else None,
        "confidence_score": conf, "is_low_confidence": conf < 0.70 or len(tests) == 0,
    }


def analyze_text_values(text: str) -> list[dict]:
    """For chat messages like 'my hemoglobin is 9.5 and tsh 7'."""
    parts = re.split(r"[,;\n]|\band\b|\baur\b", text, flags=re.I)
    return extract_tests([{"text": p, "conf": 1.0} for p in parts if p.strip()])
