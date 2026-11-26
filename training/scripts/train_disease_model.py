"""
Train & compare disease-prediction models (PDF slide 8: "Model Strategy").

  Symptoms text -> normalisation (Hindi/Hinglish -> English) -> TF-IDF (word + char n-grams)
  -> {Logistic Regression | Linear SVM | Random Forest | XGBoost}
  -> best model by macro-F1 on a held-out, leakage-free test split
  -> refit on all data -> backend/models/disease_model.joblib

Also writes backend/models/disease_metrics.json with accuracy, precision, recall,
F1, per-class report, confusion matrix and per-source / per-language accuracy.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import LabelEncoder
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from ml.text_normalizer import normalize_symptom_text  # noqa: E402

try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except Exception:  # pragma: no cover
    HAS_XGB = False

MODELS_DIR = ROOT / "backend" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def features(char=True, max_word=20000):
    parts = [("word", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=max_word, sublinear_tf=True))]
    if char:
        parts.append(("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2,
                                              max_features=40000, sublinear_tf=True)))
    return FeatureUnion(parts)


def candidates():
    c = {
        "logistic_regression": Pipeline([("tfidf", features()),
                                         ("clf", LogisticRegression(C=8.0, max_iter=3000))]),
        "linear_svm": Pipeline([("tfidf", features()),
                                ("clf", CalibratedClassifierCV(LinearSVC(C=0.8), cv=3))]),
        "random_forest": Pipeline([("tfidf", features(char=False, max_word=6000)),
                                   ("clf", RandomForestClassifier(n_estimators=400, n_jobs=-1, random_state=42,
                                                                  class_weight="balanced_subsample"))]),
    }
    if HAS_XGB:
        c["xgboost"] = Pipeline([("tfidf", features(char=False, max_word=4000)),
                                 ("clf", XGBClassifier(n_estimators=250, max_depth=6, learning_rate=0.2,
                                                       tree_method="hist", n_jobs=-1, eval_metric="mlogloss",
                                                       random_state=42))])
    return c


def main():
    df = pd.read_csv(ROOT / "training" / "data" / "disease_dataset.csv")
    df["norm"] = df["text"].map(lambda t: normalize_symptom_text(t)[0])
    le = LabelEncoder().fit(df["label"])
    y = le.transform(df["label"])

    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    tr_idx, te_idx = next(sgkf.split(df["norm"], y, groups=df["group"]))
    Xtr, Xte = df["norm"].iloc[tr_idx], df["norm"].iloc[te_idx]
    ytr, yte = y[tr_idx], y[te_idx]
    test_df = df.iloc[te_idx]
    assert not set(df["group"].iloc[tr_idx]) & set(test_df["group"]), "group leakage!"
    print(f"train={len(tr_idx)}  test={len(te_idx)}  classes={len(le.classes_)}")

    comparison, fitted = [], {}
    for name, model in candidates().items():
        t0 = time.time()
        model.fit(Xtr, ytr)
        train_s = time.time() - t0
        t1 = time.time()
        pred = model.predict(Xte)
        infer_ms = (time.time() - t1) / len(Xte) * 1000
        p, r, f, _ = precision_recall_fscore_support(yte, pred, average="macro", zero_division=0)
        acc = accuracy_score(yte, pred)
        by_source = {s: float(accuracy_score(yte[test_df["source"].values == s], pred[test_df["source"].values == s]))
                     for s in sorted(test_df["source"].unique())}
        by_lang = {s: float(accuracy_score(yte[test_df["lang"].values == s], pred[test_df["lang"].values == s]))
                   for s in sorted(test_df["lang"].unique())}
        row = dict(model=name, accuracy=acc, precision=p, recall=r, f1=f, train_seconds=round(train_s, 2),
                   inference_ms_per_sample=round(infer_ms, 3), accuracy_by_source=by_source, accuracy_by_language=by_lang)
        comparison.append(row)
        fitted[name] = (model, pred)
        print(f"{name:22s} acc={acc:.4f} P={p:.4f} R={r:.4f} F1={f:.4f}  by_source={ {k: round(v, 3) for k, v in by_source.items()} }")

    best = max(comparison, key=lambda r: (round(r["f1"], 4), r["accuracy"]))
    best_name = best["model"]
    best_model, best_pred = fitted[best_name]
    print(f"\nBest model: {best_name}")

    report = classification_report(yte, best_pred, target_names=le.classes_, output_dict=True, zero_division=0)
    cm = confusion_matrix(yte, best_pred).tolist()

    # Calibration-ish view: accuracy by confidence bucket (used to set the router threshold)
    proba = best_model.predict_proba(Xte)
    top = proba.max(axis=1)
    buckets = []
    for lo, hi in [(0, .3), (.3, .45), (.45, .6), (.6, .8), (.8, 1.01)]:
        m = (top >= lo) & (top < hi)
        if m.sum():
            buckets.append(dict(range=f"{lo:.2f}-{min(hi, 1):.2f}", n=int(m.sum()),
                                accuracy=float((proba[m].argmax(1) == yte[m]).mean())))

    # Refit best on all data for deployment
    final = candidates()[best_name]
    final.fit(df["norm"], y)
    joblib.dump({"pipeline": final, "labels": le.classes_.tolist(), "model_name": best_name},
                MODELS_DIR / "disease_model.joblib", compress=3)

    metrics = dict(
        task="30-disease prediction from symptom text",
        dataset=dict(rows=len(df), train=len(tr_idx), test=len(te_idx), classes=len(le.classes_),
                     by_source=df.groupby("source").size().to_dict(), by_language=df.groupby("lang").size().to_dict(),
                     split="StratifiedGroupKFold (paraphrases of one case never cross train/test)"),
        comparison=comparison,
        selected_model=best_name,
        labels=le.classes_.tolist(),
        per_class={k: v for k, v in report.items() if k in le.classes_},
        confusion_matrix=cm,
        confidence_buckets=buckets,
        notes=[
            "Kaggle + Symptom2Disease are public datasets; 'knowledge' rows are generated from the curated symptom "
            "profiles in backend/knowledge/diseases.json and should be replaced/validated with clinical data.",
            "Accuracy on knowledge-derived rows is optimistic because they share templates; the "
            "symptom2disease number is the most realistic estimate of free-text performance.",
        ],
        trained_at=time.strftime("%Y-%m-%d %H:%M:%S"),
    )
    (MODELS_DIR / "disease_metrics.json").write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    print("Saved model + metrics. Confidence buckets:", buckets)


if __name__ == "__main__":
    main()
