"""
Local OCR engine (offline).

Pipeline (PDF slide 9 — "For Prescription Images"):
  decode -> resize -> grayscale -> denoise -> deskew -> adaptive threshold -> Tesseract LSTM OCR
PDFs: embedded text is read directly (pdfplumber); scanned pages are rendered and OCR'd.

Returns words with confidences and bounding boxes (in % of page size) so the
frontend can draw highlight boxes over the document.
"""
from __future__ import annotations

import io
import re
import shutil
import time

import cv2
import numpy as np
from PIL import Image

def _find_tesseract() -> str | None:
    """PATH first, then TESSERACT_CMD env var, then the default Windows install folders."""
    import os
    for cand in (os.getenv("TESSERACT_CMD"), shutil.which("tesseract"),
                 r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                 r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                 os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
                 "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"):
        if cand and os.path.isfile(cand):
            return cand
    return None


try:
    import pytesseract
    _TESS = _find_tesseract()
    if _TESS:
        pytesseract.pytesseract.tesseract_cmd = _TESS
    TESSERACT_OK = _TESS is not None
except Exception:  # pragma: no cover
    pytesseract = None
    TESSERACT_OK = False


def tesseract_available() -> bool:
    return TESSERACT_OK


# ---------------------------------------------------------------------------
# Image preprocessing
# ---------------------------------------------------------------------------
def decode_image(data: bytes) -> np.ndarray:
    arr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:  # e.g. webp/heic unsupported by this OpenCV build -> try Pillow
        pil = Image.open(io.BytesIO(data)).convert("RGB")
        img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    return img


def _deskew(gray: np.ndarray) -> np.ndarray:
    inv = cv2.bitwise_not(gray)
    thr = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thr > 0))
    if len(coords) < 500:
        return gray
    angle = cv2.minAreaRect(coords.astype(np.float32))[-1]
    angle = -(90 + angle) if angle < -45 else -angle
    if angle > 45:
        angle -= 90
    if abs(angle) < 0.5 or abs(angle) > 15:
        return gray
    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def preprocess(img: np.ndarray) -> dict[str, np.ndarray]:
    """Returns intermediate stages (useful for debugging / the demo)."""
    h, w = img.shape[:2]
    target = 1800
    scale = target / max(h, w)
    if scale > 1.05 or scale < 0.7:
        img = cv2.resize(img, None, fx=scale, fy=scale,
                         interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    den = cv2.fastNlMeansDenoising(gray, None, h=12, templateWindowSize=7, searchWindowSize=21)
    desk = _deskew(den)
    thr = cv2.adaptiveThreshold(desk, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15)
    return {"resized": img, "gray": gray, "denoised": den, "deskewed": desk, "threshold": thr}


# ---------------------------------------------------------------------------
# OCR
# ---------------------------------------------------------------------------
def _ocr_words(img: np.ndarray, psm: int) -> list[dict]:
    data = pytesseract.image_to_data(img, lang="eng", config=f"--oem 1 --psm {psm}",
                                     output_type=pytesseract.Output.DICT)
    H, W = img.shape[:2]
    words = []
    for i, txt in enumerate(data["text"]):
        txt = (txt or "").strip()
        conf = float(data["conf"][i])
        if not txt or conf < 0:
            continue
        words.append({
            "text": txt, "conf": conf / 100.0,
            "block": data["block_num"][i], "par": data["par_num"][i], "line": data["line_num"][i],
            "x": data["left"][i] / W * 100, "y": data["top"][i] / H * 100,
            "w": data["width"][i] / W * 100, "h": data["height"][i] / H * 100,
        })
    return words


def _group_lines(words: list[dict]) -> list[dict]:
    lines: dict[tuple, list[dict]] = {}
    for w in words:
        lines.setdefault((w["block"], w["par"], w["line"]), []).append(w)
    out = []
    for key, ws in lines.items():
        ws.sort(key=lambda w: w["x"])
        x0 = min(w["x"] for w in ws); y0 = min(w["y"] for w in ws)
        x1 = max(w["x"] + w["w"] for w in ws); y1 = max(w["y"] + w["h"] for w in ws)
        out.append({"text": " ".join(w["text"] for w in ws), "conf": float(np.mean([w["conf"] for w in ws])),
                    "words": ws, "bbox": {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}})
    out.sort(key=lambda l: (round(l["bbox"]["y"], 0), l["bbox"]["x"]))
    return out


def ocr_image_bytes(data: bytes) -> dict:
    if not TESSERACT_OK:
        raise RuntimeError("Tesseract OCR is not installed on this server.")
    t0 = time.perf_counter()
    img = decode_image(data)
    stages = preprocess(img)
    # Try binarised and denoised-gray variants; keep the one with better mean confidence.
    # Try variants in order of usual quality; stop early once the read is clearly good.
    best = None
    for name, psm in (("deskewed", 6), ("threshold", 6), ("deskewed", 4)):
        words = _ocr_words(stages[name], psm)
        if not words:
            continue
        mean = float(np.mean([w["conf"] for w in words]))
        score = mean * min(1.0, len(words) / 15)
        if best is None or score > best[0]:
            best = (score, words, f"{name}/psm{psm}")
        if mean >= 0.85 and len(words) >= 12:
            break
    words = best[1] if best else []
    lines = _group_lines(words)
    return {
        "text": "\n".join(l["text"] for l in lines),
        "lines": lines,
        "mean_confidence": float(np.mean([w["conf"] for w in words])) if words else 0.0,
        "word_count": len(words),
        "variant": best[2] if best else None,
        "pages": 1,
        "source": "tesseract",
        "latency_ms": round((time.perf_counter() - t0) * 1000),
    }


def extract_pdf(data: bytes, max_pages: int = 5) -> dict:
    """Embedded text first (exact, confidence 1.0); falls back to OCR for scanned pages."""
    import pdfplumber
    t0 = time.perf_counter()
    lines, confs, n_pages, used_ocr = [], [], 0, False
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        n_pages = len(pdf.pages)
        for pno, page in enumerate(pdf.pages[:max_pages], start=1):
            txt = page.extract_text() or ""
            if len(txt.strip()) > 40:
                for ln in txt.splitlines():
                    if ln.strip():
                        lines.append({"text": ln.strip(), "conf": 1.0, "words": [], "bbox": None, "page": pno})
                        confs.append(1.0)
            elif TESSERACT_OK:
                used_ocr = True
                pil = page.to_image(resolution=200).original.convert("RGB")
                buf = io.BytesIO(); pil.save(buf, format="PNG")
                r = ocr_image_bytes(buf.getvalue())
                for l in r["lines"]:
                    l["page"] = pno
                    lines.append(l); confs.append(l["conf"])
    return {
        "text": "\n".join(l["text"] for l in lines), "lines": lines,
        "mean_confidence": float(np.mean(confs)) if confs else 0.0, "word_count": sum(len(l["text"].split()) for l in lines),
        "pages": n_pages, "source": "pdf-ocr" if used_ocr else "pdf-text",
        "latency_ms": round((time.perf_counter() - t0) * 1000),
    }


def extract_document(data: bytes, mime_type: str) -> dict:
    if mime_type == "application/pdf" or data[:4] == b"%PDF":
        return extract_pdf(data)
    return ocr_image_bytes(data)


def clean_ocr_line(s: str) -> str:
    s = s.replace("|", " ").replace("_", " ").replace("—", "-").replace("–", "-").replace("’", "'")
    s = re.sub(r"[^\w\s.,:/%()+\-<>=]", " ", s)
    return re.sub(r"\s+", " ", s).strip()
