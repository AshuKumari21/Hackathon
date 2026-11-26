"""
Train & compare anemia-type models on complete blood count (CBC) values.

Data: Kılıçarslan, Çelik & Şahin — anemia dataset, Faculty of Medicine, Tokat Gaziosmanpaşa University, Turkey
(15,300 adults' CBC results, 2013-2018; pregnant women, children and cancer patients excluded).
Mendeley Data, DOI 10.17632/dt89jydgnv.1, licence CC BY 4.0. Paper: Biomedical Signal Processing and Control 63 (2020)
102231. File: training/data/anemia/SKILICARSLAN_Anemia_DataSet.xlsx (download from the Mendeley page).

Classes (All_Class; matches the class counts in the dataset description):
  0 no anemia (9,747) · 1 HGB anemia — low haemoglobin without iron / B12 / folate deficiency (1,019)
  2 iron-deficiency anemia (4,182) · 3 folate-deficiency anemia (153) · 4 B12-deficiency anemia (199)
GENDER: 0 = female (10,379), 1 = male (4,921) — matches the description's counts.

Leakage: the class labels were set from ferritin, folate and B12 (and the iron studies SD / SDTSD / TSD = serum iron,
iron-binding capacity, transferrin saturation). Those columns are NOT part of a CBC and reveal the label, so they are
used only in a reference run ("all_columns") to show the leakage; the deployed model uses CBC values only — and only the
ones our report reader extracts from a patient's report (haemoglobin, RBC, haematocrit, MCV, MCH, MCHC, RDW) plus sex.

Steps: remove duplicate rows -> stratified 80/20 train/test split -> Logistic Regression, Random Forest and XGBoost on
three feature sets -> best deployed model by 5-fold cross-validated macro F1 on the TRAIN split -> test metrics
(accuracy, precision, recall, macro F1, per-class report, confusion matrix) -> the probability needed before the app
shows the iron-deficiency note is chosen on out-of-fold TRAIN predictions (never on the test split) -> refit on all rows.

Writes backend/models/anemia_model.joblib and backend/models/anemia_metrics.json.
Run:  .venv\\Scripts\\python training/scripts/train_anemia_model.py
"""
from __future__ import annotations

import json
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

warnings.filterwarnings("ignore", category=UserWarning)

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "training/data/anemia/SKILICARSLAN_Anemia_DataSet.xlsx"
MODELS_DIR = ROOT / "backend/models"
SEED = 42

CLASSES = ["no_anemia", "hgb_anemia", "iron_deficiency_anemia", "folate_deficiency_anemia", "b12_deficiency_anemia"]
CLASS_NAMES = {
    "no_anemia": "No anemia",
    "hgb_anemia": "Anemia (low haemoglobin) without iron, B12 or folate deficiency",
    "iron_deficiency_anemia": "Iron-deficiency anemia",
    "folate_deficiency_anemia": "Folate-deficiency anemia",
    "b12_deficiency_anemia": "Vitamin B12-deficiency anemia",
}
CBC_ALL = ["WBC", "NE#", "LY#", "MO#", "EO#", "BA#", "RBC", "HGB", "HCT", "MCV", "MCH", "MCHC", "RDW", "PLT", "MPV", "PCT", "PDW"]
LABEL_REVEALING = ["SD", "SDTSD", "TSD", "FERRITTE", "FOLATE", "B12"]  # iron studies, ferritin, folate, B12
DEPLOYED = ["GENDER", "HGB", "RBC", "HCT", "MCV", "MCH", "MCHC", "RDW"]
FEATURE_SETS = {
    "all_columns": ["GENDER"] + CBC_ALL + LABEL_REVEALING,  # reference only — reveals the label (leakage)
    "cbc_all": ["GENDER"] + CBC_ALL,                        # every CBC value in the file
    "deployed_cbc": DEPLOYED,                               # what a patient's report gives us
}
# Report test names (backend/ml/report_analyzer.py) for each deployed feature; units match the dataset
REPORT_TESTS = {"HGB": "Hemoglobin", "RBC": "RBC Count", "HCT": "Hematocrit (PCV)", "MCV": "MCV", "MCH": "MCH",
                "MCHC": "MCHC", "RDW": "RDW"}
NOTE_CLASS = "iron_deficiency_anemia"   # the only class CBC values separate well enough to mention (see metrics)
NOTE_MIN_PRECISION = 0.85               # the note is shown only above a probability with this precision (train OOF)


def models() -> dict:
    return {
        "logistic_regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=4000, class_weight="balanced")),
        "random_forest": RandomForestClassifier(n_estimators=400, min_samples_leaf=2, class_weight="balanced_subsample",
                                                n_jobs=-1, random_state=SEED),
        "xgboost": XGBClassifier(n_estimators=300, max_depth=5, learning_rate=0.1, subsample=0.9, colsample_bytree=0.9,
                                 eval_metric="mlogloss", n_jobs=4, random_state=SEED),
    }


def fit(model, X, y):
    if isinstance(model, XGBClassifier):  # XGBoost has no class_weight: balance with sample weights
        return model.fit(X, y, sample_weight=compute_sample_weight("balanced", y))
    return model.fit(X, y)


def evaluate(model, X, y) -> dict:
    p = model.predict(X)
    prec, rec, f1, _ = precision_recall_fscore_support(y, p, average="macro", zero_division=0)
    return {"accuracy": accuracy_score(y, p), "precision": prec, "recall": rec, "f1": f1,
            "per_class": classification_report(y, p, labels=list(range(len(CLASSES))), target_names=CLASSES,
                                               output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y, p, labels=list(range(len(CLASSES)))).tolist()}


def cv_macro_f1(model, X, y) -> float:
    skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
    scores = []
    for a, b in skf.split(X, y):
        m = fit(clone(model), X[a], y[a])
        scores.append(f1_score(y[b], m.predict(X[b]), average="macro"))
    return float(np.mean(scores))


def oof_proba(model, X, y) -> np.ndarray:
    skf = StratifiedKFold(5, shuffle=True, random_state=SEED)
    out = np.zeros((len(y), len(CLASSES)))
    for a, b in skf.split(X, y):
        out[b] = fit(clone(model), X[a], y[a]).predict_proba(X[b])
    return out


def pick_threshold(proba: np.ndarray, y: np.ndarray, cls: int) -> float | None:
    """Smallest probability at which the class is predicted with >= NOTE_MIN_PRECISION (out-of-fold, train only)."""
    for th in np.round(np.arange(0.40, 0.96, 0.05), 2):
        sel = proba[:, cls] >= th
        if sel.sum() >= 30 and np.mean(y[sel] == cls) >= NOTE_MIN_PRECISION:
            return float(th)
    return None


def main() -> None:
    t0 = time.time()
    raw = pd.read_excel(DATA)
    rows_raw = len(raw)
    missing = int(raw.isna().sum().sum())
    dups = int(raw.duplicated().sum())
    df = raw.drop_duplicates().reset_index(drop=True)
    conflicting = int(df.duplicated(subset=[c for c in df.columns if c not in ("All_Class",) and "lass" not in c]).sum())
    y = df["All_Class"].to_numpy()
    idx_tr, idx_te = train_test_split(np.arange(len(df)), test_size=0.2, stratify=y, random_state=SEED)
    # leakage check 1: identical feature rows on both sides of the split
    key = df[DEPLOYED].round(4).astype(str).agg("|".join, axis=1)
    overlap = int(key.iloc[idx_te].isin(set(key.iloc[idx_tr])).sum())
    # leakage check 2: how much one column alone gives away (depth-3 tree, macro F1 on the test split)
    single = {}
    for c in ["GENDER"] + CBC_ALL + LABEL_REVEALING:
        tree = DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=0)
        tree.fit(df[[c]].to_numpy()[idx_tr], y[idx_tr])
        single[c] = round(float(f1_score(y[idx_te], tree.predict(df[[c]].to_numpy()[idx_te]), average="macro")), 3)

    comparison = {}
    for set_name, cols in FEATURE_SETS.items():
        X = df[cols].to_numpy(dtype=float)
        comparison[set_name] = {}
        for name, model in models().items():
            t1 = time.time()
            m = fit(clone(model), X[idx_tr], y[idx_tr])
            res = evaluate(m, X[idx_te], y[idx_te])
            res["train_seconds"] = round(time.time() - t1, 2)
            if set_name == "deployed_cbc":
                res["cv_macro_f1_train"] = cv_macro_f1(model, X[idx_tr], y[idx_tr])
            comparison[set_name][name] = res
            print(f"{set_name:<13} {name:<20} acc={res['accuracy']:.3f} macroF1={res['f1']:.3f}"
                  + (f" cvF1={res['cv_macro_f1_train']:.3f}" if "cv_macro_f1_train" in res else ""))

    dep = comparison["deployed_cbc"]
    best = max(dep, key=lambda k: dep[k]["cv_macro_f1_train"])
    X = df[DEPLOYED].to_numpy(dtype=float)
    cls = CLASSES.index(NOTE_CLASS)
    proba_oof = oof_proba(models()[best], X[idx_tr], y[idx_tr])
    threshold = pick_threshold(proba_oof, y[idx_tr], cls)
    m_tr = fit(clone(models()[best]), X[idx_tr], y[idx_tr])
    pte = m_tr.predict_proba(X[idx_te])[:, cls]
    sel = pte >= (threshold if threshold is not None else 1.1)
    note_test = {"threshold": threshold, "shown_for": int(sel.sum()),
                 "precision": float(np.mean(y[idx_te][sel] == cls)) if sel.sum() else None,
                 "recall": float(sel[y[idx_te] == cls].mean())}
    print(f"selected {best}; iron-deficiency note threshold {threshold} -> test precision {note_test['precision']}, "
          f"recall {note_test['recall']:.3f} ({note_test['shown_for']} of {len(idx_te)} test reports)")

    final = fit(clone(models()[best]), X, y)  # refit on all rows for the app
    ranges = {c: [float(df[c].min()), float(df[c].max())] for c in DEPLOYED if c != "GENDER"}
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": final, "model_name": best, "features": DEPLOYED, "classes": CLASSES, "class_names": CLASS_NAMES,
                 "report_tests": REPORT_TESTS, "gender_coding": {"female": 0, "male": 1}, "feature_ranges": ranges,
                 "note_class": NOTE_CLASS, "note_threshold": threshold, "adults_only": True},
                MODELS_DIR / "anemia_model.joblib")

    def short(res: dict) -> dict:
        return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()}

    metrics = {
        "task": "Anemia type from complete blood count values (shown to patients only as a non-diagnostic note)",
        "dataset": {
            "name": "Anemia dataset — Tokat Gaziosmanpaşa University (Kılıçarslan, Çelik & Şahin)",
            "source": "https://data.mendeley.com/datasets/dt89jydgnv/1", "doi": "10.17632/dt89jydgnv.1",
            "licence": "CC BY 4.0", "rows_raw": rows_raw, "missing_values": missing, "duplicate_rows_removed": dups,
            "rows": len(df), "train": len(idx_tr), "test": len(idx_te),
            "split": "stratified 80/20 train/test, random_state 42",
            "class_balance": {CLASSES[k]: int(v) for k, v in pd.Series(y).value_counts().sort_index().items()},
            "gender_coding": "0 = female, 1 = male",
            "identical_feature_rows_in_train_and_test": overlap,
            "same_features_different_label_rows": conflicting,
        },
        "classes": CLASS_NAMES,
        "feature_sets": FEATURE_SETS,
        "leakage": {
            "label_revealing_columns": LABEL_REVEALING,
            "finding": ("With ferritin, folate, B12 and the iron studies the best model is almost perfect, because the "
                        "class labels were set from those values. They are not part of a CBC, so the deployed model "
                        "does not use them."),
            "single_column_macro_f1": single,
        },
        "comparison": {s: {n: short({k: v for k, v in r.items() if k not in ("per_class", "confusion_matrix")})
                           for n, r in models_.items()} for s, models_ in comparison.items()},
        "selected": {"feature_set": "deployed_cbc", "model": best, "selected_by": "5-fold CV macro F1 on the train split",
                     "test": short(dep[best])},
        "patient_note": {"class": NOTE_CLASS, "min_precision_target": NOTE_MIN_PRECISION, **note_test,
                         "why_only_this_class": ("From CBC values alone the model separates 'no anemia' (defined by "
                                                 "haemoglobin) and iron-deficiency anemia; HGB anemia, folate and B12 "
                                                 "deficiency are not reliably separated, so no note is shown for them.")},
        "seconds": round(time.time() - t0, 1),
    }
    (MODELS_DIR / "anemia_metrics.json").write_text(json.dumps(metrics, indent=1), encoding="utf-8")
    print("wrote", MODELS_DIR / "anemia_model.joblib", "and anemia_metrics.json")


if __name__ == "__main__":
    main()
