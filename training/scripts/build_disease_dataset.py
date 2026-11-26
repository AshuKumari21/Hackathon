"""
Build the unified 30-disease training set.

Sources
  1. Kaggle "Disease Symptom Prediction" (itachi9604 / kaushil268) — 41 diseases, 132 binary symptoms.
     -> mapped to our 30 targets, duplicate rows removed, converted to sentences.
  2. Symptom2Disease (niyarrbarman) — 1,200 natural-language symptom descriptions, 24 diseases.
  3. Knowledge-derived samples from backend/knowledge/diseases.json (English, Hinglish, Hindi).
     These cover the 10 diseases that no public dataset in this project has
     (Obesity, Bronchitis, Influenza, COVID-19, Gastritis, Eczema, Kidney disease,
     Dermatitis, Anemia, Cancer) and add multilingual phrasing for all 30.

Each row gets a `group` id so that paraphrases of the same underlying case
never end up in both train and test (prevents leakage / inflated accuracy).

Output: training/data/disease_dataset.csv  (columns: text, label, source, lang, group)
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from ml.text_normalizer import lexicon_variants  # noqa: E402

DATA = ROOT / "training" / "data"
KB = json.loads((ROOT / "backend" / "knowledge" / "diseases.json").read_text(encoding="utf-8"))
rng = random.Random(42)

kaggle_map, s2d_map = {}, {}
for d in KB:
    for lab in d["kaggle"]:
        kaggle_map[lab.strip().lower()] = d["id"]
    for lab in d["s2d"]:
        s2d_map[lab.strip().lower()] = d["id"]

EN_TEMPLATES = [
    "I have {s}.", "I am suffering from {s}.", "Symptoms: {s}.", "For the last few days I have {s}.",
    "I've been having {s}.", "My problem is {s}.", "Patient reports {s}.", "I feel {s}.",
    "Since {d} days I have {s}.", "I am experiencing {s}.",
]
HINGLISH_TEMPLATES = [
    "mujhe {s} ho raha hai", "{d} din se {s} hai", "doctor sahab mujhe {s} hai", "mere ko {s} ho rahi hai",
    "kal se {s} hai", "{s} hai kya karu", "mujhe {s} hai aur bahut pareshani hai", "pichle {d} din se {s}",
]
HI_TEMPLATES = [
    "मुझे {s} है", "{d} दिन से {s} हो रहा है", "डॉक्टर साहब, मुझे {s} है", "कल से {s} है", "मुझे {s} की समस्या है",
]


def join_en(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def join_hinglish(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " aur " + items[-1]


def join_hi(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " और " + items[-1]


LEX = lexicon_variants()


def to_variant(sym: str, script: str):
    vars_ = LEX.get(sym, [])
    if script == "deva":
        pool = [v for v in vars_ if re.search(r"[\u0900-\u097F]", v)]
    else:
        pool = [v for v in vars_ if re.search(r"[a-z]", v)]
    return rng.choice(pool) if pool else None


def clean_kaggle_symptom(s: str) -> str:
    s = s.replace("_", " ").strip()
    s = re.sub(r"\s+", " ", s)
    fixes = {"spotting urination": "spotting during urination", "dischromic patches": "discoloured patches",
             "foul smell of urine": "foul smelling urine", "fluid overload.1": "fluid overload"}
    return fixes.get(s, s)


rows = []

# --- 1. Kaggle -------------------------------------------------------------
kg = pd.read_csv(DATA / "kaggle_disease_symptom_training.csv").copy()
kg = kg.loc[:, ~kg.columns.str.startswith("Unnamed")]
sym_cols = [c for c in kg.columns if c != "prognosis"]
kg["label"] = kg["prognosis"].str.strip().str.lower().map(kaggle_map)
n_before = len(kg)
kg = kg.dropna(subset=["label"]).drop_duplicates()
print(f"[kaggle] {n_before} rows -> {len(kg)} unique rows mapped to target diseases")
for i, rd in enumerate(kg.to_dict("records")):
    syms = [clean_kaggle_symptom(c) for c in sym_cols if rd[c] == 1]
    if not syms:
        continue
    for k in range(3):  # 3 phrasings per unique case, same group
        s = syms[:]
        rng.shuffle(s)
        if len(s) > 3 and k > 0:
            s = s[: max(3, len(s) - rng.randint(0, 2))]  # light symptom dropout
        text = rng.choice(EN_TEMPLATES).format(s=join_en(s), d=rng.randint(2, 7))
        rows.append(dict(text=text, label=rd["label"], source="kaggle", lang="en", group=f"kg{i}"))

# --- 2. Symptom2Disease ----------------------------------------------------
s2 = pd.read_csv(DATA / "symptom2disease.csv")
s2["label_id"] = s2["label"].str.strip().str.lower().map(s2d_map)
print(f"[s2d] {len(s2)} rows, {s2['label_id'].notna().sum()} mapped to target diseases")
for i, r in s2.dropna(subset=["label_id"]).iterrows():
    rows.append(dict(text=r["text"], label=r["label_id"], source="symptom2disease", lang="en", group=f"s2d{i}"))

# --- 3. Knowledge-derived (multilingual) ------------------------------------
missing_public = {d["id"] for d in KB if not d["kaggle"] and not d["s2d"]}
gid = 0
for d in KB:
    n_en = 90 if d["id"] in missing_public else 30
    n_hing = 45 if d["id"] in missing_public else 25
    n_hi = 25 if d["id"] in missing_public else 15
    for lang, n in (("en", n_en), ("hinglish", n_hing), ("hi", n_hi)):
        made = 0
        tries = 0
        while made < n and tries < n * 20:
            tries += 1
            k_core = rng.randint(2, min(4, len(d["core"])))
            k_extra = rng.randint(0, min(2, len(d["extra"])))
            syms = rng.sample(d["core"], k_core) + rng.sample(d["extra"], k_extra)
            rng.shuffle(syms)
            if lang == "en":
                text = rng.choice(EN_TEMPLATES).format(s=join_en(syms), d=rng.randint(2, 7))
            else:
                script = "deva" if lang == "hi" else "roman"
                conv = [to_variant(s, script) or (None if lang == "hi" else s) for s in syms]
                conv = [c for c in conv if c]
                if len(conv) < 2:
                    continue
                if lang == "hi":
                    text = rng.choice(HI_TEMPLATES).format(s=join_hi(conv), d=rng.randint(2, 7))
                else:
                    text = rng.choice(HINGLISH_TEMPLATES).format(s=join_hinglish(conv), d=rng.randint(2, 7))
            rows.append(dict(text=text, label=d["id"], source="knowledge", lang=lang, group=f"kb{gid}"))
            gid += 1
            made += 1

df = pd.DataFrame(rows).drop_duplicates(subset=["text", "label"])
out = DATA / "disease_dataset.csv"
df.to_csv(out, index=False)
print(f"\nWrote {len(df)} rows -> {out}")
print(df.groupby("source").size().to_string())
print(df.groupby("lang").size().to_string())
print(f"classes: {df['label'].nunique()}")
print(df["label"].value_counts().to_string())
