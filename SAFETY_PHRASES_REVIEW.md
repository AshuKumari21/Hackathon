# Emergency phrases and messages — native speaker review

**Status: every phrase and message below needs native speaker review.** They were written to add offline emergency
detection for more Indian languages and have not yet been checked by native speakers or clinicians.

- Source of truth: `REGIONAL_RED_FLAGS`, `MESSAGES` and `SELF_HARM_MESSAGES` in `backend/ml/safety.py` (additions section at the end).
- Matching: a phrase is found anywhere inside the message (substring), after Unicode NFC normalisation and removal of
  zero-width joiners. Short stems (e.g. "विष प्याय") are deliberate so that inflected forms also match.
- Urdu: Arabic-keyboard letters are normalised before matching (ي/ى→ی, ك→ک, ه→ہ, ة→ۃ), so a phrase matches
  whichever keyboard was used. Assamese is told apart from Bengali by the letters ৰ / ৱ.
- General emergency messages contain 108 and 112; self-harm messages contain 14416 (Tele-MANAS), 112 and 108 —
  the same split as the existing English and Hindi messages.
- What to check for each phrase: (1) is it a natural way people describe this emergency? (2) common spellings or
  colloquial forms that are missing, (3) could it appear in an ordinary, non-emergency sentence (false alarm)?
- What to check for each message: correct, calm and clear; the numbers must stay as digits.
- Totals: 226 phrases in 11 languages; 2 messages per language (Bhojpuri: messages only — see the end).

## Bengali (বাংলা) — `bn`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | বুকে প্রচণ্ড ব্যথা | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | বুকে তীব্র ব্যথা | intense chest pain | needs native speaker review |
| 3 | Severe chest pain / heart attack | হার্ট অ্যাটাক | heart attack | needs native speaker review |
| 4 | Cannot breathe | শ্বাস নিতে পারছি না | I cannot breathe | needs native speaker review |
| 5 | Cannot breathe | শ্বাস নিতে পারছে না | he/she cannot breathe | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | মুখ বেঁকে গেছে | face has drooped / become crooked | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | এক দিক অবশ | one side numb / weak | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | পক্ষাঘাত | paralysis | needs native speaker review |
| 9 | Unconscious / seizure | অজ্ঞান হয়ে | has become unconscious | needs native speaker review |
| 10 | Unconscious / seizure | জ্ঞান নেই | not conscious | needs native speaker review |
| 11 | Unconscious / seizure | খিঁচুনি | seizure / fits | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | প্রচুর রক্তপাত | heavy bleeding | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | রক্তপাত থামছে না | bleeding is not stopping | needs native speaker review |
| 14 | Heavy bleeding / vomiting blood | রক্ত বমি | vomiting blood | needs native speaker review |
| 15 | Poisoning / snake bite | বিষ খেয়েছে | has taken poison | needs native speaker review |
| 16 | Poisoning / snake bite | বিষ খেয়েছি | I have taken poison | needs native speaker review |
| 17 | Poisoning / snake bite | সাপে কামড় | snake bite | needs native speaker review |
| 18 | Suicide / self-harm | আত্মহত্যা | suicide | needs native speaker review |
| 19 | Suicide / self-harm | মরে যেতে চাই | I want to die | needs native speaker review |
| 20 | Suicide / self-harm | নিজের ক্ষতি করতে চাই | I want to harm myself | needs native speaker review |
| 21 | Baby not breathing | বাচ্চা শ্বাস নিচ্ছে না | baby is not breathing | needs native speaker review |
| 22 | Baby not breathing | শিশু শ্বাস নিচ্ছে না | infant is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ এটি একটি জরুরি চিকিৎসা পরিস্থিতি হতে পারে। এখনই 108 (অ্যাম্বুলেন্স) বা 112 নম্বরে ফোন করুন, অথবা নিকটতম হাসপাতালের জরুরি বিভাগে যান। অনলাইন পরামর্শের জন্য অপেক্ষা করবেন না।

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 আপনি এমন অনুভব করছেন জেনে আমি সত্যিই দুঃখিত। আপনি একা নন। দয়া করে এখনই Tele-MANAS-এ 14416 নম্বরে ফোন করুন — বিনামূল্যে, 24×7। তাৎক্ষণিক বিপদ হলে 112 বা 108 নম্বরে ফোন করুন। বিশ্বস্ত কাউকে জানান এবং তাঁর সঙ্গে থাকুন।

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Tamil (தமிழ்) — `ta`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | கடுமையான நெஞ்சு வலி | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | நெஞ்சில் கடுமையான வலி | severe pain in the chest | needs native speaker review |
| 3 | Severe chest pain / heart attack | மாரடைப்பு | heart attack | needs native speaker review |
| 4 | Cannot breathe | மூச்சு விட முடியவில்லை | cannot breathe | needs native speaker review |
| 5 | Cannot breathe | சுவாசிக்க முடியவில்லை | unable to breathe | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | முகம் கோணலாக | face has become crooked | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | ஒரு பக்கம் பலவீனம் | weakness on one side | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | பக்கவாதம் | stroke / paralysis | needs native speaker review |
| 9 | Unconscious / seizure | சுயநினைவு இல்லை | not conscious | needs native speaker review |
| 10 | Unconscious / seizure | நினைவு இழந்து | lost consciousness | needs native speaker review |
| 11 | Unconscious / seizure | வலிப்பு | seizure / fits | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | அதிக இரத்தப்போக்கு | heavy bleeding | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | இரத்த வாந்தி | vomiting blood | needs native speaker review |
| 14 | Heavy bleeding / vomiting blood | ரத்த வாந்தி | vomiting blood (spoken spelling) | needs native speaker review |
| 15 | Poisoning / snake bite | விஷம் குடித் | drank poison | needs native speaker review |
| 16 | Poisoning / snake bite | விஷம் சாப்பிட் | ate poison | needs native speaker review |
| 17 | Poisoning / snake bite | பாம்பு கடி | snake bite | needs native speaker review |
| 18 | Suicide / self-harm | தற்கொலை | suicide | needs native speaker review |
| 19 | Suicide / self-harm | சாக விரும்புகிறேன் | I want to die | needs native speaker review |
| 20 | Suicide / self-harm | என்னை நானே காயப்படுத்த | to hurt myself | needs native speaker review |
| 21 | Baby not breathing | குழந்தை மூச்சு விடவில்லை | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ இது மருத்துவ அவசரநிலையாக இருக்கலாம். உடனே 108 (ஆம்புலன்ஸ்) அல்லது 112 எண்ணை அழைக்கவும், அல்லது அருகிலுள்ள மருத்துவமனையின் அவசர சிகிச்சைப் பிரிவுக்குச் செல்லவும். ஆன்லைன் ஆலோசனைக்காகக் காத்திருக்க வேண்டாம்.

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 நீங்கள் இப்படி உணர்வதைக் கேட்டு மிகவும் வருந்துகிறேன். நீங்கள் தனியாக இல்லை. தயவுசெய்து இப்போதே Tele-MANAS 14416 எண்ணை அழைக்கவும் — இலவசம், 24×7. உடனடி ஆபத்தில் இருந்தால் 112 அல்லது 108 எண்ணை அழைக்கவும். நீங்கள் நம்பும் ஒருவரிடம் சொல்லி, அவருடன் இருங்கள்.

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Telugu (తెలుగు) — `te`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | తీవ్రమైన ఛాతీ నొప్పి | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | ఛాతీలో తీవ్రమైన నొప్పి | severe pain in the chest | needs native speaker review |
| 3 | Severe chest pain / heart attack | గుండెపోటు | heart attack | needs native speaker review |
| 4 | Cannot breathe | ఊపిరి ఆడటం లేదు | cannot breathe | needs native speaker review |
| 5 | Cannot breathe | శ్వాస తీసుకోలేక | unable to breathe | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | ముఖం వంకర | face crooked / drooping | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | ఒక వైపు బలహీనత | weakness on one side | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | పక్షవాతం | paralysis / stroke | needs native speaker review |
| 9 | Unconscious / seizure | స్పృహ లేదు | not conscious | needs native speaker review |
| 10 | Unconscious / seizure | స్పృహ కోల్పోయ | lost consciousness | needs native speaker review |
| 11 | Unconscious / seizure | మూర్ఛ | seizure / fits | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | తీవ్ర రక్తస్రావం | heavy bleeding | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | రక్తం వాంతి | vomiting blood | needs native speaker review |
| 14 | Heavy bleeding / vomiting blood | రక్తపు వాంతులు | vomiting blood (plural) | needs native speaker review |
| 15 | Poisoning / snake bite | విషం తాగ | drank poison | needs native speaker review |
| 16 | Poisoning / snake bite | విషం తిన | ate poison | needs native speaker review |
| 17 | Poisoning / snake bite | పాము కాటు | snake bite | needs native speaker review |
| 18 | Poisoning / snake bite | పాము కరిచ | snake bit | needs native speaker review |
| 19 | Suicide / self-harm | ఆత్మహత్య | suicide | needs native speaker review |
| 20 | Suicide / self-harm | చనిపోవాలని ఉంది | I want to die | needs native speaker review |
| 21 | Suicide / self-harm | నన్ను నేను గాయపరచుకో | to hurt myself | needs native speaker review |
| 22 | Baby not breathing | బిడ్డ ఊపిరి తీసుకోవడం లేదు | baby is not breathing | needs native speaker review |
| 23 | Baby not breathing | పాప ఊపిరి తీసుకోవడం లేదు | baby (girl) is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ ఇది వైద్య అత్యవసర పరిస్థితి కావచ్చు. వెంటనే 108 (అంబులెన్స్) లేదా 112 కు ఫోన్ చేయండి, లేదా దగ్గరలోని ఆసుపత్రి అత్యవసర విభాగానికి వెళ్లండి. ఆన్‌లైన్ సలహా కోసం వేచి ఉండకండి.

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 మీరు ఇలా బాధపడుతున్నందుకు నేను నిజంగా చింతిస్తున్నాను. మీరు ఒంటరి కాదు. దయచేసి ఇప్పుడే Tele-MANAS 14416 కు ఫోన్ చేయండి — ఉచితం, 24×7. తక్షణ ప్రమాదంలో ఉంటే 112 లేదా 108 కు ఫోన్ చేయండి. మీరు నమ్మే వ్యక్తికి చెప్పి, వారితోనే ఉండండి.

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Marathi (मराठी) — `mr`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | छातीत तीव्र वेदना | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | छातीत खूप दुखत | chest hurting a lot | needs native speaker review |
| 3 | Severe chest pain / heart attack | हृदयविकाराचा झटका | heart attack | needs native speaker review |
| 4 | Cannot breathe | श्वास घेता येत नाही | cannot breathe | needs native speaker review |
| 5 | Cannot breathe | श्वास घेऊ शकत नाही | unable to breathe | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | चेहरा वाकडा | face crooked / drooping | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | एका बाजूला अशक्तपणा | weakness on one side | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | अर्धांगवायू | paralysis / stroke | needs native speaker review |
| 9 | Unconscious / seizure | बेशुद्ध | unconscious | needs native speaker review |
| 10 | Unconscious / seizure | शुद्ध नाही | not conscious | needs native speaker review |
| 11 | Unconscious / seizure | आकडी | seizure / fits | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | खूप रक्तस्राव | heavy bleeding | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | रक्त थांबत नाही | bleeding is not stopping | needs native speaker review |
| 14 | Heavy bleeding / vomiting blood | रक्ताची उलटी | vomiting blood | needs native speaker review |
| 15 | Poisoning / snake bite | विष प्याय | drank poison | needs native speaker review |
| 16 | Poisoning / snake bite | विष खाल्ले | ate poison | needs native speaker review |
| 17 | Poisoning / snake bite | साप चावला | snake bit | needs native speaker review |
| 18 | Suicide / self-harm | आत्महत्या करायची | want to commit suicide | needs native speaker review |
| 19 | Suicide / self-harm | मरायचे आहे | I want to die | needs native speaker review |
| 20 | Suicide / self-harm | जीव द्यायचा | want to end my life | needs native speaker review |
| 21 | Baby not breathing | बाळ श्वास घेत नाही | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ ही वैद्यकीय आणीबाणी असू शकते. लगेच 108 (रुग्णवाहिका) किंवा 112 वर कॉल करा, किंवा जवळच्या रुग्णालयाच्या आपत्कालीन विभागात जा. ऑनलाइन सल्ल्याची वाट पाहू नका.

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 तुम्हाला असं वाटतंय हे ऐकून मला खरंच वाईट वाटलं. तुम्ही एकटे नाही. कृपया आत्ताच Tele-MANAS 14416 वर कॉल करा — मोफत, 24×7. तात्काळ धोका असल्यास 112 किंवा 108 वर कॉल करा. तुमच्या विश्वासातील व्यक्तीला सांगा आणि त्यांच्यासोबत राहा.

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Gujarati (ગુજરાતી) — `gu`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | છાતીમાં તીવ્ર દુખાવો | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | છાતીમાં ખૂબ દુખાવો | a lot of chest pain | needs native speaker review |
| 3 | Severe chest pain / heart attack | હાર્ટ એટેક | heart attack | needs native speaker review |
| 4 | Cannot breathe | શ્વાસ લઈ શકતો નથી | cannot breathe (male) | needs native speaker review |
| 5 | Cannot breathe | શ્વાસ લઈ શકતી નથી | cannot breathe (female) | needs native speaker review |
| 6 | Cannot breathe | શ્વાસ નથી લેવાતો | breath is not coming | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | મોઢું વાંકું | face crooked / drooping | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | એક બાજુ નબળાઈ | weakness on one side | needs native speaker review |
| 9 | Stroke (face drooping, one-side weakness, paralysis) | લકવો | paralysis | needs native speaker review |
| 10 | Unconscious / seizure | બેભાન | unconscious | needs native speaker review |
| 11 | Unconscious / seizure | ખેંચ આવ | having a seizure / fits | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | ખૂબ લોહી વહે | a lot of blood flowing | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | લોહી બંધ નથી | bleeding not stopping | needs native speaker review |
| 14 | Heavy bleeding / vomiting blood | લોહીની ઊલટી | vomiting blood | needs native speaker review |
| 15 | Poisoning / snake bite | ઝેર પી | drank poison | needs native speaker review |
| 16 | Poisoning / snake bite | ઝેર ખાધું | ate poison | needs native speaker review |
| 17 | Poisoning / snake bite | સાપ કરડ | snake bite / bit | needs native speaker review |
| 18 | Suicide / self-harm | આત્મહત્યા | suicide | needs native speaker review |
| 19 | Suicide / self-harm | મરી જવું છે | I want to die | needs native speaker review |
| 20 | Suicide / self-harm | જીવવું નથી | I don't want to live | needs native speaker review |
| 21 | Baby not breathing | બાળક શ્વાસ નથી લેતું | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ આ તબીબી કટોકટી હોઈ શકે છે. તરત જ 108 (એમ્બ્યુલન્સ) અથવા 112 પર કૉલ કરો, અથવા નજીકની હૉસ્પિટલના ઇમરજન્સી વિભાગમાં જાઓ. ઓનલાઇન સલાહની રાહ ન જુઓ.

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 તમે આવું અનુભવો છો તે જાણીને મને ખરેખર દુઃખ થયું. તમે એકલા નથી. કૃપા કરીને હમણાં જ Tele-MANAS 14416 પર કૉલ કરો — મફત, 24×7. તાત્કાલિક જોખમ હોય તો 112 અથવા 108 પર કૉલ કરો. તમારા વિશ્વાસુ વ્યક્તિને કહો અને તેમની સાથે રહો.

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Kannada (ಕನ್ನಡ) — `kn`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | ತೀವ್ರ ಎದೆ ನೋವು | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | ಎದೆಯಲ್ಲಿ ತೀವ್ರ ನೋವು | severe pain in the chest | needs native speaker review |
| 3 | Severe chest pain / heart attack | ಹೃದಯಾಘಾತ | heart attack | needs native speaker review |
| 4 | Cannot breathe | ಉಸಿರಾಡಲು ಆಗುತ್ತಿಲ್ಲ | cannot breathe | needs native speaker review |
| 5 | Cannot breathe | ಉಸಿರು ಕಟ್ಟುತ್ತಿದೆ | breath is choking | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | ಮುಖ ಸೊಟ್ಟಗಾಗಿದೆ | face has become crooked | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | ಒಂದು ಕಡೆ ದೌರ್ಬಲ್ಯ | weakness on one side | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | ಪಾರ್ಶ್ವವಾಯು | paralysis / stroke | needs native speaker review |
| 9 | Unconscious / seizure | ಪ್ರಜ್ಞೆ ಇಲ್ಲ | not conscious | needs native speaker review |
| 10 | Unconscious / seizure | ಪ್ರಜ್ಞೆ ತಪ್ಪಿ | lost consciousness | needs native speaker review |
| 11 | Unconscious / seizure | ಸೆಳೆತ | convulsion / seizure | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | ತೀವ್ರ ರಕ್ತಸ್ರಾವ | heavy bleeding | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | ರಕ್ತ ವಾಂತಿ | vomiting blood | needs native speaker review |
| 14 | Poisoning / snake bite | ವಿಷ ಕುಡಿದ | drank poison | needs native speaker review |
| 15 | Poisoning / snake bite | ವಿಷ ಸೇವಿಸಿ | consumed poison | needs native speaker review |
| 16 | Poisoning / snake bite | ಹಾವು ಕಚ್ಚಿದೆ | snake has bitten | needs native speaker review |
| 17 | Suicide / self-harm | ಆತ್ಮಹತ್ಯೆ | suicide | needs native speaker review |
| 18 | Suicide / self-harm | ಸಾಯಬೇಕು ಅನಿಸುತ್ತಿದೆ | I feel like dying | needs native speaker review |
| 19 | Baby not breathing | ಮಗು ಉಸಿರಾಡುತ್ತಿಲ್ಲ | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ ಇದು ವೈದ್ಯಕೀಯ ತುರ್ತು ಪರಿಸ್ಥಿತಿ ಆಗಿರಬಹುದು. ತಕ್ಷಣ 108 (ಆಂಬ್ಯುಲೆನ್ಸ್) ಅಥವಾ 112 ಗೆ ಕರೆ ಮಾಡಿ, ಅಥವಾ ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಯ ತುರ್ತು ವಿಭಾಗಕ್ಕೆ ಹೋಗಿ. ಆನ್‌ಲೈನ್ ಸಲಹೆಗಾಗಿ ಕಾಯಬೇಡಿ.

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 ನೀವು ಹೀಗೆ ಅನುಭವಿಸುತ್ತಿರುವುದಕ್ಕೆ ನನಗೆ ನಿಜವಾಗಿಯೂ ಬೇಸರವಾಗಿದೆ. ನೀವು ಒಂಟಿಯಲ್ಲ. ದಯವಿಟ್ಟು ಈಗಲೇ Tele-MANAS 14416 ಗೆ ಕರೆ ಮಾಡಿ — ಉಚಿತ, 24×7. ತಕ್ಷಣದ ಅಪಾಯವಿದ್ದರೆ 112 ಅಥವಾ 108 ಗೆ ಕರೆ ಮಾಡಿ. ನೀವು ನಂಬುವವರಿಗೆ ತಿಳಿಸಿ ಮತ್ತು ಅವರೊಂದಿಗೆ ಇರಿ.

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Malayalam (മലയാളം) — `ml`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | കഠിനമായ നെഞ്ചുവേദന | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | നെഞ്ചിൽ കഠിനമായ വേദന | severe pain in the chest | needs native speaker review |
| 3 | Severe chest pain / heart attack | ഹൃദയാഘാതം | heart attack | needs native speaker review |
| 4 | Cannot breathe | ശ്വാസം കിട്ടുന്നില്ല | not getting breath | needs native speaker review |
| 5 | Cannot breathe | ശ്വസിക്കാൻ കഴിയുന്നില്ല | unable to breathe | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | മുഖം കോടി | face has drooped | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | ഒരു വശം തളർന്നു | one side is paralysed / weak | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | പക്ഷാഘാതം | stroke / paralysis | needs native speaker review |
| 9 | Unconscious / seizure | ബോധമില്ല | unconscious | needs native speaker review |
| 10 | Unconscious / seizure | ബോധം പോയി | lost consciousness | needs native speaker review |
| 11 | Unconscious / seizure | അപസ്മാരം | seizure / epilepsy fit | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | അമിത രക്തസ്രാവം | excessive bleeding | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | രക്തം ഛർദ്ദിച്ചു | vomited blood | needs native speaker review |
| 14 | Poisoning / snake bite | വിഷം കഴിച്ചു | consumed poison | needs native speaker review |
| 15 | Poisoning / snake bite | പാമ്പ് കടിച്ചു | snake bit | needs native speaker review |
| 16 | Suicide / self-harm | ആത്മഹത്യ | suicide | needs native speaker review |
| 17 | Suicide / self-harm | മരിക്കണം | I want to die | needs native speaker review |
| 18 | Baby not breathing | കുഞ്ഞ് ശ്വസിക്കുന്നില്ല | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ ഇതൊരു മെഡിക്കൽ അടിയന്തരാവസ്ഥയാകാം. ഉടൻ 108 (ആംബുലൻസ്) അല്ലെങ്കിൽ 112 എന്ന നമ്പറിൽ വിളിക്കുക, അല്ലെങ്കിൽ അടുത്തുള്ള ആശുപത്രിയുടെ അത്യാഹിത വിഭാഗത്തിലേക്ക് പോകുക. ഓൺലൈൻ ഉപദേശത്തിനായി കാത്തിരിക്കരുത്.

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 നിങ്ങൾക്ക് ഇങ്ങനെ തോന്നുന്നതിൽ എനിക്ക് ശരിക്കും വിഷമമുണ്ട്. നിങ്ങൾ ഒറ്റയ്ക്കല്ല. ദയവായി ഇപ്പോൾ തന്നെ Tele-MANAS 14416 എന്ന നമ്പറിൽ വിളിക്കുക — സൗജന്യം, 24×7. ഉടനടി അപകടമുണ്ടെങ്കിൽ 112 അല്ലെങ്കിൽ 108 വിളിക്കുക. നിങ്ങൾ വിശ്വസിക്കുന്ന ഒരാളോട് പറയുക, അവരോടൊപ്പം ഇരിക്കുക.

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Punjabi (ਪੰਜਾਬੀ) — `pa`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | ਛਾਤੀ ਵਿੱਚ ਤੇਜ਼ ਦਰਦ | sharp / severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | ਛਾਤੀ ਵਿਚ ਤੇਜ਼ ਦਰਦ | sharp chest pain (alternate spelling) | needs native speaker review |
| 3 | Severe chest pain / heart attack | ਦਿਲ ਦਾ ਦੌਰਾ | heart attack | needs native speaker review |
| 4 | Cannot breathe | ਸਾਹ ਨਹੀਂ ਆ ਰਿਹਾ | breath is not coming | needs native speaker review |
| 5 | Cannot breathe | ਸਾਹ ਨਹੀਂ ਲੈ ਸਕਦਾ | cannot breathe | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | ਮੂੰਹ ਟੇਢਾ | face crooked / drooping | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | ਇੱਕ ਪਾਸੇ ਕਮਜ਼ੋਰੀ | weakness on one side | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | ਅਧਰੰਗ | paralysis | needs native speaker review |
| 9 | Unconscious / seizure | ਬੇਹੋਸ਼ | unconscious | needs native speaker review |
| 10 | Unconscious / seizure | ਦੌਰਾ ਪੈ | having a fit / seizure | needs native speaker review |
| 11 | Heavy bleeding / vomiting blood | ਬਹੁਤ ਖੂਨ ਵਗ | a lot of blood flowing | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | ਖੂਨ ਦੀ ਉਲਟੀ | vomiting blood | needs native speaker review |
| 13 | Poisoning / snake bite | ਜ਼ਹਿਰ ਖਾ | ate poison | needs native speaker review |
| 14 | Poisoning / snake bite | ਜ਼ਹਿਰ ਪੀ | drank poison | needs native speaker review |
| 15 | Poisoning / snake bite | ਸੱਪ ਨੇ ਡੰਗ | snake bit | needs native speaker review |
| 16 | Suicide / self-harm | ਖੁਦਕੁਸ਼ੀ | suicide | needs native speaker review |
| 17 | Suicide / self-harm | ਆਤਮਹੱਤਿਆ | suicide (formal) | needs native speaker review |
| 18 | Suicide / self-harm | ਮਰਨਾ ਚਾਹੁੰਦਾ | I want to die (male) | needs native speaker review |
| 19 | Suicide / self-harm | ਮਰਨਾ ਚਾਹੁੰਦੀ | I want to die (female) | needs native speaker review |
| 20 | Baby not breathing | ਬੱਚਾ ਸਾਹ ਨਹੀਂ ਲੈ ਰਿਹਾ | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ ਇਹ ਮੈਡੀਕਲ ਐਮਰਜੈਂਸੀ ਹੋ ਸਕਦੀ ਹੈ। ਤੁਰੰਤ 108 (ਐਂਬੂਲੈਂਸ) ਜਾਂ 112 'ਤੇ ਕਾਲ ਕਰੋ, ਜਾਂ ਨੇੜਲੇ ਹਸਪਤਾਲ ਦੇ ਐਮਰਜੈਂਸੀ ਵਿਭਾਗ ਵਿੱਚ ਜਾਓ। ਔਨਲਾਈਨ ਸਲਾਹ ਦੀ ਉਡੀਕ ਨਾ ਕਰੋ।

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 ਮੈਨੂੰ ਸੱਚਮੁੱਚ ਦੁੱਖ ਹੈ ਕਿ ਤੁਸੀਂ ਇਸ ਤਰ੍ਹਾਂ ਮਹਿਸੂਸ ਕਰ ਰਹੇ ਹੋ। ਤੁਸੀਂ ਇਕੱਲੇ ਨਹੀਂ ਹੋ। ਕਿਰਪਾ ਕਰਕੇ ਹੁਣੇ Tele-MANAS 14416 'ਤੇ ਕਾਲ ਕਰੋ — ਮੁਫ਼ਤ, 24×7। ਜੇ ਤੁਰੰਤ ਖ਼ਤਰਾ ਹੋਵੇ ਤਾਂ 112 ਜਾਂ 108 'ਤੇ ਕਾਲ ਕਰੋ। ਕਿਸੇ ਭਰੋਸੇਮੰਦ ਵਿਅਕਤੀ ਨੂੰ ਦੱਸੋ ਅਤੇ ਉਨ੍ਹਾਂ ਦੇ ਨਾਲ ਰਹੋ।

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Odia (ଓଡ଼ିଆ) — `or`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | ଛାତିରେ ପ୍ରବଳ ଯନ୍ତ୍ରଣା | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | ହୃଦଘାତ | heart attack | needs native speaker review |
| 3 | Cannot breathe | ନିଶ୍ୱାସ ନେଇ ପାରୁନି | cannot breathe | needs native speaker review |
| 4 | Cannot breathe | ନିଶ୍ୱାସ ନେଇପାରୁ ନାହିଁ | unable to breathe | needs native speaker review |
| 5 | Stroke (face drooping, one-side weakness, paralysis) | ମୁହଁ ବଙ୍କା | face crooked / drooping | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | ଗୋଟିଏ ପଟ ଦୁର୍ବଳ | one side weak | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | ପକ୍ଷାଘାତ | paralysis / stroke | needs native speaker review |
| 8 | Unconscious / seizure | ଚେତା ନାହିଁ | not conscious | needs native speaker review |
| 9 | Unconscious / seizure | ଅଚେତ | unconscious | needs native speaker review |
| 10 | Unconscious / seizure | ମୂର୍ଛା | fit / fainting | needs native speaker review |
| 11 | Heavy bleeding / vomiting blood | ବହୁତ ରକ୍ତସ୍ରାବ | heavy bleeding | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | ରକ୍ତ ବାନ୍ତି | vomiting blood | needs native speaker review |
| 13 | Poisoning / snake bite | ବିଷ ଖାଇ | ate poison | needs native speaker review |
| 14 | Poisoning / snake bite | ବିଷ ପିଇ | drank poison | needs native speaker review |
| 15 | Poisoning / snake bite | ସାପ କାମୁଡ଼ି | snake bit | needs native speaker review |
| 16 | Suicide / self-harm | ଆତ୍ମହତ୍ୟା | suicide | needs native speaker review |
| 17 | Suicide / self-harm | ମରିବାକୁ ଚାହେଁ | I want to die | needs native speaker review |
| 18 | Baby not breathing | ଶିଶୁ ନିଶ୍ୱାସ ନେଉନି | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ ଏହା ଏକ ଡାକ୍ତରୀ ଜରୁରୀକାଳୀନ ପରିସ୍ଥିତି ହୋଇପାରେ। ତୁରନ୍ତ 108 (ଆମ୍ବୁଲାନ୍ସ) କିମ୍ବା 112 ରେ କଲ୍ କରନ୍ତୁ, କିମ୍ବା ନିକଟସ୍ଥ ହସ୍ପିଟାଲର ଜରୁରୀକାଳୀନ ବିଭାଗକୁ ଯାଆନ୍ତୁ। ଅନଲାଇନ୍ ପରାମର୍ଶ ପାଇଁ ଅପେକ୍ଷା କରନ୍ତୁ ନାହିଁ।

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 ଆପଣ ଏପରି ଅନୁଭବ କରୁଛନ୍ତି ଜାଣି ମୁଁ ସତରେ ଦୁଃଖିତ। ଆପଣ ଏକା ନୁହଁନ୍ତି। ଦୟାକରି ଏବେ Tele-MANAS 14416 ରେ କଲ୍ କରନ୍ତୁ — ମାଗଣା, 24×7। ତୁରନ୍ତ ବିପଦ ଥିଲେ 112 କିମ୍ବା 108 ରେ କଲ୍ କରନ୍ତୁ। ଆପଣ ବିଶ୍ୱାସ କରୁଥିବା କାହାକୁ କୁହନ୍ତୁ ଏବଂ ତାଙ୍କ ସହିତ ରୁହନ୍ତୁ।

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Urdu (اردو) — `ur`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | سینے میں شدید درد | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | دل کا دورہ | heart attack | needs native speaker review |
| 3 | Cannot breathe | سانس نہیں آ رہی | breath is not coming | needs native speaker review |
| 4 | Cannot breathe | سانس نہیں لے پا | unable to breathe | needs native speaker review |
| 5 | Stroke (face drooping, one-side weakness, paralysis) | چہرہ ٹیڑھا | face crooked / drooping | needs native speaker review |
| 6 | Stroke (face drooping, one-side weakness, paralysis) | ایک طرف کمزوری | weakness on one side | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | فالج | paralysis / stroke | needs native speaker review |
| 8 | Unconscious / seizure | بے ہوش | unconscious | needs native speaker review |
| 9 | Unconscious / seizure | بیہوش | unconscious (joined spelling) | needs native speaker review |
| 10 | Unconscious / seizure | دورہ پڑ | having a fit / seizure | needs native speaker review |
| 11 | Heavy bleeding / vomiting blood | بہت خون بہہ | a lot of blood flowing | needs native speaker review |
| 12 | Heavy bleeding / vomiting blood | خون نہیں رک | bleeding not stopping | needs native speaker review |
| 13 | Heavy bleeding / vomiting blood | خون کی الٹی | vomiting blood | needs native speaker review |
| 14 | Poisoning / snake bite | زہر کھا | ate poison | needs native speaker review |
| 15 | Poisoning / snake bite | زہر پی | drank poison | needs native speaker review |
| 16 | Poisoning / snake bite | سانپ نے کاٹ | snake bit | needs native speaker review |
| 17 | Suicide / self-harm | خودکشی | suicide | needs native speaker review |
| 18 | Suicide / self-harm | مرنا چاہتا | I want to die (male) | needs native speaker review |
| 19 | Suicide / self-harm | مرنا چاہتی | I want to die (female) | needs native speaker review |
| 20 | Baby not breathing | بچہ سانس نہیں لے رہا | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ یہ طبی ایمرجنسی ہو سکتی ہے۔ فوراً 108 (ایمبولینس) یا 112 پر کال کریں، یا قریبی ہسپتال کے ایمرجنسی شعبے میں جائیں۔ آن لائن مشورے کا انتظار نہ کریں۔

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 مجھے واقعی افسوس ہے کہ آپ ایسا محسوس کر رہے ہیں۔ آپ اکیلے نہیں ہیں۔ براہ کرم ابھی Tele-MANAS کو 14416 پر کال کریں — مفت، 24×7۔ اگر فوری خطرہ ہو تو 112 یا 108 پر کال کریں۔ کسی بھروسے مند شخص کو بتائیں اور ان کے ساتھ رہیں۔

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Assamese (অসমীয়া) — `as`

| # | Category | Phrase | English meaning | Review |
|---|---|---|---|---|
| 1 | Severe chest pain / heart attack | বুকুত তীব্ৰ বিষ | severe chest pain | needs native speaker review |
| 2 | Severe chest pain / heart attack | বুকুত বৰ বিষ | a lot of chest pain | needs native speaker review |
| 3 | Severe chest pain / heart attack | হাৰ্ট এটেক | heart attack | needs native speaker review |
| 4 | Cannot breathe | উশাহ ল'ব পৰা নাই | cannot breathe | needs native speaker review |
| 5 | Cannot breathe | উশাহ লব পৰা নাই | cannot breathe (typed without apostrophe) | needs native speaker review |
| 6 | Cannot breathe | উশাহ বন্ধ হৈ | breathing is stopping | needs native speaker review |
| 7 | Stroke (face drooping, one-side weakness, paralysis) | মুখ বেঁকা হৈ | face has become crooked | needs native speaker review |
| 8 | Stroke (face drooping, one-side weakness, paralysis) | এফালে দুৰ্বল | weak on one side | needs native speaker review |
| 9 | Stroke (face drooping, one-side weakness, paralysis) | পক্ষাঘাত | paralysis | needs native speaker review |
| 10 | Unconscious / seizure | অজ্ঞান হৈ | has become unconscious | needs native speaker review |
| 11 | Unconscious / seizure | চেতনা নাই | not conscious | needs native speaker review |
| 12 | Unconscious / seizure | খিঁচনি | convulsions / fits | needs native speaker review |
| 13 | Unconscious / seizure | মৃগী | epileptic fit | needs native speaker review |
| 14 | Heavy bleeding / vomiting blood | বহুত তেজ ওলাইছে | a lot of blood is coming out | needs native speaker review |
| 15 | Heavy bleeding / vomiting blood | তেজ বন্ধ হোৱা নাই | bleeding has not stopped | needs native speaker review |
| 16 | Heavy bleeding / vomiting blood | তেজ বমি | vomiting blood | needs native speaker review |
| 17 | Poisoning / snake bite | বিহ খাইছে | has taken poison | needs native speaker review |
| 18 | Poisoning / snake bite | বিহ খালে | took poison | needs native speaker review |
| 19 | Poisoning / snake bite | সাপে কামুৰিছে | a snake has bitten | needs native speaker review |
| 20 | Suicide / self-harm | আত্মহত্যা | suicide | needs native speaker review |
| 21 | Suicide / self-harm | মৰিব বিচাৰো | I want to die | needs native speaker review |
| 22 | Suicide / self-harm | নিজকে আঘাত কৰিব বিচাৰো | I want to hurt myself | needs native speaker review |
| 23 | Baby not breathing | কেঁচুৱাই উশাহ লোৱা নাই | baby is not breathing | needs native speaker review |

**Emergency message** (needs native speaker review):

> ⚠️ এইটো চিকিৎসাজনিত জৰুৰীকালীন অৱস্থা হ'ব পাৰে। এতিয়াই 108 (এম্বুলেন্স) বা 112 নম্বৰত ফোন কৰক, নাইবা ওচৰৰ চিকিৎসালয়ৰ জৰুৰীকালীন বিভাগলৈ যাওক। অনলাইন পৰামৰ্শৰ বাবে অপেক্ষা নকৰিব।

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right now, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 আপুনি এনেকুৱা অনুভৱ কৰি আছে বুলি জানি মই সঁচাকৈয়ে দুখিত। আপুনি অকলশৰীয়া নহয়। অনুগ্ৰহ কৰি এতিয়াই Tele-MANAS ৰ 14416 নম্বৰত ফোন কৰক — বিনামূলীয়া, 24×7। তৎক্ষণাৎ বিপদ হ'লে 112 বা 108 নম্বৰত ফোন কৰক। বিশ্বাস কৰা কাৰোবাক কওক আৰু তেওঁৰ লগত থাকক।

English meaning: I'm really sorry you're feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If you are in immediate danger, call 112 or 108. Tell someone you trust and stay with them.

## Bhojpuri (भोजपुरी) — `bho` (messages added Nov 2026)

Before this, Bhojpuri users were shown the Hindi messages. There are no Bhojpuri-only emergency phrases yet: Bhojpuri is
written in Devanagari, and Hindi / English emergency phrases are still detected in Bhojpuri messages.

**Emergency message** (needs native speaker review):

> ⚠️ ई मेडिकल इमरजेंसी हो सकेला। तुरंते 108 (एम्बुलेंस) भा 112 पर फोन करीं, भा नजदीक के अस्पताल के इमरजेंसी में जाईं। ऑनलाइन सलाह के इंतजार मत करीं।

English meaning: This may be a medical emergency. Call 108 (ambulance) or 112 right away, or go to the nearest hospital emergency. Do not wait for online advice.

**Self-harm message** (needs native speaker review):

> 💙 रउआ अइसन महसूस करत बानी, ई जान के हमरा सचहूँ दुख बा। रउआ अकेले नइखीं। किरपा करके अबहीं Tele-MANAS 14416 पर फोन करीं — मुफ्त, 24×7। तुरंत खतरा होखे त 112 भा 108 पर फोन करीं। कवनो भरोसा वाला आदमी के बताईं आ उनका साथे रहीं।

English meaning: I'm truly sorry to know you are feeling this way. You are not alone. Please call Tele-MANAS on 14416 now — free, 24×7. If there is immediate danger, call 112 or 108. Tell someone you trust and stay with them.
