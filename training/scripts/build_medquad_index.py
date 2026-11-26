"""
Build the offline medical Q&A retrieval index from MedQuAD (NIH, CC BY 4.0).

  python training/scripts/build_medquad_index.py [path/to/MedQuAD-master]

If the path is missing, the repository is downloaded from GitHub.
Note: MedQuAD folders 10/11/12 (MedlinePlus) ship without answers for copyright
reasons; only QA pairs with an answer are indexed.

Evaluation (proxy): 20% of questions are held out; for each held-out question the
top-k retrieved training questions are checked for the same *focus* (disease /
topic). This measures "did we find the right topic", which is what the chat uses.
"""
from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
URL = "https://codeload.github.com/abachaa/MedQuAD/zip/refs/heads/master"


def locate(arg: str | None) -> Path:
    if arg and Path(arg).exists():
        return Path(arg)
    cache = ROOT / "training" / "data" / "MedQuAD-master"
    if cache.exists():
        return cache
    import urllib.request
    print("Downloading MedQuAD ...")
    data = urllib.request.urlopen(URL, timeout=120).read()
    zipfile.ZipFile(io.BytesIO(data)).extractall(cache.parent)
    return cache


def parse(folder: Path) -> pd.DataFrame:
    rows = []
    for xml in sorted(folder.rglob("*.xml")):
        try:
            root = ET.parse(xml).getroot()
        except ET.ParseError:
            continue
        focus = (root.findtext("Focus") or "").strip()
        url = root.attrib.get("url", "")
        source = root.attrib.get("source", xml.parent.name)
        for qa in root.iter("QAPair"):
            q = qa.find("Question")
            a = (qa.findtext("Answer") or "").strip()
            if q is None or not a:
                continue
            a = re.sub(r"\s+", " ", a)
            rows.append(dict(question=(q.text or "").strip(), qtype=q.attrib.get("qtype", ""), answer=a,
                             focus=focus, source=source, url=url))
    df = pd.DataFrame(rows).drop_duplicates(subset=["question", "answer"])
    return df[df["question"].str.len() > 5].reset_index(drop=True)


def main():
    folder = locate(sys.argv[1] if len(sys.argv) > 1 else None)
    df = parse(folder)
    print(f"QA pairs with answers: {len(df)} | focuses: {df['focus'].nunique()}")

    def doc(r):  # index question + focus (focus repeated for weight)
        return f"{r.question} {r.focus} {r.focus}"

    # --- proxy evaluation ---
    multi = df.groupby("focus").filter(lambda g: len(g) >= 2)
    tr, te = train_test_split(multi, test_size=0.2, random_state=0)
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english", min_df=1)
    Xtr = vec.fit_transform(tr.apply(doc, axis=1))
    Xte = vec.transform(te["question"])
    sims = (Xte @ Xtr.T).toarray()
    top = np.argsort(-sims, axis=1)[:, :5]
    tf = tr["focus"].values
    hit = lambda k: float(np.mean([te["focus"].values[i] in tf[top[i, :k]] for i in range(len(te))]))
    metrics = {"qa_pairs": int(len(df)), "focuses": int(df["focus"].nunique()), "eval_questions": int(len(te)),
               "focus_match_top1": hit(1), "focus_match_top3": hit(3), "focus_match_top5": hit(5),
               "metric": "held-out question -> retrieved QA has same focus/topic"}
    print(metrics)

    # --- final index on everything ---
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english", min_df=1, max_features=120000)
    X = vec.fit_transform(df.apply(doc, axis=1))
    df["answer"] = df["answer"].str.slice(0, 1800)  # keep artifact small
    out = ROOT / "backend" / "models"
    joblib.dump({"vectorizer": vec, "matrix": X.astype(np.float32),
                 "records": df[["question", "qtype", "answer", "focus", "source", "url"]].to_dict("records")},
                out / "medquad_index.joblib", compress=3)
    (out / "medquad_metrics.json").write_text(json.dumps(metrics, indent=1))
    print("saved medquad index")


if __name__ == "__main__":
    main()
