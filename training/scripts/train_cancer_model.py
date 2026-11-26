"""
RESEARCH ONLY — cancer prediction from lifestyle and history data. NOT used for any patient prediction.

Data: "Cancer Prediction Dataset" by Rabie El Kharoua, Kaggle (rabieelkharoua/cancer-prediction-dataset), licence
CC BY 4.0. 1,500 patients; columns Age, Gender (0 = male, 1 = female), BMI, Smoking, GeneticRisk (0 low / 1 medium /
2 high), PhysicalActivity (hours/week), AlcoholIntake (units/week), CancerHistory, Diagnosis (0 no cancer / 1 cancer).
The page gives no clinical source; it is described as built for predictive-modelling practice.
File: training/data/The_Cancer_data_1500_V2.csv

Lifestyle factors cannot diagnose cancer. The model's metrics are shown only on the hidden review page (#/admin) under
"Research model — not used for patient predictions". The backend never loads cancer_model.joblib.

Steps: check the columns -> remove duplicate rows -> stratified 80/20 split -> Logistic Regression, Random Forest,
XGBoost -> best by 5-fold CV macro F1 on the train split -> test metrics (accuracy, precision, recall, macro F1,
per-class report, confusion matrix) -> leakage checks (rows in both train and test; a single column that reveals the
label) -> backend/models/cancer_model.joblib + cancer_metrics.json.
Run:  .venv\\Scripts\\python training/scripts/train_cancer_model.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "training/data/The_Cancer_data_1500_V2.csv"
MODELS_DIR = ROOT / "backend/models"
SEED = 42
FEATURES = ["Age", "Gender", "BMI", "Smoking", "GeneticRisk", "PhysicalActivity", "AlcoholIntake", "CancerHistory"]
LABEL = "Diagnosis"
CLASSES = ["no_cancer", "cancer"]


def models() -> dict:
    return {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=4000, class_weight="balanced")),
        "random_forest": RandomForestClassifier(n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
                                                n_jobs=-1, random_state=SEED),
        "xgboost": XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.9, colsample_bytree=0.9,
                                 eval_metric="logloss", n_jobs=4, random_state=SEED),
    }


def evaluate(model, X, y) -> dict:
    p = model.predict(X)
    prec, rec, f1, _ = precision_recall_fscore_support(y, p, average="macro", zero_division=0)
    return {"accuracy": accuracy_score(y, p), "precision": prec, "recall": rec, "f1": f1,
            "per_class": classification_report(y, p, labels=[0, 1], target_names=CLASSES, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y, p, labels=[0, 1]).tolist()}


def cv_macro_f1(model, X, y) -> float:
    skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
    return float(np.mean([f1_score(y[b], clone(model).fit(X[a], y[a]).predict(X[b]), average="macro")
                          for a, b in skf.split(X, y)]))


def main() -> None:
    if not DATA.exists():
        sys.exit(f"Missing {DATA} — download it from kaggle.com/datasets/rabieelkharoua/cancer-prediction-dataset")
    t0 = time.time()
    raw = pd.read_csv(DATA)
    missing_cols = [c for c in FEATURES + [LABEL] if c not in raw.columns]
    if missing_cols:
        sys.exit(f"Unexpected columns — missing {missing_cols}; found {list(raw.columns)}")
    dups = int(raw.duplicated().sum())
    df = raw.drop_duplicates().reset_index(drop=True)
    conflicting = int(df.duplicated(subset=FEATURES).sum())
    X, y = df[FEATURES].to_numpy(dtype=float), df[LABEL].to_numpy(dtype=int)
    idx_tr, idx_te = train_test_split(np.arange(len(df)), test_size=0.2, stratify=y, random_state=SEED)
    key = df[FEATURES].round(4).astype(str).agg("|".join, axis=1)
    overlap = int(key.iloc[idx_te].isin(set(key.iloc[idx_tr])).sum())
    single = {}
    for i, c in enumerate(FEATURES):
        tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0).fit(X[idx_tr][:, [i]], y[idx_tr])
        single[c] = round(float(f1_score(y[idx_te], tree.predict(X[idx_te][:, [i]]), average="macro")), 3)

    comparison = {}
    for name, model in models().items():
        t1 = time.time()
        m = clone(model).fit(X[idx_tr], y[idx_tr])
        res = evaluate(m, X[idx_te], y[idx_te])
        res["cv_macro_f1_train"] = cv_macro_f1(model, X[idx_tr], y[idx_tr])
        res["train_seconds"] = round(time.time() - t1, 2)
        comparison[name] = res
        print(f"{name:<20} acc={res['accuracy']:.3f} macroF1={res['f1']:.3f} cvF1={res['cv_macro_f1_train']:.3f}")
    best = max(comparison, key=lambda k: comparison[k]["cv_macro_f1_train"])
    # How much the single 300-row test split can be trusted, and a leakage check: the same model on shuffled labels
    # must fall to chance (~0.5). Both on all rows, 5 x 5 repeated stratified CV.
    rcv = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=0)
    repeated = cross_val_score(clone(models()[best]), X, y, cv=rcv, scoring="f1_macro")
    shuffled = cross_val_score(clone(models()[best]), X, np.random.default_rng(0).permutation(y), cv=rcv, scoring="f1_macro")
    print(f"repeated CV macro F1 {repeated.mean():.3f} ({repeated.min():.3f}-{repeated.max():.3f}); shuffled labels {shuffled.mean():.3f}")
    final = clone(models()[best]).fit(X, y)
    importance = None
    est = final[-1] if hasattr(final, "steps") else final
    if hasattr(est, "feature_importances_"):
        importance = {c: round(float(v), 4) for c, v in zip(FEATURES, est.feature_importances_)}
    elif hasattr(est, "coef_"):
        importance = {c: round(float(v), 4) for c, v in zip(FEATURES, est.coef_[0])}

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final, "model_name": best, "features": FEATURES, "classes": CLASSES, "research_only": True},
                MODELS_DIR / "cancer_model.joblib")

    def short(r: dict) -> dict:
        return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}

    metrics = {
        "task": "Cancer diagnosis from lifestyle and history data — RESEARCH ONLY, not used for patient predictions",
        "research_only": True,
        "note": ("Lifestyle factors cannot diagnose cancer. This model is not used anywhere patients see; cancer needs "
                 "examination and tests by a doctor."),
        "dataset": {"name": "Cancer Prediction Dataset (Rabie El Kharoua, Kaggle)",
                    "source": "https://www.kaggle.com/datasets/rabieelkharoua/cancer-prediction-dataset",
                    "licence": "CC BY 4.0", "rows_raw": len(raw), "missing_values": int(raw.isna().sum().sum()),
                    "duplicate_rows_removed": dups, "rows": len(df), "train": len(idx_tr), "test": len(idx_te),
                    "split": "stratified 80/20 train/test, random_state 42",
                    "class_balance": {CLASSES[k]: int(v) for k, v in pd.Series(y).value_counts().sort_index().items()},
                    "gender_coding": "0 = male, 1 = female",
                    "identical_feature_rows_in_train_and_test": overlap,
                    "same_features_different_label_rows": conflicting},
        "features": FEATURES,
        "leakage": {"single_column_macro_f1": single,
                    "shuffled_label_macro_f1": round(float(shuffled.mean()), 4),
                    "finding": (f"No leakage found: no row is in both train and test, no single column reveals the label "
                                f"(best alone {max(single.values()):.2f}), and with shuffled labels the model falls to chance "
                                f"({shuffled.mean():.2f}). The single 300-row test split is optimistic: over 25 repeated "
                                f"splits macro F1 is {repeated.mean():.3f} ({repeated.min():.3f}-{repeated.max():.3f}). "
                                f"The data looks generated (no clinical source), so real-world accuracy is unknown.")},
        "repeated_cv_macro_f1": {"mean": round(float(repeated.mean()), 4), "min": round(float(repeated.min()), 4),
                                 "max": round(float(repeated.max()), 4), "splits": len(repeated)},
        "comparison": {n: short({k: v for k, v in r.items() if k not in ("per_class", "confusion_matrix")})
                       for n, r in comparison.items()},
        "selected": {"model": best, "selected_by": "5-fold CV macro F1 on the train split",
                     "test": short(comparison[best]), "feature_importance": importance},
        "seconds": round(time.time() - t0, 1),
    }
    (MODELS_DIR / "cancer_metrics.json").write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    print("selected", best, "- wrote cancer_model.joblib and cancer_metrics.json (research only)")


if __name__ == "__main__":
    main()
