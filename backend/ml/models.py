"""
Runtime wrappers around the self-trained models. All run on CPU, offline.
Models are lazy-loaded once and cached for the life of the process.
"""
from __future__ import annotations

import json
import re
import time
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

from .knowledge import diseases
from .text_normalizer import detect_language, lexicon_variants, normalize_symptom_text

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"

# Thresholds chosen from the confidence-bucket table in disease_metrics.json:
# predictions with top probability >= 0.45 were ~96–100% correct on held-out data.
DISEASE_CONFIDENCE_THRESHOLD = 0.45
MEDQUAD_SIMILARITY_THRESHOLD = 0.30
INTENT_CONFIDENCE_THRESHOLD = 0.40
# Symptoms that appear in almost every illness. On their own they never point to one disease.
GENERIC_SYMPTOMS = frozenset({
    "fever", "mild fever", "high fever", "headache", "severe headache", "body ache", "muscle pain", "fatigue", "weakness",
    "cough", "runny nose", "sore throat", "nausea", "loss of appetite", "chills",
})


def enough_symptoms_for_prediction(matched: list[str]) -> bool:
    """A closest-match disease is shown only with at least 3 recognised symptoms, or at least 2 of which at least
    one is NOT generic (e.g. fever + headache is not enough; fever + pain behind the eyes is)."""
    specific = [s for s in matched if s not in GENERIC_SYMPTOMS]
    return len(matched) >= 3 or (len(matched) >= 2 and len(specific) >= 1)


@lru_cache(maxsize=1)
def _symptom_patterns() -> list[tuple[str, re.Pattern]]:
    """Every symptom phrase the system knows: all core/extra phrases in diseases.json plus the canonical
    English names of the Hindi/Hinglish lexicon. Longest first, matched on word boundaries."""
    phrases = {p.lower() for d in diseases().values() for p in d["core"] + d["extra"]}
    phrases |= {k.lower() for k in lexicon_variants()}
    ordered = sorted(phrases, key=len, reverse=True)
    return [(p, re.compile(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])")) for p in ordered]


def recognise_symptoms(text: str) -> list[str]:
    """Distinct recognised symptoms in any language we support offline (English, Hindi, Hinglish).
    Hindi/Hinglish words are first mapped to English by the lexicon; a longer phrase consumes the shorter
    phrases inside it, so 'high fever' counts once (not as 'high fever' + 'fever')."""
    norm, _ = normalize_symptom_text(text)
    t = norm.lower()
    found: list[str] = []
    for phrase, pat in _symptom_patterns():
        if pat.search(t):
            found.append(phrase)
            t = pat.sub(" | ", t)
    return found


class DiseasePredictor:
    def __init__(self):
        art = joblib.load(MODELS_DIR / "disease_model.joblib")
        self.pipe = art["pipeline"]
        self.labels: list[str] = art["labels"]
        self.model_name: str = art["model_name"]

    def predict(self, text: str, top_k: int = 5) -> dict:
        t0 = time.perf_counter()
        norm, _ = normalize_symptom_text(text)
        matched = recognise_symptoms(text)
        proba = self.pipe.predict_proba([norm])[0]
        order = np.argsort(proba)[::-1][:top_k]
        kb = diseases()
        preds = []
        for i in order:
            d = kb[self.labels[i]]
            preds.append({
                "id": d["id"], "name": d["name_en"], "name_hi": d["name_hi"], "probability": round(float(proba[i]), 4),
                "specialist": d["specialist"],
            })
        top = preds[0]["probability"]
        margin = top - (preds[1]["probability"] if len(preds) > 1 else 0)
        # Too little information: one symptom, or only common/generic symptoms (fever + headache), never gives a
        # disease answer — however long the message is or however high the model's score.
        info_ok = enough_symptoms_for_prediction(matched)
        confident = top >= DISEASE_CONFIDENCE_THRESHOLD and info_ok
        return {
            "predictions": preds,
            "top_probability": top,
            "margin": round(float(margin), 4),
            "is_confident": bool(confident),
            "needs_more_info": not info_ok,
            "normalized_text": norm,
            "matched_symptoms": matched,
            "detected_language": detect_language(text),
            "model": self.model_name,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        }


class IntentClassifier:
    def __init__(self):
        art = joblib.load(MODELS_DIR / "intent_model.joblib")
        self.pipe = art["pipeline"]

    def predict(self, text: str) -> tuple[str, float]:
        norm, _ = normalize_symptom_text(text)
        proba = self.pipe.predict_proba([norm])[0]
        i = int(np.argmax(proba))
        return self.pipe.classes_[i], float(proba[i])

    def predict_top(self, text: str, k: int = 2) -> list[tuple[str, float]]:
        """The k most likely intents, best first: [(label, probability), ...]."""
        norm, _ = normalize_symptom_text(text)
        proba = self.pipe.predict_proba([norm])[0]
        return [(self.pipe.classes_[i], float(proba[i])) for i in np.argsort(proba)[::-1][:k]]


class MedQuADRetriever:
    def __init__(self):
        art = joblib.load(MODELS_DIR / "medquad_index.joblib")
        self.vec = art["vectorizer"]
        self.X = art["matrix"]
        self.records = art["records"]

    def search(self, query: str, k: int = 3) -> list[dict]:
        q = self.vec.transform([query])
        sims = (self.X @ q.T).toarray().ravel()
        idx = np.argsort(sims)[::-1][:k]
        return [dict(self.records[i], score=round(float(sims[i]), 4)) for i in idx]


@lru_cache(maxsize=1)
def disease_predictor() -> DiseasePredictor:
    return DiseasePredictor()


@lru_cache(maxsize=1)
def intent_classifier() -> IntentClassifier:
    return IntentClassifier()


@lru_cache(maxsize=1)
def medquad() -> MedQuADRetriever:
    return MedQuADRetriever()


def load_metrics() -> dict:
    """Evaluation results for the review page. `cancer` is a RESEARCH-ONLY model: only its metrics file is read here —
    the backend never loads cancer_model.joblib and no patient-facing endpoint uses it."""
    out = {}
    for name in ("disease", "intent", "medquad", "ocr", "anemia", "cancer"):
        p = MODELS_DIR / f"{name}_metrics.json"
        if p.exists():
            out[name] = json.loads(p.read_text())
    return out


def warmup() -> dict:
    status = {}
    from .text_normalizer import _regional_lexicon  # symptom words in 12 more languages (~3 s to compile)
    from . import anemia

    def anemia_model():
        if not anemia.available():
            raise FileNotFoundError("anemia_model.joblib missing — run training/scripts/train_anemia_model.py")

    for name, fn in (("disease", disease_predictor), ("intent", intent_classifier), ("medquad", medquad),
                     ("regional_words", _regional_lexicon), ("anemia", anemia_model)):
        t0 = time.perf_counter()
        try:
            fn()
            status[name] = {"loaded": True, "load_ms": round((time.perf_counter() - t0) * 1000)}
        except Exception as e:  # pragma: no cover
            status[name] = {"loaded": False, "error": str(e)}
    return status
