"""Loads the curated knowledge bases (diseases, medicines) and offers fast lookups."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz, process

KB_DIR = Path(__file__).resolve().parents[1] / "knowledge"


@lru_cache(maxsize=1)
def diseases() -> dict[str, dict]:
    data = json.loads((KB_DIR / "diseases.json").read_text(encoding="utf-8"))
    return {d["id"]: d for d in data}


@lru_cache(maxsize=1)
def medicines() -> list[dict]:
    return json.loads((KB_DIR / "medicines.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def medicine_lexicon() -> dict[str, dict]:
    """lower-case name (brand or generic or generic component) -> medicine record."""
    lex: dict[str, dict] = {}
    for m in medicines():
        names = [m["generic"]] + m["brands"]
        # also index first component of combinations and text before brackets
        names += [m["generic"].split(" +")[0], m["generic"].split(" (")[0]]
        for n in names:
            key = n.lower().strip()
            if len(key) >= 3 and key not in lex:
                lex[key] = m
    return lex


def find_medicine(token: str, min_score: int = 86) -> tuple[dict, str, float] | None:
    """Fuzzy lexicon search: returns (record, matched_name, score 0-1)."""
    t = token.lower().strip(" .,:;-()[]")
    if len(t) < 3:
        return None
    lex = medicine_lexicon()
    if t in lex:
        return lex[t], t, 1.0
    keys = list(lex.keys())
    best = process.extractOne(t, keys, scorer=fuzz.ratio, score_cutoff=min_score)
    if best:
        name, score, _ = best
        # guard against short tokens matching long names
        if abs(len(name) - len(t)) <= max(2, len(name) // 3):
            return lex[name], name, score / 100.0
    return None


def search_medicines(query: str, limit: int = 10, min_score: float = 78) -> list[tuple[dict, str, float]]:
    """Ranked medicine search for the Medicine search page: [(record, matched name, score 0-100)], best first.
    Tolerant of partial typing ("pantop") and spelling mistakes ("glycomit"); one result per medicine."""
    q = re.sub(r"\s+", " ", query.lower()).strip(" .,:;-()[]")
    if len(q) < 2:
        return []
    best: dict[str, tuple[dict, str, float]] = {}
    for name, rec in medicine_lexicon().items():
        if name == q:
            score = 100.0
        elif name.startswith(q):
            score = 96.0 - min(10, (len(name) - len(q)) / 3)     # typing the start of a name
        elif len(q) >= 3 and q in name:
            score = 88.0
        else:
            whole = fuzz.ratio(q, name)
            start = fuzz.ratio(q, name[:len(q)]) if len(q) >= 4 else 0  # misspelt start of a longer name
            score = max(whole, start - 6)
        if score >= min_score and (rec["generic"] not in best or score > best[rec["generic"]][2]):
            best[rec["generic"]] = (rec, name, score)
    return sorted(best.values(), key=lambda r: (-r[2], r[0]["generic"]))[:limit]


def find_medicines_in_text(text: str) -> list[tuple[dict, str]]:
    """Exact (word-boundary) mention search — used by chat."""
    found, seen = [], set()
    low = text.lower()
    for name, rec in sorted(medicine_lexicon().items(), key=lambda kv: -len(kv[0])):
        if rec["generic"] in seen:
            continue
        if re.search(r"(?<![a-z])" + re.escape(name) + r"(?![a-z])", low):
            found.append((rec, name))
            seen.add(rec["generic"])
    if not found:  # fuzzy fallback on individual words (OCR / typo tolerant)
        for w in re.findall(r"[a-zA-Z][a-zA-Z\-]{3,}", text):
            hit = find_medicine(w, min_score=88)
            if hit and hit[0]["generic"] not in seen:
                found.append((hit[0], hit[1]))
                seen.add(hit[0]["generic"])
    return found


def find_disease_mention(text: str) -> dict | None:
    low = text.lower()
    best = None
    for d in diseases().values():
        names = [d["name_en"].lower(), d["name_en"].split(" (")[0].lower(), d["id"].replace("_", " "),
                 d["name_hi"].split(" (")[0]]
        if "(" in d["name_hi"]:
            names.append(d["name_hi"].split("(")[1].rstrip(")").strip())
        extra = {"diabetes": ["sugar", "शुगर", "madhumeh"], "hypertension": ["bp", "blood pressure", "high bp"],
                 "tuberculosis": ["tb", "टीबी"], "gerd": ["acidity", "एसिडिटी", "acid reflux"],
                 "anemia": ["anaemia", "khoon ki kami", "hemoglobin kam"], "hepatitis": ["jaundice", "peeliya", "पीलिया"],
                 "common_cold": ["cold", "zukam", "sardi"], "influenza": ["flu"], "covid19": ["covid", "corona"],
                 "kidney_disease": ["kidney", "किडनी"], "heart_disease": ["heart", "dil ki bimari"],
                 "uti": ["urine infection"], "fungal_infection": ["fungal", "daad", "ringworm"],
                 "obesity": ["motapa", "weight loss", "मोटापा"], "migraine": ["migrane"]}
        names += extra.get(d["id"], [])
        for n in names:
            n = n.strip()
            if len(n) >= 2 and re.search(r"(?<![a-z\u0900-\u097F])" + re.escape(n) + r"(?![a-z\u0900-\u097F])", low):
                if best is None or len(n) > best[1]:
                    best = (d, len(n))
    return best[0] if best else None
