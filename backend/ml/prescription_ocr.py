"""
Self-hosted prescription understanding (PDF slide 8 — "Prescription OCR").

  image/PDF -> ocr_engine (preprocess + Tesseract) -> line cleaning
  -> medicine lexicon search (fuzzy, 426 brand + 158 generic names) to correct OCR errors
  -> rule-based parsing of dosage, frequency (OD/BD/TDS/1-0-1 ...), timing (AC/PC), duration
  -> structured JSON with per-medicine confidence

Confidence = 0.5 * OCR confidence of the line + 0.5 * lexicon match score.
Handwritten prescriptions usually score low here, which is exactly what the
hybrid router uses to hand the case to Gemini Vision (fallback).
"""
from __future__ import annotations

import re

from .knowledge import find_medicine
from .ocr_engine import clean_ocr_line, extract_document

FORM_WORDS = r"(?:tab|tabs|tablet|cap|caps|capsule|syp|syrup|susp|inj|injection|oint|ointment|cream|gel|drops?|inh|inhaler|sachet|lotion|t\.|c\.|s\.)"

FREQ_PATTERNS = [
    (r"\b1\s*[-–]\s*1\s*[-–]\s*1\s*[-–]\s*1\b", "Four times daily (1-1-1-1)"),
    (r"\b1\s*[-–]\s*1\s*[-–]\s*1\b", "Three times daily (1-1-1)"),
    (r"\b1\s*[-–]\s*0\s*[-–]\s*1\b", "Twice daily — morning & night (1-0-1)"),
    (r"\b1\s*[-–]\s*1\s*[-–]\s*0\b", "Twice daily — morning & afternoon (1-1-0)"),
    (r"\b0\s*[-–]\s*1\s*[-–]\s*1\b", "Twice daily — afternoon & night (0-1-1)"),
    (r"\b1\s*[-–]\s*0\s*[-–]\s*0\b", "Once daily — morning (1-0-0)"),
    (r"\b0\s*[-–]\s*0\s*[-–]\s*1\b", "Once daily — night (0-0-1)"),
    (r"\b0\s*[-–]\s*1\s*[-–]\s*0\b", "Once daily — afternoon (0-1-0)"),
    (r"\b(qid|q\.i\.d)\b", "Four times daily (QID)"),
    (r"\b(tds|tid|t\.d\.s|t\.i\.d)\b", "Three times daily (TDS)"),
    (r"\b(bd|bid|b\.d|b\.i\.d)\b", "Twice daily (BD)"),
    (r"\b(od|qd|o\.d)\b", "Once daily (OD)"),
    (r"\b(hs|h\.s)\b", "At bedtime (HS)"),
    (r"\b(sos|prn)\b", "Only when needed (SOS)"),
    (r"\bstat\b", "Immediately, once (STAT)"),
    (r"\bonce\s+(a\s+)?week(ly)?\b|\bweekly\b", "Once a week"),
    (r"\bthrice\s+(a\s+)?day|three\s+times", "Three times daily"),
    (r"\btwice\s+(a\s+)?day|two\s+times", "Twice daily"),
    (r"\bonce\s+(a\s+)?day|\bdaily\b", "Once daily"),
]
TIMING_PATTERNS = [
    (r"\b(a\.?c\.?|before\s+(food|meals?|breakfast|lunch|dinner)|khane\s+se\s+pehle)\b", "Before food"),
    (r"\b(p\.?c\.?|after\s+(food|meals?|breakfast|lunch|dinner)|khane\s+ke\s+baad)\b", "After food"),
    (r"\b(empty\s+stomach|khali\s+pet)\b", "Empty stomach"),
    (r"\b(at\s+night|bedtime|night)\b", "At night"),
    (r"\b(with\s+(food|meals?))\b", "With food"),
]
DOSE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|µg|g|gm|ml|iu|%|units?)\b", re.I)
DURATION_RE = re.compile(r"(?:x|for|\*|×)?\s*(\d{1,3})\s*(days?|d\b|weeks?|wks?|w\b|months?|m\b)", re.I)
DATE_RE = re.compile(r"\b(\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})\b")
HEADER_HINTS = re.compile(r"\b(dr\.?|doctor|m\.?b\.?b\.?s|m\.?d\b|clinic|hospital|nursing|reg\.?\s*no|phone|mob|tel|"
                          r"address|timing|name|patient|age|sex|date|weight|bp\b|pulse|diagnosis|c/o|dx)\b", re.I)


def _freq(text: str) -> str:
    low = text.lower()
    for pat, label in FREQ_PATTERNS:
        if re.search(pat, low):
            return label
    return ""


def _timing(text: str) -> str:
    low = text.lower()
    for pat, label in TIMING_PATTERNS:
        if re.search(pat, low):
            return label
    return ""


def _duration(text: str) -> str:
    # avoid reading the strength ("500 mg") as a duration
    t = DOSE_RE.sub(" ", text)
    m = DURATION_RE.search(t)
    if not m:
        return ""
    n, unit = m.group(1), m.group(2).lower()
    unit = "days" if unit.startswith("d") else "weeks" if unit.startswith("w") else "months"
    return f"{n} {unit}"


def _match_line_medicine(line: str):
    """Try 1-3 token windows (after removing form words) against the lexicon."""
    body = re.sub(r"^\s*(\d+[.)]|rx|℞)\s*", "", line, flags=re.I)
    body = re.sub(r"\b" + FORM_WORDS + r"\s*", " ", body, flags=re.I)
    tokens = re.findall(r"[A-Za-z][A-Za-z\-]*", body)
    best = None
    for n in (3, 2, 1):
        for i in range(len(tokens) - n + 1):
            if n == 1 and len(tokens[i]) < 3:
                continue
            cand = " ".join(tokens[i:i + n])
            hit = find_medicine(cand, min_score=82 if n == 1 else 86)
            if hit and (best is None or hit[2] > best[2] or (hit[2] == best[2] and n > best[3])):
                best = (hit[0], hit[1], hit[2], n, cand)
        if best and best[2] >= 0.97:
            break
    return best


def parse_prescription_text(lines: list[dict]) -> dict:
    meds, header, raw_lines = [], {}, []
    conditions = []
    for idx, ln in enumerate(lines):
        text = clean_ocr_line(ln["text"])
        if not text:
            continue
        raw_lines.append(text)
        low = text.lower()
        # ---- header fields ----
        if "patient_name" not in header:
            m = re.search(r"(?:patient(?:'s)?\s*name|pt\.?\s*name|name)\s*[:\-]?\s*([A-Za-z][A-Za-z .]{2,40})", text, re.I)
            if m:
                header["patient_name"] = re.split(r"\s{2,}|\bage\b|\bsex\b|\bdate\b", m.group(1), flags=re.I)[0].strip(" .")
        if "age" not in header:
            m = re.search(r"\bage\s*[:\-]?\s*(\d{1,3})", text, re.I) or re.search(r"\b(\d{1,3})\s*(?:y|yrs|years)\b", text, re.I)
            if m:
                header["age"] = m.group(1)
        if "date" not in header:
            m = DATE_RE.search(text)
            if m:
                header["date"] = m.group(1)
        if "doctor_name" not in header:
            m = re.search(r"\b(dr\.?\s+[A-Za-z][A-Za-z .]{2,40})", text, re.I)
            if m:
                header["doctor_name"] = re.split(r"\s{2,}|,|\(", m.group(1))[0].strip()
        if "clinic_name" not in header and re.search(r"\b(clinic|hospital|nursing home|medical cent(re|er)|healthcare)\b", low):
            header["clinic_name"] = text[:80]
        m = re.search(r"\b(?:diagnosis|dx|c/o|impression)\s*[:\-]\s*(.+)", text, re.I)
        if m:
            conditions.append(m.group(1).strip()[:60])

        # ---- medicine lines ----
        is_header_like = bool(HEADER_HINTS.search(low)) and not re.search(FORM_WORDS, low, re.I)
        hit = _match_line_medicine(text)
        if not hit or is_header_like and hit[2] < 0.95:
            continue
        rec, matched_name, score, _, raw_token = hit
        # Look ahead one line for instructions written below the drug name (common on Rx)
        ctx = text
        if idx + 1 < len(lines):
            nxt = clean_ocr_line(lines[idx + 1]["text"])
            if not _match_line_medicine(nxt):
                ctx = f"{text} {nxt}"
        dose = DOSE_RE.search(ctx)
        brand = next((b for b in rec["brands"] if b.lower() == matched_name.lower()), None)
        conf = round(0.5 * float(ln.get("conf", 0.8)) + 0.5 * score, 3)
        if any(m_["genericName"] == rec["generic"] for m_ in meds):
            continue
        meds.append({
            "id": f"med-{len(meds) + 1}",
            "brandName": brand or rec["generic"],
            "genericName": rec["generic"],
            "dosage": f"{dose.group(1)} {dose.group(2)}" if dose else "",
            "frequency": _freq(ctx),
            "timing": _timing(ctx),
            "duration": _duration(ctx),
            "confidence": conf,
            "specialInstructions": rec["caution_en"],
            "drugClass": rec["drug_class"],
            "commonUse": rec["use_en"],
            "ocrText": text,
            "lexiconScore": round(score, 3),
            "page": ln.get("page", 1),
            "boundingBox": ({"id": f"bb-med-{len(meds) + 1}", "page": ln.get("page", 1), **ln["bbox"],
                             "label": rec["generic"], "confidence": conf, "type": "medicine"} if ln.get("bbox") else None),
        })
    inferred = sorted({m["commonUse"].split(",")[0] for m in meds})
    return {"medicines": meds, "header": header, "stated_conditions": conditions,
            "inferred_uses": inferred, "raw_text": "\n".join(raw_lines)}


def analyze_prescription(data: bytes, mime_type: str) -> dict:
    ocr = extract_document(data, mime_type)
    parsed = parse_prescription_text(ocr["lines"])
    meds = parsed["medicines"]
    overall = round(sum(m["confidence"] for m in meds) / len(meds), 3) if meds else round(ocr["mean_confidence"] * 0.5, 3)
    rx_markers = len(re.findall(r"\b(rx|tab|cap|syp|inj|bd|tds|od|mg)\b", ocr["text"].lower()))
    is_rx = len(meds) > 0 or rx_markers >= 3
    return {
        "ocr": ocr,
        "parsed": parsed,
        "is_prescription": is_rx,
        "confidence_score": overall,
        "is_low_confidence": overall < 0.70 or not meds,
    }
