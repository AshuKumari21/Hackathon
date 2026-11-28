# SwasthyaSaaS — BharatAI Healthcare Assistant (v2, hybrid)

A health assistant in **14 Indian languages** (English, Hindi, Bengali, Telugu, Marathi, Tamil, Gujarati, Kannada,
Malayalam, Punjabi, Odia, Assamese, Urdu, Bhojpuri — plus Hinglish in chat) whose **own trained models are the primary AI
layer**. Google Gemini is used **only as a fallback** when the local model is unsure. This implements the architecture in
the project presentation (slide 10): *Input router → self-trained model → confidence check → local answer or Gemini fallback*.

> ⚠️ Educational information only — not a diagnosis. In an emergency call **108 / 112**.

---

## Features

| Page | What it does |
|---|---|
| Home | Ask a question (typed or by voice) · today's medicines with a "Taken" tick per dose · your latest saved results · quick checks for blood pressure, blood sugar and BMI (educational, not a diagnosis) · health tip of the day · 108 / 112 |
| Health assistant | Chat in 14 languages; offline answers come from translation files, Gemini answers free questions when online; voice input and read-aloud |
| Health check-up | Guided 3 steps (body area → symptoms → how long / how bad / warning signs) → 30-condition model + urgency rules (emergency / see a doctor / home care) → "Find a doctor" |
| Prescriptions & reports | OCR of a photo or PDF: medicines (158 generics / 426 brands) with plain-language notes, 44 lab tests with reference ranges and status |
| Medicine search | Look up a medicine by brand or generic name |
| Health records | Save results (not images); open them again in the current language; trends for lab tests found in 2+ reports |
| Reminders | Created from a prescription (OD / BD / TDS / 1-0-1 … → editable times) or by hand; browser notifications while the app is open; never invents a dose |
| Diet guidance | Diet guides per condition, suggested from your latest saved record |
| Find doctors | Pick a specialist → Google Maps "near me" search · 104 helpline · eSanjeevani |
| `#/admin` (hidden) | Model insights and live evaluation for reviewers |

Privacy: health records and reminders are saved **only in this device's browser** (localStorage, behind
`src/lib/storage.ts`); clearing browser data removes them. There is no sample or fake data in the app.

## What changed from v1

| Area | v1 (prototype) | v2 (this version) |
|---|---|---|
| Chat | 100% Gemini | Local intent model + 30-disease model + medicine KB + MedQuAD retrieval; Gemini only below 0.60 confidence |
| Prescription OCR | 100% Gemini Vision | OpenCV preprocessing + Tesseract + lexicon search over 426 brand names + dose/frequency parser |
| Report analysis | 100% Gemini Vision | Local OCR/PDF text + 44 lab tests, printed reference ranges, OCR error guards |
| Disease prediction | — | 30 diseases, 4 models compared, best selected (Logistic Regression) |
| Offline mode | Fake (built results from the file name) | Real: `mode=local` never calls any external API |
| Safety | Prompt-only | Deterministic red-flag rules run before any model (108/112, Tele-MANAS 14416) |
| Frontend | Mock dashboards, fake metrics | Redesigned UI; every number comes from the backend |
| Bug fixed | `overall_summary` sent snake_case, UI expected camelCase | Normalised to camelCase for both local and Gemini paths |

## Measured results (held-out / test data)

**Disease prediction** (4,472 rows, 30 classes, StratifiedGroupKFold so paraphrases never leak across the split)

| Model | Accuracy | Macro F1 | Real free-text (Symptom2Disease) |
|---|---|---|---|
| **Logistic Regression (selected)** | 98.8% | 0.988 | 96.2% |
| Linear SVM | 98.8% | 0.988 | 96.2% |
| Random Forest | 97.8% | 0.978 | 92.4% |
| XGBoost | 94.4% | 0.945 | 84.8% |

| Module | Metric | Result |
|---|---|---|
| Intent classifier | accuracy (template test set) | 99.4% |
| MedQuAD retrieval (16,359 QA) | right topic top-1 / top-3 | 82.5% / 95.2% |
| Prescription OCR (printed, photo noise) | medicine recall / precision / dosage / frequency | 100% / 100% / 95.4% / 100% |
| Lab reports (printed, photo noise) | test detection / value / status | 99.0% / 97.4% / 98.5% |
| Anemia CBC model (deployed features) | accuracy / macro F1 (held-out) | 87.9% / 0.493 |
| Live evaluation in the UI | 16 end-to-end cases | 16 / 16 |

**Anemia pattern from a CBC** (Tokat Gaziosmanpaşa University dataset, 15,300 adults → 15,212 after removing
88 duplicate rows; stratified 80/20 split; 5 classes: no anemia, HGB anemia, iron-, folate- and B12-deficiency anemia)

| Features | Model | Accuracy | Macro F1 |
|---|---|---|---|
| All 23 columns incl. ferritin, folate, B12, iron studies — **leaks the label, not used** | Logistic Regression | 94.0% | 0.786 |
| All 23 columns incl. ferritin, folate, B12, iron studies — **leaks the label, not used** | Random Forest | 99.2% | 0.961 |
| All 23 columns incl. ferritin, folate, B12, iron studies — **leaks the label, not used** | XGBoost | 99.9% | 0.994 |
| All 17 CBC values + sex | Logistic Regression | 82.5% | 0.451 |
| All 17 CBC values + sex | Random Forest | 91.4% | 0.471 |
| All 17 CBC values + sex | XGBoost | 90.0% | 0.469 |
| 7 CBC values a report gives + sex (**deployed**) | Logistic Regression | 82.1% | 0.438 |
| 7 CBC values a report gives + sex (**deployed**) | Random Forest | 90.2% | 0.472 |
| 7 CBC values a report gives + sex (**deployed**) | XGBoost ✔ | 87.9% | 0.493 |

Selected by 5-fold cross-validated macro F1 on the train split. Per-class F1 on held-out data: no anemia 1.00 · hgb anemia 0.38 · iron deficiency anemia 0.81 · folate deficiency anemia 0.18 · b12 deficiency anemia 0.09.
**Leakage found and avoided:** the class labels were set from ferritin, folate and B12, so a model given those columns is
almost perfect (99.9%) — that number is not real skill. Without them, CBC values separate "no anemia" (defined by
haemoglobin) and iron-deficiency anemia, but **not** HGB-, folate- or B12-deficiency anemia. So patients only ever see one
non-diagnostic note — "This blood count pattern is often seen with iron-deficiency anemia… a doctor should confirm it" — and
only when the report has all 7 values and the patient's sex, the patient is an adult, and the model is at least
0.50 sure (chosen on training data only; on held-out reports that note was right 87.7% of the
time and found 71.7% of iron-deficiency cases).

**Cancer (research only — never used for patients):** `training/scripts/train_cancer_model.py` compares the same three models
on the Kaggle Cancer Prediction Dataset (age, sex, BMI, smoking, genetic risk, activity, alcohol, cancer history). Its metrics
appear only on the hidden `#/admin` page under "Research model — not used for patient predictions". Lifestyle factors cannot
diagnose cancer; the backend never loads this model, and a test checks that no patient-facing endpoint touches it.

| Model (1,500 rows, no duplicates, stratified 80/20 split) | Accuracy | Macro F1 | CV macro F1 (train) |
|---|---|---|---|
| Logistic Regression | 84.0% | 0.832 | 0.844 |
| Random Forest | 95.3% | 0.949 | 0.904 |
| **XGBoost (selected)** | 95.7% | 0.953 | 0.912 |

Leakage checks: no row is in both train and test, no single column reveals the label (best alone: cancer history, macro F1
0.64), and with shuffled labels the model falls to chance (0.48). The single 300-row test split is on the lucky side: over 25
repeated splits macro F1 is **0.921** (0.895–0.953) — that is the more honest number. The data has no stated clinical source
and looks generated (very clean risk patterns), so real-world accuracy is unknown.

**Read these honestly:** 9 of the 30 diseases (Obesity, Bronchitis, Influenza, COVID-19, Gastritis, Eczema, Kidney disease,
Anemia, Cancer) have no public symptom dataset in this project; their training rows are generated from curated symptom
profiles in `backend/knowledge/diseases.json` and must be validated with clinical data. Dermatitis is trained on the Kaggle
"Allergy" and "Drug Reaction" labels, which are only an approximate match for dermatitis. OCR was evaluated on synthetic
*printed* documents — handwriting is not covered and is routed to Gemini when confidence is low.

## Architecture

```
User ──► React 19 app ──► FastAPI
                             │
                    Safety rules (always first)
                             │
          ┌──────────── Input router ────────────┐
          ▼                  ▼                    ▼
   Chat / symptoms     Prescription          Lab report
   intent model        OCR + lexicon         OCR + 44-test parser
   disease model       dose/freq parser      range + status rules
   MedQuAD + KBs
          └────────────► Confidence check ◄──────┘
                  high ▼               ▼ low
            Local answer        Gemini fallback (if key + mode allows)
```

The app always routes automatically (hybrid). The API also accepts `mode=local` (never leaves the server) and
`mode=gemini` (for comparison on the review page).

## Project structure

```
backend/
  main.py                 FastAPI app & endpoints
  services/router.py      hybrid confidence router + usage stats
  services/gemini_service.py  Gemini fallback (original prompts)
  services/care.py        diet guides, specialists, saved records shown again in another language
  services/voice.py       read-aloud cache
  ml/                     text_normalizer, safety, models, chat_engine, ocr_engine, prescription_ocr,
                          report_analyzer, knowledge, guides, i18n, checkup, reminders, quick_checks
  knowledge/              diseases.json (30), medicines.json (158 generics / 426 brands), i18n/ (14 languages)
  models/                 trained artifacts + *_metrics.json
training/
  data/                   Kaggle Disease-Symptom, Symptom2Disease, built dataset
  scripts/                disease_knowledge, medicine_knowledge, build_disease_dataset,
                          train_disease_model, train_intent_model, build_medquad_index, evaluate_ocr
src/                      React frontend (lib/api.ts, lib/storage.ts, components/…, locales/ — 14 languages)
samples/                  demo prescription & lab report images
tests/                    backend tests (pytest)
```

## Setup

Needs Python 3.10–3.12 (some wheels fail on 3.13+), Node 20+, and the Tesseract OCR program (not a pip package):
Windows https://github.com/UB-Mannheim/tesseract/wiki · macOS `brew install tesseract` · Ubuntu `sudo apt install tesseract-ocr`.
Without Tesseract everything works except local OCR of images.

### 1. One-time setup
```bash
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
# macOS / Linux
bash scripts/setup.sh
```
Both create `.venv`, install the Python and npm packages, copy `.env.example` to `.env` and check Tesseract.
Add `GEMINI_API_KEY` to `.env` only if you want the online fallback — the app works offline without it.

### 2. Run (two terminals, from the project root)
```bash
.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000   # Windows
.venv/bin/python -m uvicorn backend.main:app --reload --port 8000        # macOS / Linux
npm run dev                                                               # http://localhost:5173 (proxies /api to :8000)
```
Or on Windows: `powershell -File scripts/start.ps1` (or VS Code → Run Task → "Start: backend + frontend").
Open http://localhost:8000/api/health/status — every entry in `local_models` should show `"loaded": true`.
On Windows, restart the backend by hand after editing backend files (`--reload` may miss changes).

### 3. Tests
```bash
.venv\Scripts\python -m pytest -q   # 668 backend tests (3 OCR tests need Tesseract; 2 need GEMINI_API_KEY and are skipped without it)
npm run build                       # type-check + production build
npx oxlint src                      # lint
```

### Retrain everything
```bash
python training/scripts/disease_knowledge.py
python training/scripts/medicine_knowledge.py
python training/scripts/build_disease_dataset.py
python training/scripts/train_disease_model.py      # compares LR / SVM / RF / XGBoost
python training/scripts/train_intent_model.py
python training/scripts/build_medquad_index.py      # downloads MedQuAD if missing
python training/scripts/evaluate_ocr.py --samples
python training/scripts/train_anemia_model.py       # needs training/data/anemia/SKILICARSLAN_Anemia_DataSet.xlsx
python training/scripts/train_cancer_model.py       # research only; needs training/data/The_Cancer_data_1500_V2.csv
```
The Model insights page reads the new metrics automatically.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health/status` | models, OCR, Gemini, thresholds |
| POST | `/api/health/chat` | `{message, language, conversation_id, mode, reply_language}` |
| POST | `/api/ml/predict-disease` | `{symptoms, language, top_k}` — always local |
| POST | `/api/health/analyze-document` | `{base64_image, mime_type, language, document_hint, mode}` |
| POST | `/api/health/scan-prescription` | legacy prescription schema |
| GET | `/api/ml/metrics` | evaluation results for the UI |
| GET | `/api/ml/diseases` | the 30 supported conditions |
| GET | `/api/system/stats` | local vs Gemini usage, latency |
| GET · POST | `/api/checkup/symptoms` · `/api/checkup/urgency` | Health check-up symptom lists and urgency rules |
| GET | `/api/medicines/search` | medicine search |
| GET | `/api/guides/diet` · `/api/guides/diet/{id}` | diet guides |
| GET | `/api/specialists` | specialist types with a Google Maps search link |
| POST | `/api/reminders/suggest` | prescription frequency → reminder times (no doses) |
| POST | `/api/records/render` | a saved record shown again in another language |
| POST | `/api/quick-checks/{kind}` | Home quick-check ranges, kind = bp / sugar / bmi (educational) |
| POST | `/api/voice/speak` · `/api/voice/transcribe` | read-aloud and voice input through the online helper |

Every response from chat / documents includes `engine` (`local`, `local-low-confidence`, `gemini`) and a `routing` object
explaining the decision.

## Deployment
* Backend: `Procfile` → `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` (the host needs the Tesseract binary — use a Docker image or an `apt` buildpack).
* Frontend: deploy `dist/` to Vercel/Netlify with `VITE_API_URL` pointing to the backend.

## Known limitations / next steps
* Handwritten prescriptions: train a CRNN on a labelled set (e.g. Prescription BD) to replace Tesseract for handwriting.
* Validate the 9 knowledge-derived diseases (and the approximate Dermatitis mapping) with clinical data; collect real chat
  logs to evaluate the intent model.
* All translations (interface and server content, 14 languages) are machine-made and need native speaker review — see
  `TRANSLATIONS.md`. Long MedQuAD answers exist only in English; offline they are summarised with a short note.
* The ready-made emergency message for Bhojpuri is the Hindi one (`backend/ml/safety.py`).
* Health records and reminders live only in one browser (no sync or backup); reminder notifications work only while the
  app is open.
* The anemia note is trained on one hospital's data from Turkey (2013–2018, adults, no pregnant women); it has not been
  validated on Indian patients or other lab equipment, and it cannot tell B12 / folate deficiency apart from CBC values.
* The cancer model is a research exercise on a small Kaggle dataset with no stated clinical source; it is never used for
  patients.
* Conversation memory is in-process (resets on restart); use Redis/MongoDB for multi-instance deployments.

## Datasets & licences

| # | Dataset | Used for | Licence |
|---|---|---|---|
| 1 | Kaggle Disease Symptom Prediction (itachi9604) | 30-disease model | see the Kaggle page |
| 2 | Symptom2Disease (niyarrbarman, Kaggle) | 30-disease model (real free text) | see the Kaggle page |
| 3 | MedQuAD (Ben Abacha & Demner-Fushman) | medical question answering | CC BY 4.0 |
| 4 | Anemia dataset, Tokat Gaziosmanpaşa University — Kılıçarslan, Çelik & Şahin, Mendeley Data, DOI 10.17632/dt89jydgnv.1 | anemia note on lab reports | CC BY 4.0 |
| 5 | Cancer Prediction Dataset — Rabie El Kharoua, Kaggle (rabieelkharoua/cancer-prediction-dataset) | research-only model (`#/admin`) | CC BY 4.0 |

CC BY 4.0 requires credit to the authors (given above) and a note of any changes: duplicate rows were removed before
training. Check each dataset's licence before commercial use.

## Team
Ashu Kumari · Suraj Kumar · R Yaswanth Kumar Reddy · Shaik Suhail · Gunda Venkata Sai Gowtham · Shivam Kumar
# SwasthyaSaaS
