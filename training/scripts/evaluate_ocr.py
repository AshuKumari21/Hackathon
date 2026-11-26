"""
Generate synthetic printed prescriptions / lab reports (with ground truth) and
evaluate the local OCR pipelines on them.

  python training/scripts/evaluate_ocr.py            # 40 prescriptions + 30 reports
  python training/scripts/evaluate_ocr.py --samples  # also writes demo files to samples/

Noise is added (rotation, blur, JPEG artefacts, uneven lighting) to mimic phone photos.
Metrics written to backend/models/ocr_metrics.json:
  * prescription: medicine-name recall / precision, dosage & frequency accuracy
  * report: test detection recall, value accuracy, status accuracy

NOTE: printed-text evaluation only. For handwritten prescriptions use a real
labelled dataset (e.g. "Prescription BD" from PDF slide 6); the router sends
low-confidence handwriting to the Gemini fallback.
"""
from __future__ import annotations

import io
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from ml.ocr_engine import ocr_image_bytes  # noqa: E402
from ml.prescription_ocr import parse_prescription_text  # noqa: E402
from ml.report_analyzer import extract_tests  # noqa: E402
import re  # noqa: E402

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONTS = [p for p in [FONT_DIR / "DejaVuSans.ttf", FONT_DIR / "DejaVuSerif.ttf", FONT_DIR / "DejaVuSansMono.ttf"] if p.exists()]
rng = random.Random(3)

RX_POOL = [("Glycomet", "Metformin", "500 mg", "1-0-1", "Twice daily", "After food", "30 days"),
           ("Dolo 650", "Paracetamol", "650 mg", "TDS", "Three times daily", "After food", "5 days"),
           ("Pan 40", "Pantoprazole", "40 mg", "OD", "Once daily", "Before food", "14 days"),
           ("Azithral", "Azithromycin", "500 mg", "OD", "Once daily", "", "3 days"),
           ("Telma", "Telmisartan", "40 mg", "1-0-0", "Once daily", "", "30 days"),
           ("Atorva", "Atorvastatin", "10 mg", "0-0-1", "Once daily", "", "30 days"),
           ("Cetzine", "Cetirizine", "10 mg", "HS", "At bedtime", "", "5 days"),
           ("Augmentin", "Amoxicillin + Clavulanic acid", "625 mg", "BD", "Twice daily", "After food", "5 days"),
           ("Thyronorm", "Levothyroxine", "50 mcg", "OD", "Once daily", "Empty stomach", "90 days"),
           ("Amlong", "Amlodipine", "5 mg", "OD", "Once daily", "", "30 days"),
           ("Montair LC", "Montelukast + Levocetirizine", "10 mg", "HS", "At bedtime", "", "10 days"),
           ("Shelcal", "Calcium + Vitamin D3", "500 mg", "OD", "Once daily", "After food", "60 days"),
           ("Ecosprin", "Aspirin", "75 mg", "OD", "Once daily", "After food", "30 days"),
           ("Emeset", "Ondansetron", "4 mg", "SOS", "Only when needed", "", "3 days"),
           ("Zerodol", "Aceclofenac", "100 mg", "BD", "Twice daily", "After food", "5 days")]
NAMES = ["Ramesh Kumar", "Sunita Devi", "Anil Sharma", "Priya Singh", "Mohammed Arif", "Lakshmi Iyer"]
TIMING_TXT = {"After food": "after food", "Before food": "before food", "Empty stomach": "empty stomach", "": ""}


def _font(size):
    return ImageFont.truetype(str(rng.choice(FONTS)), size) if FONTS else ImageFont.load_default()


def _photo_noise(img: Image.Image, strength: float) -> bytes:
    if strength > 0:
        img = img.rotate(rng.uniform(-3, 3) * strength, expand=True, fillcolor="white")
        arr = np.asarray(img).astype(np.float32)
        h, w = arr.shape[:2]
        grad = np.linspace(1.0, 1 - 0.25 * strength, w)[None, :, None]
        arr = np.clip(arr * grad + np.random.normal(0, 6 * strength, arr.shape), 0, 255).astype(np.uint8)
        img = Image.fromarray(arr).filter(ImageFilter.GaussianBlur(0.6 * strength))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=int(85 - 25 * strength))
    return buf.getvalue()


def make_prescription(strength=0.6):
    W, H = 1240, 1600
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f_big, f, f_s = _font(44), _font(32), _font(26)
    d.text((80, 60), "Dr. A. K. Verma, MBBS, MD", font=f_big, fill="black")
    d.text((80, 120), "Shanti Clinic, Patna   Reg No. 45821", font=f_s, fill="black")
    d.line((80, 170, W - 80, 170), fill="black", width=3)
    name = rng.choice(NAMES)
    d.text((80, 200), f"Name: {name}    Age: {rng.randint(20, 75)}    Date: {rng.randint(1, 28):02d}/0{rng.randint(1, 9)}/2026", font=f_s, fill="black")
    d.text((80, 260), "Diagnosis: " + rng.choice(["Type 2 Diabetes", "Hypertension", "Acute fever", "GERD", "URTI"]), font=f_s, fill="black")
    d.text((80, 330), "Rx", font=f_big, fill="black")
    meds = rng.sample(RX_POOL, rng.randint(2, 4))
    y = 410
    for i, (brand, generic, dose, code, freq, timing, dur) in enumerate(meds, 1):
        form = "Cap" if brand in ("Montair LC",) else "Tab"
        line = f"{i}. {form} {brand} {dose}   {code}   {TIMING_TXT[timing]}   x {dur}"
        d.text((110, y), line, font=f, fill="black")
        y += 90
    d.text((80, H - 160), "Follow up after 2 weeks", font=f_s, fill="black")
    return _photo_noise(img, strength), {"patient": name, "medicines": meds}


REPORT_SET = {
    "CBC": [("Hemoglobin", "g/dL", (13.0, 17.0), (8.5, 16.5)), ("RBC Count", "million/uL", (4.5, 5.5), (3.6, 5.9)),
            ("Total Leucocyte Count", "/cumm", (4000, 11000), (3500, 14000)), ("Platelet Count", "/cumm", (150000, 450000), (90000, 420000)),
            ("PCV", "%", (40, 50), (30, 49)), ("MCV", "fL", (83, 101), (70, 99)), ("MCH", "pg", (27, 32), (22, 32))],
    "LIPID": [("Total Cholesterol", "mg/dL", (None, 200), (150, 280)), ("Triglycerides", "mg/dL", (None, 150), (90, 320)),
              ("HDL Cholesterol", "mg/dL", (40, 60), (30, 62)), ("LDL Cholesterol", "mg/dL", (None, 100), (70, 190))],
    "DIABETES": [("Fasting Blood Sugar", "mg/dL", (70, 100), (80, 190)), ("Post Prandial Blood Sugar", "mg/dL", (70, 140), (100, 280)),
                 ("HbA1c", "%", (4.0, 5.6), (4.8, 9.5))],
    "THYROID": [("T3", "ng/dL", (80, 200), (70, 210)), ("T4", "ug/dL", (5.0, 12.0), (4.0, 13.0)), ("TSH", "uIU/mL", (0.4, 4.5), (0.3, 11.0))],
}
NAME_TO_TEST = {"Total Leucocyte Count": "WBC Count", "PCV": "Hematocrit (PCV)", "Post Prandial Blood Sugar": "Post-Prandial Blood Sugar"}


def _fmt(v):
    return f"{v:.1f}" if v < 100 else f"{int(round(v))}"


def make_report(strength=0.5, panels=None):
    W, H = 1240, 1600
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f_big, f, f_s = _font(42), _font(30), _font(24)
    panels = panels or rng.sample(list(REPORT_SET), rng.randint(1, 2))
    d.text((80, 60), "City Care Diagnostics Laboratory", font=f_big, fill="black")
    d.text((80, 130), f"Patient Name: {rng.choice(NAMES)}   Age: {rng.randint(18, 80)}   Sex: {rng.choice(['Male', 'Female'])}", font=f_s, fill="black")
    d.line((80, 180, W - 80, 180), fill="black", width=2)
    d.text((80, 200), "Test                       Result      Unit          Reference Range", font=f_s, fill="black")
    y, truth = 260, []
    for p in panels:
        d.text((80, y), p + " PROFILE", font=f, fill="black"); y += 60
        for name, unit, (lo, hi), (vlo, vhi) in REPORT_SET[p]:
            v = rng.uniform(vlo, vhi)
            vs = _fmt(v)
            ref = f"{_fmt(lo)} - {_fmt(hi)}" if lo is not None else f"< {_fmt(hi)}"
            d.text((80, y), name, font=f, fill="black")
            d.text((560, y), vs, font=f, fill="black")
            d.text((740, y), unit, font=f, fill="black")
            d.text((960, y), ref, font=f, fill="black")
            fv = float(vs)
            status = "NORMAL" if ((lo is None or fv >= lo) and fv <= hi) else "OUT"
            truth.append({"name": NAME_TO_TEST.get(name, name), "value": fv, "status": status})
            y += 56
        y += 30
    return _photo_noise(img, strength), {"tests": truth}


def evaluate(n_rx=40, n_rep=30):
    tp = fp = fn = 0; dose_ok = freq_ok = dose_n = 0
    for _ in range(n_rx):
        img, gt = make_prescription(rng.uniform(0.2, 1.0))
        res = parse_prescription_text(ocr_image_bytes(img)["lines"])
        pred = {m["genericName"]: m for m in res["medicines"]}
        gtg = {g[1]: g for g in gt["medicines"]}
        for g, row in gtg.items():
            if g in pred:
                tp += 1; dose_n += 1
                dose_ok += pred[g]["dosage"].replace(" ", "").lower() == row[2].replace(" ", "").lower()
                freq_ok += row[4].lower() in pred[g]["frequency"].lower()
            else:
                fn += 1
        fp += len([p for p in pred if p not in gtg])
    rx = {"samples": n_rx, "medicine_recall": tp / (tp + fn), "medicine_precision": tp / max(1, tp + fp),
          "dosage_accuracy": dose_ok / max(1, dose_n), "frequency_accuracy": freq_ok / max(1, dose_n)}

    found = total = val_ok = st_ok = 0
    for _ in range(n_rep):
        img, gt = make_report(rng.uniform(0.2, 1.0))
        tests = {t["name"]: t for t in extract_tests(ocr_image_bytes(img)["lines"])}
        for g in gt["tests"]:
            total += 1
            t = tests.get(g["name"])
            if not t:
                continue
            found += 1
            raw = float(str(t["value"]).replace(",", ""))
            val_ok += abs(raw - g["value"]) < 1e-6
            st_ok += (t["status"] == "NORMAL") == (g["status"] == "NORMAL")
    rep = {"samples": n_rep, "tests_total": total, "test_detection_recall": found / total,
           "value_accuracy": val_ok / max(1, found), "status_accuracy": st_ok / max(1, found)}
    return {"prescription_printed": rx, "lab_report_printed": rep,
            "note": "Synthetic printed documents with photo-like noise. Handwriting is routed to Gemini fallback when confidence is low."}


def write_samples():
    out = ROOT / "samples"; out.mkdir(exist_ok=True)
    rng.seed(11)
    (out / "sample_prescription.jpg").write_bytes(make_prescription(0.4)[0])
    (out / "sample_cbc_report.jpg").write_bytes(make_report(0.3, ["CBC", "DIABETES"])[0])
    print("samples written to", out)


if __name__ == "__main__":
    if "--samples" in sys.argv:
        write_samples()
    m = evaluate()
    print(json.dumps(m, indent=1))
    (ROOT / "backend/models/ocr_metrics.json").write_text(json.dumps(m, indent=1))
