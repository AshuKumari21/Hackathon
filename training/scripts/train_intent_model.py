"""
Train the chat intent classifier (English / Hinglish / Hindi).

Intents: GREETING, THANKS, SYMPTOM, MEDICINE_REQUEST, MEDICINE_INFORMATION, DIET, FIRST_AID,
         MEDICAL_REPORT, GENERAL_HEALTH, EMERGENCY

The training sentences are generated from templates + slot values (diseases,
medicines, symptoms) taken from the knowledge base, then a TF-IDF + Logistic
Regression model is trained and evaluated on a held-out split.
Emergency detection is ALSO enforced by a deterministic red-flag rule set in
the backend; the model is a second layer, never the only safety check.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from ml.text_normalizer import normalize_symptom_text  # noqa: E402

rng = random.Random(7)
KB = json.loads((ROOT / "backend/knowledge/diseases.json").read_text(encoding="utf-8"))
MEDS = json.loads((ROOT / "backend/knowledge/medicines.json").read_text(encoding="utf-8"))
diseases = [d["name_en"].split(" (")[0].lower() for d in KB]
medicines = [m["generic"].split(" (")[0].split(" +")[0] for m in MEDS] + [b for m in MEDS for b in m["brands"][:2]]
symptoms = sorted({s for d in KB for s in d["core"] + d["extra"]})
# Everyday symptom words people use when asking for medicine (English, Hinglish, Hindi)
common_sym = ["fever", "bukhar", "headache", "sir dard", "sar dard", "cough", "khansi", "cold", "zukam", "sardi",
              "sore throat", "gale me dard", "loose motion", "dast", "vomiting", "ulti", "acidity", "gas", "pet dard",
              "stomach pain", "body pain", "badan dard", "kabz", "constipation", "khujli", "itching", "बुखार", "सिरदर्द",
              "खाँसी", "जुकाम", "दस्त", "उल्टी", "पेट दर्द", "कब्ज", "खुजली"]

T = {
    "GREETING": ["hi", "hello", "hey", "namaste", "namaskar", "good morning", "good evening", "hello doctor",
                 "hi there", "नमस्ते", "नमस्कार", "kaise ho", "how are you", "who are you", "aap kaun ho", "what can you do",
                 "tum kya kar sakte ho", "hello ji", "hii", "good afternoon", "आप कौन हैं"],
    "THANKS": ["thank you", "thanks", "thanku", "thank you so much", "thanks a lot", "thank you doctor", "ok", "okay",
               "ok thanks", "okay thank you", "got it", "bye", "bye bye", "goodbye", "see you", "take care", "dhanyawad",
               "dhanyavaad", "shukriya", "bahut shukriya", "theek hai", "thik hai", "accha", "achha thik hai", "ok ji",
               "धन्यवाद", "शुक्रिया", "ठीक है", "अच्छा", "अलविदा", "great thanks", "that helped", "samajh gaya"],
    "MEDICINE_REQUEST": ["dava suggest karo", "dawa suggest karo", "koi dawa batao", "koi dawai bataiye", "kya dawa lu",
                         "kya dawai lu", "kaun si dawa lu", "konsi dawa le", "{csym} ki dawa", "{csym} ki dawai batao",
                         "{csym} ke liye kya dawa lu", "{csym} ke liye koi tablet", "{csym} ki goli batao",
                         "mujhe {csym} hai dawa suggest karo", "mujhe {csym} hai koi dawa batao", "{csym} me kaun si dawai le",
                         "medicine for {csym}", "which medicine for {csym}", "what medicine should I take for {csym}",
                         "suggest a medicine for {csym}", "best tablet for {csym}", "any tablet for {csym}",
                         "what can I take for {csym}", "{csym} के लिए कौन सी दवा", "{csym} की दवा बताओ",
                         "मुझे {csym} है दवा बताइए", "कोई दवा बताओ", "दवा सुझाइए", "suggest medicine", "medicine batao"],
    "SYMPTOM": ["I have {sym} and {sym2}", "since 3 days I have {sym}", "mujhe {sym} hai", "{sym} and {sym2} since yesterday",
                "I am suffering from {sym}", "mujhe {sym} aur {sym2} ho raha hai", "what is wrong with me, I have {sym}",
                "मुझे {sym} है", "I feel {sym}", "my child has {sym}", "mere bete ko {sym} hai", "{sym} ho raha hai kya karu",
                "kal se {sym} hai", "I have been having {sym} for a week", "my mother has {sym} and {sym2}",
                "which disease has {sym} and {sym2}", "I keep getting {sym}"],
    "MEDICINE_INFORMATION": ["what is {med} used for", "{med} kis kaam aati hai", "{med} ke side effects", "side effects of {med}",
                             "can I take {med}", "{med} kab leni chahiye", "is {med} safe", "tell me about {med}",
                             "{med} tablet ke bare me batao", "{med} क्या है", "how does {med} work", "{med} uses",
                             "can I take {med} with {med2}", "{med} aur {med2} saath le sakte hai", "what is the dose of {med}",
                             "{med} khali pet le sakte hai", "{med} ki dawai kis liye hai", "what medicine is {med}"],
    "DIET": ["what should I eat in {dis}", "diet for {dis}", "{dis} me kya khana chahiye", "{dis} me kya nahi khana chahiye",
             "foods to avoid in {dis}", "diet plan for weight loss", "healthy breakfast for diabetics", "kya khau {dis} me",
             "{dis} में क्या खाएं", "is rice good for {dis}", "can a {dis} patient eat mango", "protein rich vegetarian food",
             "nutrition tips", "best fruits for {dis}", "what to eat to increase hemoglobin", "khana kya khaye",
             "bp me kya khana chahiye", "sugar me kya khaye", "weight kam karne ke liye kya khaye", "high bp diet",
             "{dis} ke liye diet chart", "{dis} me kya parhez kare", "what to avoid eating in {dis}"],
    "FIRST_AID": ["first aid for burns", "jal gaya kya lagaye", "how to stop bleeding", "khoon nahi ruk raha cut lag gaya",
                  "snake bite first aid", "saanp ne kaat liya", "dog bite what to do", "kutte ne kaata", "first aid for fracture",
                  "someone fainted what to do", "nose bleeding first aid", "heat stroke first aid", "lu lag gayi",
                  "insect sting", "bichhu ne kaat liya", "sprain ankle first aid", "moch aa gayi", "जल गया क्या करें",
                  "choking first aid", "electric shock first aid"],
    "MEDICAL_REPORT": ["explain my blood report", "my hemoglobin is 9", "hba1c 7.8 meaning", "what does high sgpt mean",
                       "report samjhao", "mera cbc report normal hai kya", "platelet count 90000", "tsh is 8 what does it mean",
                       "cholesterol 260 is it high", "creatinine 1.8 meaning", "vitamin d is 12", "sugar fasting 140",
                       "मेरी रिपोर्ट समझाइए", "ldl high hai", "uric acid 8.2", "what is normal range of hemoglobin",
                       "lab report analysis", "my wbc is high"],
    "EMERGENCY": ["severe chest pain and sweating", "seene me tez dard aur pasina", "he is unconscious", "behosh ho gaya",
                  "can't breathe", "saans nahi aa rahi", "heart attack", "stroke symptoms face drooping", "lakwa maar gaya",
                  "heavy bleeding not stopping", "she took poison", "zeher kha liya", "seizure fits", "mirgi ka daura",
                  "suicide", "I want to kill myself", "accident head injury", "बेहोश हो गया", "सीने में तेज़ दर्द",
                  "baby not breathing", "vomiting blood", "khoon ki ulti"],
    "GENERAL_HEALTH": ["what is {dis}", "{dis} kya hai", "causes of {dis}", "how is {dis} treated", "is {dis} contagious",
                       "how to prevent {dis}", "{dis} se kaise bache", "symptoms of {dis}", "{dis} ke lakshan", "{dis} क्या है",
                       "how to sleep better", "how much water should I drink", "how to reduce stress", "benefits of walking",
                       "is {dis} curable", "{dis} ka ilaj", "what causes {dis}", "how to boost immunity", "yoga for back pain",
                       "how long does {dis} last", "which doctor to see for {dis}",
                       "bp kaise kam kare", "bp kaise control kare", "high bp kaise kam kare", "how to reduce bp",
                       "how to lower blood pressure", "sugar kaise control kare", "sugar kaise kam kare", "how to control sugar",
                       "neend nahi aati", "raat ko neend nahi aati kya kare", "how to sleep better", "can't sleep at night",
                       "weight kaise kam kare", "how to lose weight", "pet kaise kam kare", "motapa kaise kam kare",
                       "cholesterol kaise kam kare", "stress kaise kam kare", "tension bahut hai kya kare",
                       "{dis} kaise control kare", "{dis} kaise thik kare", "{dis} kaise kam kare", "how to control {dis}",
                       "बीपी कैसे कम करें", "शुगर कैसे कंट्रोल करें", "नींद नहीं आती", "वज़न कैसे कम करें"],
}


def fill(t):
    return (t.replace("{sym}", rng.choice(symptoms)).replace("{sym2}", rng.choice(symptoms))
             .replace("{csym}", rng.choice(common_sym))
             .replace("{med}", rng.choice(medicines)).replace("{med2}", rng.choice(medicines))
             .replace("{dis}", rng.choice(diseases)))


X, y = [], []
for intent, temps in T.items():
    n = 260 if any("{" in t for t in temps) else 0
    for t in temps:
        X.append(t), y.append(intent)
    for _ in range(n):
        X.append(fill(rng.choice(temps))), y.append(intent)
    if n == 0:  # small fixed sets: light augmentation
        for t in temps:
            for suf in ["", "?", " please", " ji", " sir"]:
                X.append(t + suf), y.append(intent)

Xn = [normalize_symptom_text(x)[0] for x in X]
Xtr, Xte, ytr, yte = train_test_split(Xn, y, test_size=0.2, random_state=1, stratify=y)
pipe = Pipeline([
    ("tfidf", FeatureUnion([("w", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                            ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True))])),
    ("clf", LogisticRegression(C=6, max_iter=3000, class_weight="balanced")),
])
pipe.fit(Xtr, ytr)
pred = pipe.predict(Xte)
acc = accuracy_score(yte, pred)
rep = classification_report(yte, pred, output_dict=True, zero_division=0)
print(f"intent accuracy={acc:.4f}")
pipe.fit(Xn, y)
out = ROOT / "backend/models"
joblib.dump({"pipeline": pipe, "labels": sorted(set(y))}, out / "intent_model.joblib", compress=3)
(out / "intent_metrics.json").write_text(json.dumps(
    {"accuracy": acc, "samples": len(X), "per_class": {k: v for k, v in rep.items() if k in T},
     "note": "Template-generated evaluation set; real chat logs should be collected and labelled for a realistic estimate."},
    indent=1))
print("saved intent model")
