# Translations — review status

The app interface and the text the server writes (health advice, report and prescription summaries) are
available in 14 languages. **English is the source.** Every other language is
**machine translated — needs native speaker review** before real patients rely on it.

## Where the text lives

- `src/locales/en.json` — English source (349 keys, including 80 `ad…` keys for the internal `#/admin` page). Add or change a string here first.
- `src/locales/<code>.json` — one file per language, with exactly the same keys. Only the chosen language is downloaded.
- `src/lib/i18n.ts` — language list, loading, `fmt()` for `{placeholders}`, right-to-left handling for Urdu.

Rules every translation must keep (checked by the validator used during development):
same keys and array lengths as English; the same `{placeholders}`; numbers as plain digits 0-9
(108, 112, 14416, 12 MB, …); text in the language's own script; nothing left in English except
SwasthyaSaaS, Tele-MANAS, ORS, JPG/PNG/PDF, MB, Chrome/Edge, km and medicine names.

## Status by language

| Language | Code | File | Status |
|---|---|---|---|
| English | `en` | `src/locales/en.json` | source text |
| हिन्दी (Hindi) | `hi` | `src/locales/hi.json` | machine translated — needs native speaker review |
| বাংলা (Bengali) | `bn` | `src/locales/bn.json` | machine translated — needs native speaker review |
| తెలుగు (Telugu) | `te` | `src/locales/te.json` | machine translated — needs native speaker review |
| मराठी (Marathi) | `mr` | `src/locales/mr.json` | machine translated — needs native speaker review |
| தமிழ் (Tamil) | `ta` | `src/locales/ta.json` | machine translated — needs native speaker review |
| ગુજરાતી (Gujarati) | `gu` | `src/locales/gu.json` | machine translated — needs native speaker review |
| ಕನ್ನಡ (Kannada) | `kn` | `src/locales/kn.json` | machine translated — needs native speaker review |
| മലയാളം (Malayalam) | `ml` | `src/locales/ml.json` | machine translated — needs native speaker review |
| ਪੰਜਾਬੀ (Punjabi) | `pa` | `src/locales/pa.json` | machine translated — needs native speaker review |
| ଓଡ଼ିଆ (Odia) | `or` | `src/locales/or.json` | machine translated — needs native speaker review |
| অসমীয়া (Assamese) | `as` | `src/locales/as.json` | machine translated — needs native speaker review |
| اردو (Urdu) | `ur` | `src/locales/ur.json` | machine translated — needs native speaker review (right-to-left) |
| भोजपुरी (Bhojpuri) | `bho` | `src/locales/bho.json` | machine translated — needs native speaker review |

## Points for reviewers

General — check in every language:
- `sosSigns` (emergency warning signs, especially "seizure / fit"), `mockWarn`, `call108`, `call112`, `sosSelfHarm`:
  these are safety messages — the meaning must be exact and urgent.
- `chip*` (symptom buttons) and menu items must stay short enough for a 360px phone screen.
- `daExplain` is the button label quoted inside `daEmpty` — keep the two identical.
- `pcDesc` says the symptom checker understands Hindi, English and Hinglish. That is accurate: the offline symptom
  model only reads those three, but its results are shown in the chosen language; the Health assistant answers in all languages.

Notes from translation, per language:
- **Hindi** — the chat suggestion examples are in Hinglish on purpose (many Hindi speakers type that way).
- **Bengali** — West Bengal usage (জল, ওষুধ); "document" as কাগজ.
- **Assamese** — uses ৰ / ৱ throughout; "seizure" written as "হঠাতে কঁপনি উঠা (ফিট)" — please confirm a better everyday word.
- **Telugu / Kannada** — "prescription" as మందుల చీటీ / ಔಷಧಿ ಚೀಟಿ; Kannada "specialty" (ತಜ್ಞತೆ) may be too formal.
- **Marathi** — prescription "प्रिस्क्रिप्शन", emergency "आणीबाणी"; seizure "फिट / आकडी येणे".
- **Bhojpuri** — grammar is Bhojpuri (बा/नइखे, रउआ, करीं); many nouns are shared with Hindi; greeting "प्रणाम".
- **Tamil / Malayalam** — Malayalam prescription "കുറിപ്പടി"; "rash" has no single everyday word in either language.
- **Gujarati / Punjabi** — Punjabi uses ਖਾਣ-ਪੀਣ for diet and ਖੁਰਾਕ only for dose (ਖੁਰਾਕ means both); greeting "ਸਤ ਸ੍ਰੀ ਅਕਾਲ".
- **Odia** — "seizure" as "ଝିଙ୍କି ମାରିବା (ମୃଗୀ / ଫିଟ୍)"; prescription/document as English loanwords in Odia script.
- **Urdu** — greeting "آداب"; "ایمرجنسی" (everyday) rather than "ہنگامی"; the whole layout is mirrored right-to-left.

## Server-generated content (added Nov 2026)

Everything the server writes is now also translated **offline** into all 13 languages above (works without internet).
**All of it is machine translated — needs native speaker review**, with the same rules as the interface plus:
medicine brand/generic names, test values, units, test abbreviations (HbA1c, TSH, LDL, …) and the numbers
108, 112, 14416 are never translated.

| What | English source | Translations | Strings per language |
|---|---|---|---|
| Chat / report / prescription sentences (greeting, symptom triage questions, "these symptoms are common…", "call 108 if…" safety line, report overview, doctor questions, document type names, prescription summary, dose durations, "standard adult range") | `backend/knowledge/i18n/strings/en.json` | `backend/knowledge/i18n/strings/<code>.json` (`hinglish.json` covers the chat sentences only) | 108 |
| Recognised symptom phrases ("pain behind the eyes") shown under "symptoms we understood" and in the chat | `backend/knowledge/i18n/symptoms/en.json` (exported from the symptom lexicon) | `backend/knowledge/i18n/symptoms/<code>.json` | 190 |
| Symptom care (12 symptoms), first aid (11), diet guides (10), wellbeing topics (3), 45 lab test names + explanations, prescription frequency / timing phrases | `backend/knowledge/i18n/content/en.json` (exported from `guides.py`, `report_analyzer.py`, `prescription_ocr.py`) | `backend/knowledge/i18n/content/<code>.json` | 361 |
| 30 diseases: name, description, self-care tips, urgent warning signs, specialist | `training/data/i18n/diseases/en.json` | `training/data/i18n/diseases/<code>.json`, merged into `backend/knowledge/diseases.json` by `training/scripts/disease_knowledge.py` | 288 |
| Medicine "use" and "caution" text (158 medicines) | `training/data/i18n/medicines/en.json` | `training/data/i18n/medicines/<code>.json`, merged into `backend/knowledge/medicines.json` by `training/scripts/medicine_knowledge.py` | 316 |

Status: hi, bn, te, mr, ta, gu, kn, ml, pa, or, as, ur, bho — **all machine translated — needs native speaker review.**
Hindi keeps the Hindi that was already in the code; only the missing parts (lab test names, prescription phrases,
specialists, medicine cautions, symptom phrases) were added. Symptom phrases translators were least sure about in
most languages: "hives", "nodal skin eruptions", "reduced range of motion", "swollen lymph nodes", "blackheads /
whiteheads", the word for "ankle" (Kannada, Bhojpuri) and "jaw" (Odia).

How it works:
- `backend/ml/i18n.py` reads these files. If a language, a key or a field is missing (or a list has the wrong
  length), the **English text is used — never an empty field**.
- To change English text, edit the code / training script, then run `python training/scripts/export_i18n_sources.py`
  (refreshes the English source files), update the translations, and re-run the two `*_knowledge.py` scripts.
- Text that exists only in English — MedQuAD answers in the chat — is translated by Gemini when the key is
  available; when the online helper is switched off it is shown in English with a short note in the user's language
  (`note_translation`), and when it is on but fails, with the "busy, try again" note (`online_busy`).
- The offline engine fully reads English, Hindi and Hinglish. In the other languages it recognises **symptom words**
  (see below), so symptom messages are answered offline in the user's language; Gemini answers them first when it is
  available. Messages it cannot understand get the real reason — `online_busy` / `online_unreachable` /
  `online_unavailable` with a "Try again" button — or, with the online helper off, `ask_again` ("describe your
  symptoms in simple words, or write in English, Hindi or Hinglish").

## Everyday symptom words (added Nov 2026) — needs native speaker review

`backend/knowledge/i18n/symptom_words/<code>.json` maps the words people actually type to the English symptom phrases
the offline models use, e.g. Gujarati "તાવ" → fever, "માથું દુખે" → headache, Tamil "காய்ச்சல்" / "ஜுரம்" → fever,
Telugu "జ్వరం" → fever, "ఒళ్ళు నొప్పులు" → body ache. Together with the translated symptom phrases
(`symptoms/<code>.json`) they are read by `backend/ml/text_normalizer.py`. **All machine-written — needs native
speaker review.**

| Language | Entries | Symptoms covered | Language | Entries | Symptoms covered |
|---|---|---|---|---|---|
| gu Gujarati | 295 | 55 | pa Punjabi | 310 | 51 |
| mr Marathi | 297 | 56 | bn Bengali | 238 | 52 |
| bho Bhojpuri | 316 | 53 | as Assamese | 201 | 51 |
| ta Tamil | 255 | 52 | or Odia | 219 | 52 |
| te Telugu | 238 | 51 | ur Urdu | 215 | 52 |
| kn Kannada | 240 | 51 | ml Malayalam | 244 | 51 |

How words are matched: each word by its stem (the word without its last vowel sign / virama) plus any ending, so
"காய்ச்சலும்" matches "காய்ச்சல்"; short words keep their full form ("ઝાડા" loose motions does not match "ઝાડ"
tree); Urdu allows only short noun endings; Assamese-only words apply only to Assamese text. Everyday words that look
like symptom words are protected (`_NOT_SYMPTOMS` in text_normalizer.py: Punjabi ਮਤਲਬ "meaning", ਸਿਰਫ਼ "only",
Malayalam ചുമതല "responsibility", دستیاب "available", दस्तावेज़ "document").

Words the translators were least sure about (please check first):
- **Mapping choices in every language:** words for "a cold" (શરદી, सर्दी, ജലദോഷം, ਜ਼ੁਕਾਮ, نزلہ زکام, জলুবু …) are mapped to
  runny nose; jaundice words (કમળો, कावीळ) to yellowish skin; "upset stomach" (Bengali পেট খারাপ) to loose motions.
- **Gujarati** — મોળ આવે (nausea), ફેર આવે / ફેર ચડે (dizziness), વાંસો / બરડો દુખે (back pain), ગળું પકડાઈ (sore throat), પિત્ત (acidity).
- **Marathi** — ओकारी (vomiting), गांधी उठलं (hives), कुडकुड (shivering), घसा धरला (sore throat), कंड सुटत (itching).
- **Bhojpuri** — घुमरी (dizziness), ओकाई आवत (nausea), डाँड़ दरद (back pain), धुकधुकी (palpitations), पोंटा बहत (runny nose), खोंखी (cough), जड़इया (chills).
- **Tamil** — ஓக்காளம் (nausea), இடுப்பு வலி (back pain; can mean hip), நெஞ்சு கரிக்குது (heartburn), கை கால் வலி (body ache), சளி (cold; also phlegm).
- **Telugu** — డోకు (vomiting), బేదులు (loose motions), తెమడ / కళ్ళె (phlegm), గుండె నొప్పి (chest pain), గొంతు మంట (sore throat), గ్యాస్ ట్రబుల్ (bloating).
- **Kannada** — ಗ್ಯಾಸ್ಟ್ರಿಕ್ (acidity), ಶೀತ / ನೆಗಡಿ (cold), ಗಂಟು ನೋವು (joint pain), ಮೈ ಬಿಸಿ (fever), ಮೈ ಕಡಿತ (itching), ಹೊಟ್ಟೆ ತೊಳಸು (nausea).
- **Malayalam** — നല്ല പനി (high fever), കഫക്കെട്ട് (phlegm), വയറുപോക്ക് / വയറൊഴിച്ചിൽ (loose motions), മൂത്രച്ചൂട് (burning urine), മേലുവേദന (body ache).
- **Punjabi** — ਤਾਪ (fever; also matches ਤਾਪਮਾਨ "temperature"), ਕਾਂਬਾ / ਪਾਲਾ ਲੱਗ (chills), ਹਰਾਰਤ (mild fever), ਸਰੀਰ ਸੁੱਕ (weight loss), ਜੁਲਾਬ (loose motions).
- **Bengali** — গা ম্যাজম্যাজ (body ache), শরীর ম্যাজম্যাজ (fatigue), হাঁপ ধরা (breathlessness).
- **Assamese** — ডিঙি খৰখৰ (sore throat), নাক টান (blocked nose), পেট চলা (loose motions), অৱসন্ন (fatigue), খোচ-পাঁচৰা, ধূসৰ দেখা (blurred vision).
- **Odia** — ଜର (colloquial fever), ମୁଣ୍ଡ ଦରଜ (headache), ଧଇଁସଇଁ (breathlessness), ଝାଡ଼ା ହେଉଛି (loose motions) vs ଝାଡ଼ା ହେଉନି (constipation) — one letter apart.
- **Urdu** — جاڑا لگ (chills), ہلکی حرارت (mild fever), اجابت نہیں (constipation), پیشاب میں درد → burning urination.
- Known limits: Devanagari words are shared by Hindi, Marathi and Bhojpuri (e.g. Hindi "सर्दी के मौसम", cold season, reads
  as runny nose); Assamese "ওজন কমা" (weight loss) also matches "ওজন কমাতে চাই" (want to lose weight).

New / changed server sentences (all languages, needs native speaker review): `online_busy`, `online_unreachable`,
`online_unavailable` (new) and `ask_again`, `note_translation` (reworded — they no longer say "no internet").

Points for reviewers (server content):
- Safety lines first: `soft_emergency` ("If the pain is sudden and severe… call 108 immediately"), `urgent_call`,
  `first_aid_call`, `rep_safety`, every disease's `urgent` list, and `first_aid.*`.
- Methotrexate caution: English stresses "ONCE A WEEK" in capitals; translations stress it with words ("only once a
  week") — check that the emphasis is strong enough.
- Specialist names are mostly "plain description (medical title)", which makes some chat sentences long.
- Fixed during review of the machine output (please confirm): Bhojpuri scabies no longer uses "खसरा" (measles);
  Bengali shingles no longer compared to ringworm; Telugu ringworm no longer compared to scabies (గజ్జి);
  Urdu lab "values" now "نتیجے" instead of "قیمتیں" (also means prices).
- Per language, the translators were least sure about:
  - **Hindi / Marathi** — hepatitis is glossed with the word for jaundice (कावीळ in Marathi) — jaundice is a symptom, not the disease.
  - **Bengali** — West Bengal spelling ডেঙ্গি; sprain first aid "splint it as it lies" is loosely worded.
  - **Telugu** — తామర is used for ringworm, and also in "ఎగ్జిమా (తామర)" — pick one word for each; "హై బీపీ" vs "BP" mixed.
  - **Tamil** — கிச்சடி (khichdi) usually means a rava dish in Tamil Nadu; long Tamil names for some lab tests.
  - **Gujarati** — "jock itch" rendered as "જાંઘના સાંધામાં ખંજવાળ"; Sildenafil use word નપુંસકતા is blunt.
  - **Kannada** — ankle (ಹರಡು) and wheezing words; Karnataka food names (ಮೊಸರನ್ನ, ಸಜ್ಜೆ) used instead of transliterations.
  - **Malayalam** — `see_doctor_if` became a heading with a colon; North-Indian food names transliterated (ഖിച്ച്ഡി).
  - **Punjabi** — "confusion" as "ਹੋਸ਼ ਟਿਕਾਣੇ ਨਾ ਰਹਿਣਾ (ਉਲਝਣ)"; folk names for typhoid, shingles, chickenpox.
  - **Odia** — "confusion" as "ବିଭ୍ରାନ୍ତି" with an added explanation; "afternoon" as formal "ମଧ୍ୟାହ୍ନ".
  - **Assamese** — words for seizures, confusion, scabies (খোচ-পাঁচৰা) and chickenpox (আকৰা) chosen by the translator.
  - **Urdu** — greeting "آداب"; Methotrexate emphasis "صرف"; a few rare terms glossed in brackets.
  - **Bhojpuri** — "confusion" as "घबराहट-भ्रम" (needs a better word); gender words मरद / औरत may be too informal for a report.
- The chat's example questions (`example_1`–`example_4`) are translated; offline, the symptom examples are understood
  through the everyday symptom words, the medicine and diet examples only online.

## Voice: read-aloud and voice input (added Nov 2026) — needs native speaker review

New interface keys in `src/locales/<code>.json` (all 14 languages, machine translated — needs native speaker review):
`voicePreparing`, `voiceUnavailable` ("Voice is not available for this language yet"), `voiceOffline`, `voiceBusy`,
`voiceUnreachable`, `voiceRecording`, `voiceTranscribing`, `voiceCheckText`, `voiceNoMic`, `voiceHelpTitle`,
`voiceHelpIntro`, `voiceHelpWindows`, `voiceHelpAndroid`. Reworded and re-translated: `sf3Body` and FAQ `a3`
(voice may be processed by Google Gemini when the device has no built-in voice for the language; recordings are not
kept) and FAQ `a4`. `voiceBusy` / `voiceUnreachable` use exactly the server sentences `online_busy` /
`online_unreachable`. The Windows / Android menu names are kept in English (that is what most devices show).
A key missing in a translation now shows in English (never as an empty label).

## Health check-up, Medicine search and updated home / landing text (added Nov 2026) — needs native speaker review

80 new interface keys in `src/locales/<code>.json`, all 14 languages, machine translated — needs native speaker review:
- Health check-up (guided, step by step): `hcStep`, `hcBack`, `hcNext`, `hcSeeResult`, `hcStartAgain`, `hcWhereTitle`,
  `hcWhereHint`, the 7 body areas `hcArea*`, `hcPickTitle`, `hcPickHint`, `hcOtherArea`, `hcSelected`, `hcOwnWords`,
  `hcOwnWordsPlaceholder`, `hcPickNeeded`, `hcQuestionsTitle`, `hcDaysQ`, `hcDays1`–`hcDays4`, `hcSeverityQ`, `hcMild`,
  `hcModerate`, `hcSevere`, `hcAgeQ`, `hcAgeChild`, `hcAgeAdult`, `hcAgeOlder`, the warning-sign questions `hcRedTitle`,
  `hcRedBreathing`, `hcRedChest`, `hcRedConfusion`, `hcRedBleeding`, `hcRedBabyFever`, `hcYes`, `hcNo`, `hcAnswerAll`,
  the urgency levels `hcUrgEmergency` ("Emergency — call 108 now"), `hcUrgDoctor`, `hcUrgDoctorBody`, `hcUrgHome`,
  `hcUrgHomeBody`, the reasons `hcWhy*`, `hcMatchHigh` / `hcMatchMedium` / `hcMatchLow`, `hcYourAnswers`, `hcAskSummary`.
- Medicine search: `medicines` (navigation), `msDesc`, `msPlaceholder`, `msSearchLabel`, `msPopular`, `msSearching`,
  `msResults`, `msNoMatch`, `msBrands`, `msGeneric`, `msUse`, `msCaution`, `msSafety` ("Take medicines only as
  prescribed. Ask your doctor or pharmacist about the dose.").
- Home / landing / FAQ: `ovMedicinesDesc`, `f7Title`, `f7Body`, `q7`, `a7`.

Reworded and re-translated (the old "Symptom checker" became the guided "Health check-up"): `predictor`, `pcDesc`,
`ovPredictorDesc`, `ovAssistantDesc`, `f1Title`, `f1Body`, `f4Body`, `heroSub`, `ctaSymptoms`, `a6`.
Check first: the warning-sign questions and `hcUrgEmergency` (safety), `msSafety`, and that the three tool names —
Health check-up, Health assistant, Medicine search — read naturally and are used consistently.
The symptom checkboxes reuse the translated symptom phrases (`backend/knowledge/i18n/symptoms/<code>.json`).

## Health records, Diet guidance, Reminders, Find a specialist (added Nov 2026) — needs native speaker review

The sample data (fake prescription, doctors, reminders, records) was removed; these pages now work with the user's own
data, saved only in this browser. 78 new interface keys in `src/locales/<code>.json`, all 14 languages, machine
translated — needs native speaker review:
- Health records: `recDesc`, `recPrivacy`, `recEmptyTitle`, `recEmptyBody`, `recUpload`, `recStartCheckup`,
  `recTypePrescription`, `recTypeReport`, `recTypeCheckup`, `recSavedOn`, `recOpen`, `recClose`, `recDelete`,
  `recDeleteConfirm`, `recDeleteAll`, `recDeleteAllConfirm`, `recSave`, `recSaved`, `recTrends`, `recTrendHint`, `recTests`,
  `recOutside`, `recMedicinesCount`, `recCreateReminders`.
- Diet guidance: `dtDesc`, `dtChoose`, `dtSuggested`, `dtAll`, `dtTips`, `dtNote`, `dtEmpty`.
- Reminders: `remDesc`, `remAdd`, `remMedicine`, `remHowTo`, `remTimes`, `remAddTime`, `remStart`, `remEnd`, `remSave`,
  `remCancel`, `remEdit`, `remPause`, `remResume`, `remPaused`, `remDelete`, `remDeleteConfirm`, `remEmpty`, `remFromRx`,
  `remFromRxHint`, `remSaveAll`, `remRemove`, `remAsNeeded`, `remUnknownFreq`, `remWeekly`, `remNoDose`, `remNeedTime`,
  `remNotifyTitle`, `remNotifyBody`, `remNotifyOn`, `remNotifyBlocked`, `remNotifyEnabled`, `remNotifyUnsupported`, `remDue`.
- Find a specialist: `fdDesc`, `fdChoose`, `fdSearchMaps`, `fdOpensNewTab`, `fdFreeTitle`, `fd104Title`, `fd104Body`,
  `fdCall104`, `fdEsanTitle`, `fdEsanBody`, `fdEsanOpen`, `fdEmergency`, `findDoctor`.
- Health check-up: `hcGastroAdvice` (ORS; see a doctor if blood in the stool, no urine for 8 hours, or more than 2 days).

Reworded and re-translated: `mockTitle` ("Health check-up"), `sf3Body` and FAQ `a3` (records and reminders are saved
only in this device's browser; clearing browser data removes them). Removed: the old `dg*`, `dd*`, `rm*`, `hm*` keys of
the sample-data pages. Check first: `remNoDose`, `recPrivacy`, `hcGastroAdvice`, `fdEmergency`. Specialist names on the
Find a specialist page come from the translated disease knowledge (`specialist_<code>`); the Google Maps search itself is
always sent in English ("cardiologist near me"), which Maps handles best.

## New Home page: today's medicines, latest results, quick checks, health tips (added Nov 2026) — needs native speaker review

The Home page no longer repeats the sidebar; it shows the user's own data. 96 new interface keys in
`src/locales/<code>.json`, all 14 languages, machine translated — needs native speaker review:
- Ask box and sections: `homeAskLabel`, `homeAskPlaceholder`, `homeAskHint`, `homeMedsTitle`, `homeMedsTaken`,
  `homeMedsProgress`, `homeMedsEmpty`, `homeMedsUpload`, `homeMedsNoneToday`, `homeMedsManage`, `homeLatestTitle`,
  `homeLatestEmpty`, `homeInRange`, `homeAllInRange`, `homeOutsideCount`, `homeMoreItems`.
- Quick checks (blood pressure, blood sugar, BMI): `qcTitle`, `qcIntro`, `qcBp`, `qcSugar`, `qcBmi`, `qcSystolic`,
  `qcDiastolic`, `qcSugarValue`, `qcFasting`, `qcAfterMeal`, `qcHeight`, `qcWeight`, `qcCheck`, `qcInvalidRange`,
  `qcInvalidOrder`, `qcInvalidTogether`, `qcInvalidGeneric`, `qcNotDiagnosis`, `qcRecheck`, `qcBpNormal`, `qcBpElevated`,
  `qcBpStage1`, `qcBpStage2`, `qcBpUrgent`, `qcBpUrgentMsg`, `qcSugarLow`, `qcSugarNormal`, `qcSugarAbove`, `qcSugarHigh`,
  `qcSugarLowMsg`, `qcBmiValue`, `qcBmiUnder`, `qcBmiNormal`, `qcBmiOver`, `qcBmiObese`, `qcBmiNote`.
- Health tip of the day: `tipTitle`, `tipSeason`, `tip1` … `tip32` (one per day), and season tips `tipRain1`–`tipRain3`
  (June–September), `tipHeat1`–`tipHeat3` (April–June), `tipCold1`–`tipCold4` (December–February).

Removed: the old Home card texts `ovPredictorDesc`, `ovDocumentsDesc`, `ovMedicinesDesc`, `ovAssistantDesc`,
`ovRemindersDesc`, `ovMemoryDesc`, `ovDietDesc`, `ovDoctorsDesc`, `start`. Check first: `qcBpUrgentMsg`, `qcSugarLowMsg`,
`qcNotDiagnosis`, `tipHeat3`, `tipRain3`, `tipCold4`, `tip23` (Tele-MANAS 14416) — and that "Elevated" / "High — stage 1" /
"High — stage 2" and "Above normal" / "High" read as clearly different levels. Translators wrote "BMI" in each script
followed by "(BMI)"; units (mmHg, mg/dL, cm, kg) are shown untranslated.

## Anemia note, review-page models, Bhojpuri chat and reminder timings (added Nov 2026) — needs native speaker review

- Server sentence `note_anemia_iron_model` in `backend/knowledge/i18n/strings/<code>.json` (all 14 languages): the
  non-diagnostic note added to a lab report when the CBC anemia model sees an iron-deficiency pattern ("…often seen with
  iron-deficiency anemia. This is not a diagnosis — a doctor should confirm it…"). Check first: it must never read as a diagnosis.
- Review page (`#/admin`) keys in `src/locales/<code>.json`: `adAnemiaTitle`, `adAnemiaDesc`, `adFeatureSet`, `adSetAll`,
  `adSetCbc`, `adSetDeployed`, `adPerClass`, `adAnemiaNoteRule`, `adLeakage`, `adResearchTitle`, `adCancerDesc`,
  `adCancerNote`, `adCancerMissing`. Check first: `adResearchTitle` and `adCancerNote` (research only — not used for patients).
- Bhojpuri chat now answers in Bhojpuri (it used Hindi before); the Bhojpuri emergency and self-harm messages are in
  `SAFETY_PHRASES_REVIEW.md`.
- Reminder timings ("Before food", "After food", "Empty stomach", "At night", "With food") are stored as codes and shown in
  the current language. The words are the server's existing `rx_timing` translations, copied into `src/lib/reminderText.ts`
  so reminders saved in any language can be recognised.

## Not covered by these files

- Medicine names on the user's own prescriptions and reminders are shown as printed / typed.
- On the internal review page (`#/admin`), model names (Logistic Regression, XGBoost…), dataset names and metric
  names (Accuracy, F1, recall / precision rows) and the notes written by the training scripts stay in English.
- Medicine drug classes (e.g. "PDE5 inhibitor") are shown only in English chat replies.
- Answers written by Gemini follow the chosen language but are not reviewed.
- Emergency phrases detected in chat and the ready-made emergency messages are reviewed separately in `SAFETY_PHRASES_REVIEW.md`.
