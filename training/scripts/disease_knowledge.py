"""
SwasthyaSaaS — 30-disease knowledge base.

Each entry holds:
  * symptom profile ("core" = typical, "extra" = sometimes present) used to
    build knowledge-derived training sentences for diseases that are missing
    from the public datasets, and to augment the ones that exist;
  * mapping to labels in the public datasets (Kaggle Disease-Symptom, Symptom2Disease);
  * patient-facing educational info in English and Hindi.

Symptom profiles are summarised from public patient-education material
(WHO, CDC, NHS, MedlinePlus). They are for education and model bootstrapping
only and must be reviewed by a clinician before any real-world use.

Run:  python training/scripts/disease_knowledge.py   -> backend/knowledge/diseases.json
"""
import json
from pathlib import Path

D = []


def add(**kw):
    D.append(kw)


add(id="diabetes", name_en="Diabetes", name_hi="मधुमेह (डायबिटीज़)", specialist="Endocrinologist / General Physician",
    kaggle=["Diabetes "], s2d=["diabetes"],
    core=["excessive thirst", "frequent urination", "fatigue", "blurred vision", "increased hunger"],
    extra=["weight loss", "slow healing wounds", "tingling in hands and feet", "irregular sugar level", "itching"],
    desc_en="A long-term condition where blood sugar stays higher than normal because the body does not make or use insulin well.",
    desc_hi="एक लंबी अवधि की स्थिति जिसमें शरीर इंसुलिन ठीक से नहीं बना या इस्तेमाल नहीं कर पाता, जिससे ब्लड शुगर बढ़ा रहता है।",
    care_en=["Get fasting blood sugar and HbA1c tested", "Limit sugar, sweets and refined flour (maida)", "Walk 30 minutes daily", "Take prescribed medicines regularly"],
    care_hi=["फास्टिंग शुगर और HbA1c की जाँच कराएँ", "चीनी, मिठाई और मैदा कम करें", "रोज़ 30 मिनट टहलें", "डॉक्टर की दवा नियमित लें"],
    urgent_en=["Confusion or fainting", "Very high sugar with vomiting", "Fruity-smelling breath"],
    urgent_hi=["बेहोशी या भ्रम", "बहुत ज़्यादा शुगर के साथ उल्टी", "साँस से फल जैसी गंध"])

add(id="hypertension", name_en="Hypertension", name_hi="उच्च रक्तचाप (हाई BP)", specialist="General Physician / Cardiologist",
    kaggle=["Hypertension "], s2d=["Hypertension"],
    core=["headache", "dizziness", "chest discomfort", "blurred vision"],
    extra=["nosebleed", "fatigue", "shortness of breath", "pounding in neck", "loss of balance"],
    desc_en="Blood pressure that stays at or above 140/90 mmHg. It often has no symptoms but raises the risk of heart attack and stroke.",
    desc_hi="जब ब्लड प्रेशर लगातार 140/90 या उससे ऊपर रहता है। अक्सर लक्षण नहीं होते, पर हार्ट अटैक और स्ट्रोक का खतरा बढ़ता है।",
    care_en=["Check BP regularly and keep a log", "Reduce salt, pickles and papad", "Exercise and manage stress", "Avoid smoking and alcohol"],
    care_hi=["BP नियमित जाँचें और लिखें", "नमक, अचार, पापड़ कम करें", "व्यायाम करें, तनाव कम करें", "धूम्रपान और शराब से बचें"],
    urgent_en=["Severe sudden headache", "Chest pain", "Weakness on one side of body or slurred speech"],
    urgent_hi=["अचानक तेज़ सिरदर्द", "सीने में दर्द", "शरीर के एक तरफ कमज़ोरी या बोलने में दिक्कत"])

add(id="asthma", name_en="Asthma", name_hi="दमा (अस्थमा)", specialist="Pulmonologist",
    kaggle=["Bronchial Asthma"], s2d=["Bronchial Asthma"],
    core=["wheezing", "shortness of breath", "chest tightness", "cough at night"],
    extra=["cough with mucus", "breathlessness on exertion", "fatigue", "symptoms triggered by dust or cold air"],
    desc_en="A long-term condition where the airways swell and narrow, causing wheezing and breathlessness that comes in episodes.",
    desc_hi="एक लंबी बीमारी जिसमें साँस की नलियाँ सूजकर सिकुड़ जाती हैं, जिससे घरघराहट और साँस फूलती है।",
    care_en=["Keep your inhaler with you", "Avoid dust, smoke and known triggers", "Follow your asthma action plan", "Get a lung function test (spirometry)"],
    care_hi=["इनहेलर हमेशा साथ रखें", "धूल, धुआँ और ट्रिगर से बचें", "डॉक्टर की बताई योजना का पालन करें", "फेफड़ों की जाँच (स्पाइरोमेट्री) कराएँ"],
    urgent_en=["Lips or nails turning blue", "Cannot speak full sentences", "Inhaler not helping"],
    urgent_hi=["होंठ या नाखून नीले पड़ना", "पूरा वाक्य न बोल पाना", "इनहेलर से आराम न मिलना"])

add(id="arthritis", name_en="Arthritis", name_hi="गठिया (आर्थराइटिस)", specialist="Rheumatologist / Orthopedic",
    kaggle=["Arthritis", "Osteoarthristis"], s2d=["Arthritis"],
    core=["joint pain", "joint stiffness", "swelling of joints", "reduced range of motion"],
    extra=["morning stiffness", "knee pain", "pain while walking", "redness over joints", "fatigue"],
    desc_en="Inflammation or wear of the joints causing pain, stiffness and swelling. Osteoarthritis and rheumatoid arthritis are the common types.",
    desc_hi="जोड़ों में सूजन या घिसाव जिससे दर्द, अकड़न और सूजन होती है।",
    care_en=["Do gentle exercises and stretching", "Keep a healthy weight to reduce joint load", "Use warm compresses for stiffness", "See a doctor for blood tests and X-ray"],
    care_hi=["हल्का व्यायाम और स्ट्रेचिंग करें", "वज़न नियंत्रित रखें", "अकड़न में गर्म सिकाई करें", "खून की जाँच और एक्स-रे के लिए डॉक्टर से मिलें"],
    urgent_en=["Hot, red, very swollen joint with fever", "Sudden inability to use a joint"],
    urgent_hi=["बुखार के साथ गर्म, लाल, बहुत सूजा जोड़", "अचानक जोड़ का काम न करना"])

add(id="obesity", name_en="Obesity", name_hi="मोटापा", specialist="General Physician / Dietitian",
    kaggle=[], s2d=[],
    core=["weight gain", "excess body fat", "breathlessness on exertion", "fatigue"],
    extra=["snoring", "joint pain", "excessive sweating", "difficulty doing physical activity", "low confidence"],
    desc_en="Excess body fat (usually BMI 30 or above; 25+ is considered high risk for Indians) that increases the risk of diabetes, heart disease and joint problems.",
    desc_hi="शरीर में अतिरिक्त चर्बी (आमतौर पर BMI 30+, भारतीयों के लिए 25+ जोखिम भरा) जो डायबिटीज़, हृदय रोग और जोड़ों की समस्या का खतरा बढ़ाती है।",
    care_en=["Check your BMI and waist size", "Cut fried food, sugary drinks and late-night eating", "Aim for 150 minutes of activity per week", "Get sugar, thyroid and lipid tests"],
    care_hi=["BMI और कमर का नाप जाँचें", "तला खाना, मीठे पेय और देर रात खाना कम करें", "हफ़्ते में 150 मिनट व्यायाम करें", "शुगर, थायरॉइड और लिपिड जाँच कराएँ"],
    urgent_en=["Breathing pauses during sleep", "Chest pain on exertion"],
    urgent_hi=["सोते समय साँस रुकना", "मेहनत करने पर सीने में दर्द"])

add(id="pneumonia", name_en="Pneumonia", name_hi="निमोनिया", specialist="Pulmonologist / General Physician",
    kaggle=["Pneumonia"], s2d=["Pneumonia"],
    core=["high fever", "cough with phlegm", "shortness of breath", "chest pain while breathing", "chills"],
    extra=["fatigue", "fast breathing", "sweating", "rusty colored sputum", "loss of appetite"],
    desc_en="An infection that inflames the air sacs in one or both lungs, which may fill with fluid or pus.",
    desc_hi="फेफड़ों का संक्रमण जिसमें हवा की थैलियों में सूजन और पानी/मवाद भर जाता है।",
    care_en=["See a doctor soon — antibiotics may be needed", "Rest and drink plenty of fluids", "Get a chest X-ray if advised", "Check oxygen level with a pulse oximeter if available"],
    care_hi=["जल्द डॉक्टर को दिखाएँ — एंटीबायोटिक की ज़रूरत हो सकती है", "आराम करें और खूब पानी पिएँ", "सलाह हो तो छाती का एक्स-रे कराएँ", "हो सके तो ऑक्सीमीटर से ऑक्सीजन जाँचें"],
    urgent_en=["Oxygen below 94%", "Bluish lips", "Confusion or severe breathlessness"],
    urgent_hi=["ऑक्सीजन 94% से कम", "होंठ नीले", "भ्रम या बहुत ज़्यादा साँस फूलना"])

add(id="bronchitis", name_en="Bronchitis", name_hi="ब्रोंकाइटिस", specialist="Pulmonologist / General Physician",
    kaggle=[], s2d=[],
    core=["persistent cough", "cough with mucus", "chest discomfort", "mild fever"],
    extra=["wheezing", "sore throat", "fatigue", "shortness of breath", "body ache"],
    desc_en="Inflammation of the airways (bronchi), usually after a cold or flu, causing a cough that can last for weeks.",
    desc_hi="श्वास नलियों (ब्रोंकाई) में सूजन, अक्सर सर्दी-ज़ुकाम के बाद, जिससे खाँसी हफ़्तों तक रह सकती है।",
    care_en=["Rest and drink warm fluids", "Steam inhalation can ease mucus", "Avoid smoke and dust", "See a doctor if cough lasts over 3 weeks"],
    care_hi=["आराम करें और गुनगुना पानी पिएँ", "भाप लेने से बलगम में राहत मिलती है", "धुएँ और धूल से बचें", "3 हफ़्ते से ज़्यादा खाँसी हो तो डॉक्टर को दिखाएँ"],
    urgent_en=["Coughing blood", "High fever for more than 3 days", "Severe breathlessness"],
    urgent_hi=["खाँसी में खून", "3 दिन से ज़्यादा तेज़ बुखार", "बहुत ज़्यादा साँस फूलना"])

add(id="tuberculosis", name_en="Tuberculosis (TB)", name_hi="टीबी (क्षय रोग)", specialist="Pulmonologist / DOTS Centre",
    kaggle=["Tuberculosis"], s2d=[],
    core=["cough for more than two weeks", "blood in sputum", "night sweats", "weight loss", "evening fever"],
    extra=["loss of appetite", "fatigue", "chest pain", "breathlessness", "swollen lymph nodes"],
    desc_en="A bacterial infection that mainly affects the lungs. It is curable with a full course of medicines, available free under India's national TB programme.",
    desc_hi="एक बैक्टीरियल संक्रमण जो मुख्यतः फेफड़ों को प्रभावित करता है। पूरा कोर्स लेने पर ठीक हो जाता है; सरकारी केंद्रों पर इलाज मुफ़्त है।",
    care_en=["Get a sputum test and chest X-ray", "Free testing and treatment at government DOTS centres", "Never stop TB medicines midway", "Cover your mouth while coughing"],
    care_hi=["बलगम की जाँच और छाती का एक्स-रे कराएँ", "सरकारी DOTS केंद्र पर जाँच और इलाज मुफ़्त", "टीबी की दवा बीच में कभी न छोड़ें", "खाँसते समय मुँह ढकें"],
    urgent_en=["Coughing large amounts of blood", "Severe breathlessness"],
    urgent_hi=["खाँसी में बहुत ज़्यादा खून", "बहुत ज़्यादा साँस फूलना"])

add(id="common_cold", name_en="Common Cold", name_hi="सामान्य सर्दी-ज़ुकाम", specialist="General Physician",
    kaggle=["Common Cold"], s2d=["Common Cold"],
    core=["runny nose", "sneezing", "sore throat", "nasal congestion"],
    extra=["mild cough", "mild fever", "headache", "watery eyes", "mild body ache"],
    desc_en="A mild viral infection of the nose and throat that usually gets better on its own in 7–10 days.",
    desc_hi="नाक और गले का हल्का वायरल संक्रमण जो आमतौर पर 7–10 दिन में अपने आप ठीक हो जाता है।",
    care_en=["Rest and drink warm fluids", "Steam inhalation and salt-water gargles", "Honey with warm water can soothe the throat (not for babies under 1)", "Antibiotics do not help a cold"],
    care_hi=["आराम करें और गर्म तरल लें", "भाप लें और नमक के पानी से गरारे करें", "गुनगुने पानी में शहद से गले को आराम (1 साल से छोटे बच्चों को नहीं)", "सर्दी में एंटीबायोटिक काम नहीं करती"],
    urgent_en=["Fever above 102°F for more than 3 days", "Difficulty breathing"],
    urgent_hi=["3 दिन से ज़्यादा 102°F से ऊपर बुखार", "साँस लेने में कठिनाई"])

add(id="influenza", name_en="Influenza (Flu)", name_hi="इन्फ्लुएंज़ा (फ्लू)", specialist="General Physician",
    kaggle=[], s2d=[],
    core=["sudden high fever", "body ache", "chills", "fatigue", "dry cough"],
    extra=["headache", "sore throat", "runny nose", "weakness", "loss of appetite"],
    desc_en="A contagious viral infection that comes on suddenly with fever and body aches; usually lasts about a week.",
    desc_hi="एक संक्रामक वायरल बीमारी जो अचानक बुखार और बदन दर्द के साथ शुरू होती है; आमतौर पर एक हफ़्ते तक रहती है।",
    care_en=["Rest at home and avoid spreading it", "Drink fluids; paracetamol can reduce fever as per label", "Yearly flu vaccine helps prevent it", "See a doctor if you are elderly, pregnant or have chronic illness"],
    care_hi=["घर पर आराम करें, दूसरों में न फैलाएँ", "खूब पानी पिएँ; बुखार में लेबल के अनुसार पैरासिटामोल", "हर साल फ्लू का टीका बचाव करता है", "बुज़ुर्ग, गर्भवती या पुरानी बीमारी वाले डॉक्टर को दिखाएँ"],
    urgent_en=["Breathing difficulty", "Persistent chest pain", "Confusion or seizures"],
    urgent_hi=["साँस लेने में दिक्कत", "लगातार सीने में दर्द", "भ्रम या दौरे"])

add(id="gastroenteritis", name_en="Gastroenteritis", name_hi="आंत्रशोथ (पेट का संक्रमण)", specialist="General Physician / Gastroenterologist",
    kaggle=["Gastroenteritis"], s2d=[],
    core=["diarrhoea", "vomiting", "stomach cramps", "nausea"],
    extra=["dehydration", "mild fever", "sunken eyes", "loss of appetite", "weakness"],
    desc_en="An infection of the stomach and intestines, often from contaminated food or water, causing diarrhoea and vomiting.",
    desc_hi="दूषित खाने या पानी से पेट और आँतों का संक्रमण, जिससे दस्त और उल्टी होती है।",
    care_en=["Drink ORS frequently in small sips", "Eat light food like khichdi, curd rice, banana", "Wash hands and drink clean water", "Zinc is recommended for children with diarrhoea"],
    care_hi=["थोड़ा-थोड़ा करके बार-बार ORS पिएँ", "हल्का खाना जैसे खिचड़ी, दही-चावल, केला लें", "हाथ धोएँ और साफ़ पानी पिएँ", "दस्त वाले बच्चों को ज़िंक दिया जाता है"],
    urgent_en=["No urine for 8+ hours", "Blood in stool", "Very drowsy child or sunken eyes"],
    urgent_hi=["8+ घंटे पेशाब न आना", "मल में खून", "बच्चा बहुत सुस्त या आँखें धँसी"])

add(id="malaria", name_en="Malaria", name_hi="मलेरिया", specialist="General Physician",
    kaggle=["Malaria"], s2d=["Malaria"],
    core=["high fever", "chills", "shivering", "sweating", "headache"],
    extra=["vomiting", "nausea", "muscle pain", "fever that comes and goes", "fatigue"],
    desc_en="A mosquito-borne parasitic infection causing cycles of fever with chills and sweating.",
    desc_hi="मच्छर से फैलने वाला परजीवी संक्रमण जिसमें ठंड लगकर बुखार और पसीना बार-बार आता है।",
    care_en=["Get a malaria blood test (RDT or smear) quickly", "Take the full course of prescribed anti-malarials", "Use mosquito nets and repellents", "Remove standing water near home"],
    care_hi=["जल्दी मलेरिया की खून जाँच (RDT/स्मीयर) कराएँ", "डॉक्टर की दवा का पूरा कोर्स लें", "मच्छरदानी और रिपेलेंट इस्तेमाल करें", "घर के आसपास जमा पानी हटाएँ"],
    urgent_en=["Confusion or seizures", "Yellow eyes with dark urine", "Severe weakness or unable to eat"],
    urgent_hi=["भ्रम या दौरे", "आँखें पीली और पेशाब गहरा", "बहुत कमज़ोरी या खाना न खा पाना"])

add(id="dengue", name_en="Dengue", name_hi="डेंगू", specialist="General Physician",
    kaggle=["Dengue"], s2d=["Dengue"],
    core=["high fever", "severe headache", "pain behind the eyes", "joint pain", "muscle pain"],
    extra=["skin rash", "nausea", "vomiting", "fatigue", "low platelet count", "mild bleeding from gums"],
    desc_en="A viral infection spread by Aedes mosquitoes (which bite in the daytime), causing high fever and severe body pain.",
    desc_hi="दिन में काटने वाले एडीज़ मच्छर से फैलने वाला वायरल संक्रमण, जिसमें तेज़ बुखार और बहुत बदन दर्द होता है।",
    care_en=["Get NS1 / dengue tests and platelet count", "Drink plenty of fluids (ORS, coconut water)", "Use paracetamol for fever; avoid ibuprofen and aspirin", "Prevent mosquito breeding in coolers and pots"],
    care_hi=["NS1/डेंगू जाँच और प्लेटलेट काउंट कराएँ", "खूब तरल लें (ORS, नारियल पानी)", "बुखार में पैरासिटामोल; आइबुप्रोफेन और एस्पिरिन न लें", "कूलर और गमलों में मच्छर न पनपने दें"],
    urgent_en=["Bleeding from gums or nose", "Severe stomach pain or repeated vomiting", "Extreme weakness or cold clammy skin"],
    urgent_hi=["मसूड़ों या नाक से खून", "तेज़ पेट दर्द या बार-बार उल्टी", "बहुत कमज़ोरी या ठंडी चिपचिपी त्वचा"])

add(id="typhoid", name_en="Typhoid", name_hi="टाइफाइड (मोतीझरा)", specialist="General Physician",
    kaggle=["Typhoid"], s2d=["Typhoid"],
    core=["prolonged fever", "stomach pain", "weakness", "headache", "loss of appetite"],
    extra=["constipation", "diarrhoea", "fever rising step by step", "vomiting", "rose spots on skin"],
    desc_en="A bacterial infection spread through contaminated food and water, causing a fever that rises gradually over days.",
    desc_hi="दूषित खाने-पानी से फैलने वाला बैक्टीरियल संक्रमण, जिसमें बुखार धीरे-धीरे कई दिनों में बढ़ता है।",
    care_en=["See a doctor for a blood culture / Typhidot test", "Complete the full antibiotic course", "Drink boiled or purified water", "Eat freshly cooked food"],
    care_hi=["ब्लड कल्चर/टाइफिडॉट जाँच के लिए डॉक्टर से मिलें", "एंटीबायोटिक का पूरा कोर्स करें", "उबला या साफ़ पानी पिएँ", "ताज़ा पका खाना खाएँ"],
    urgent_en=["Severe abdominal pain", "Blood in stool", "Confusion"],
    urgent_hi=["तेज़ पेट दर्द", "मल में खून", "भ्रम"])

add(id="covid19", name_en="COVID-19", name_hi="कोविड-19", specialist="General Physician",
    kaggle=[], s2d=[],
    core=["fever", "dry cough", "loss of smell", "loss of taste", "fatigue"],
    extra=["sore throat", "body ache", "shortness of breath", "headache", "diarrhoea"],
    desc_en="A respiratory illness caused by the SARS-CoV-2 virus. Most cases are mild, but it can be serious in older people and those with chronic illness.",
    desc_hi="SARS-CoV-2 वायरस से होने वाली साँस की बीमारी। अधिकतर हल्की होती है, पर बुज़ुर्गों और पुरानी बीमारी वालों में गंभीर हो सकती है।",
    care_en=["Get tested (RT-PCR or rapid antigen)", "Isolate and wear a mask around others", "Monitor oxygen with a pulse oximeter", "Rest and stay hydrated"],
    care_hi=["जाँच कराएँ (RT-PCR या रैपिड एंटीजन)", "अलग रहें और दूसरों के पास मास्क पहनें", "ऑक्सीमीटर से ऑक्सीजन देखते रहें", "आराम करें और पानी पीते रहें"],
    urgent_en=["Oxygen below 94%", "Persistent chest pain or pressure", "Bluish lips or confusion"],
    urgent_hi=["ऑक्सीजन 94% से कम", "लगातार सीने में दर्द या दबाव", "होंठ नीले या भ्रम"])

add(id="hepatitis", name_en="Hepatitis", name_hi="हेपेटाइटिस (पीलिया/लिवर सूजन)", specialist="Gastroenterologist / Hepatologist",
    kaggle=["hepatitis A", "Hepatitis B", "Hepatitis C", "Hepatitis D", "Hepatitis E", "Alcoholic hepatitis", "Jaundice", "Chronic cholestasis"], s2d=["Jaundice"],
    core=["yellowing of eyes", "yellowish skin", "dark urine", "fatigue", "loss of appetite"],
    extra=["nausea", "abdominal pain on right side", "pale stool", "itching", "mild fever", "vomiting"],
    desc_en="Inflammation of the liver, most often due to viruses (A, B, C, D, E) or alcohol. Jaundice (yellow eyes/skin) is a common sign.",
    desc_hi="लिवर में सूजन, अक्सर वायरस (A, B, C, D, E) या शराब के कारण। आँखें/त्वचा पीली होना (पीलिया) आम लक्षण है।",
    care_en=["Get liver function tests (LFT) and hepatitis markers", "Avoid alcohol completely", "Do not take unnecessary medicines or herbal mixtures", "Drink clean, boiled water; hepatitis B vaccine prevents B"],
    care_hi=["लिवर फंक्शन टेस्ट (LFT) और हेपेटाइटिस मार्कर जाँच कराएँ", "शराब पूरी तरह बंद करें", "बिना ज़रूरत दवा या जड़ी-बूटी न लें", "साफ़ उबला पानी पिएँ; हेपेटाइटिस B का टीका बचाव करता है"],
    urgent_en=["Confusion or excessive sleepiness", "Vomiting blood", "Swollen abdomen"],
    urgent_hi=["भ्रम या बहुत ज़्यादा नींद", "खून की उल्टी", "पेट फूलना"])

add(id="gastritis", name_en="Gastritis", name_hi="गैस्ट्राइटिस (पेट की सूजन)", specialist="Gastroenterologist / General Physician",
    kaggle=[], s2d=[],
    core=["upper abdominal pain", "burning in stomach", "nausea", "bloating"],
    extra=["indigestion", "loss of appetite", "feeling full quickly", "vomiting", "belching"],
    desc_en="Inflammation of the stomach lining, often due to H. pylori infection, painkillers (NSAIDs), alcohol or spicy food.",
    desc_hi="पेट की अंदरूनी परत में सूजन, अक्सर H. pylori संक्रमण, दर्द-निवारक दवाओं, शराब या तीखे खाने से।",
    care_en=["Eat small, regular meals; avoid long gaps", "Reduce spicy, oily food, tea/coffee and alcohol", "Avoid painkillers like ibuprofen without advice", "See a doctor if it lasts more than 2 weeks"],
    care_hi=["थोड़ा-थोड़ा नियमित खाएँ, लंबा अंतराल न रखें", "तीखा, तला, चाय/कॉफ़ी और शराब कम करें", "बिना सलाह आइबुप्रोफेन जैसी दर्द की दवा न लें", "2 हफ़्ते से ज़्यादा हो तो डॉक्टर को दिखाएँ"],
    urgent_en=["Vomiting blood or coffee-ground material", "Black tarry stools"],
    urgent_hi=["खून या कॉफ़ी जैसी उल्टी", "काला चिपचिपा मल"])

add(id="gerd", name_en="GERD (Acid Reflux)", name_hi="GERD (एसिडिटी / एसिड रिफ्लक्स)", specialist="Gastroenterologist",
    kaggle=["GERD"], s2d=["gastroesophageal reflux disease"],
    core=["heartburn", "acidity", "sour taste in mouth", "chest burning after meals"],
    extra=["regurgitation of food", "difficulty swallowing", "chronic cough", "belching", "symptoms worse when lying down"],
    desc_en="Stomach acid repeatedly flows back into the food pipe, causing heartburn and a sour taste.",
    desc_hi="पेट का एसिड बार-बार खाने की नली में वापस आता है, जिससे सीने में जलन और खट्टा स्वाद होता है।",
    care_en=["Do not lie down for 2–3 hours after meals", "Raise the head end of your bed", "Avoid heavy, spicy, late-night meals", "Reduce weight, tea/coffee and smoking"],
    care_hi=["खाने के बाद 2–3 घंटे न लेटें", "बिस्तर का सिरहाना ऊँचा करें", "भारी, तीखा और देर रात खाना न खाएँ", "वज़न, चाय/कॉफ़ी और धूम्रपान कम करें"],
    urgent_en=["Chest pain spreading to arm or jaw (rule out heart attack)", "Difficulty swallowing with weight loss"],
    urgent_hi=["हाथ या जबड़े तक फैलता सीने का दर्द (हार्ट अटैक की जाँच ज़रूरी)", "निगलने में दिक्कत के साथ वज़न घटना"])

add(id="peptic_ulcer", name_en="Peptic Ulcer", name_hi="पेप्टिक अल्सर (पेट का छाला)", specialist="Gastroenterologist",
    kaggle=["Peptic ulcer diseae"], s2d=["peptic ulcer disease"],
    core=["burning stomach pain", "pain on empty stomach", "indigestion", "bloating"],
    extra=["nausea", "vomiting", "loss of appetite", "weight loss", "pain relieved by eating"],
    desc_en="Sores in the lining of the stomach or small intestine, commonly caused by H. pylori bacteria or long-term painkiller use.",
    desc_hi="पेट या छोटी आँत की परत में घाव, आमतौर पर H. pylori बैक्टीरिया या लंबे समय तक दर्द की दवा लेने से।",
    care_en=["See a doctor for H. pylori testing", "Avoid NSAID painkillers, alcohol and smoking", "Eat regular meals", "Complete the prescribed treatment course"],
    care_hi=["H. pylori जाँच के लिए डॉक्टर से मिलें", "दर्द की दवा (NSAID), शराब और धूम्रपान से बचें", "समय पर खाना खाएँ", "डॉक्टर का पूरा कोर्स करें"],
    urgent_en=["Vomiting blood", "Black stools", "Sudden severe stomach pain"],
    urgent_hi=["खून की उल्टी", "काला मल", "अचानक बहुत तेज़ पेट दर्द"])

add(id="acne", name_en="Acne", name_hi="मुहाँसे (एक्ने)", specialist="Dermatologist",
    kaggle=["Acne"], s2d=["Acne"],
    core=["pimples on face", "blackheads", "whiteheads", "oily skin"],
    extra=["pus filled pimples", "scarring", "pimples on back and chest", "red bumps on skin"],
    desc_en="A common skin condition where hair follicles get clogged with oil and dead skin, causing pimples.",
    desc_hi="त्वचा के रोमछिद्र तेल और मृत त्वचा से बंद होने पर होने वाले मुहाँसे।",
    care_en=["Wash face twice daily with a mild cleanser", "Do not squeeze or pick pimples", "Use non-oily (non-comedogenic) products", "See a dermatologist for painful or scarring acne"],
    care_hi=["दिन में दो बार हल्के क्लींज़र से चेहरा धोएँ", "मुहाँसे न दबाएँ, न फोड़ें", "तेल-रहित उत्पाद इस्तेमाल करें", "दर्द या दाग वाले मुहाँसों के लिए त्वचा विशेषज्ञ को दिखाएँ"],
    urgent_en=["Sudden severe swelling of face", "Large painful nodules with fever"],
    urgent_hi=["चेहरे पर अचानक बहुत सूजन", "बुखार के साथ बड़ी दर्दनाक गाँठें"])

add(id="eczema", name_en="Eczema", name_hi="एक्ज़िमा", specialist="Dermatologist",
    kaggle=[], s2d=[],
    core=["dry skin", "intense itching", "red itchy patches", "rough skin"],
    extra=["skin cracking", "oozing skin", "itching worse at night", "thickened skin", "patches in skin folds"],
    desc_en="A long-term condition (atopic dermatitis) that makes skin dry, red and very itchy; it often runs in families with asthma or allergies.",
    desc_hi="एक लंबी त्वचा की स्थिति जिसमें त्वचा सूखी, लाल और बहुत खुजलीदार होती है; अक्सर अस्थमा या एलर्जी वाले परिवारों में।",
    care_en=["Moisturise skin several times a day", "Use mild, fragrance-free soap", "Avoid hot showers and scratchy fabrics", "Consult a dermatologist for flare-ups"],
    care_hi=["दिन में कई बार मॉइस्चराइज़र लगाएँ", "हल्का, खुशबू-रहित साबुन इस्तेमाल करें", "बहुत गर्म पानी और खुरदुरे कपड़ों से बचें", "बढ़ने पर त्वचा विशेषज्ञ से मिलें"],
    urgent_en=["Skin infected with pus and fever", "Widespread painful blisters"],
    urgent_hi=["मवाद और बुखार के साथ संक्रमित त्वचा", "पूरे शरीर पर दर्दनाक फफोले"])

add(id="migraine", name_en="Migraine", name_hi="माइग्रेन (आधासीसी)", specialist="Neurologist",
    kaggle=["Migraine"], s2d=["Migraine"],
    core=["throbbing headache on one side", "sensitivity to light", "nausea", "sensitivity to sound"],
    extra=["visual disturbances", "vomiting", "dizziness", "headache lasting hours", "blurred vision"],
    desc_en="Repeated attacks of moderate to severe throbbing headache, often on one side, with nausea and sensitivity to light.",
    desc_hi="बार-बार होने वाला तेज़, धड़कता सिरदर्द, अक्सर एक तरफ, साथ में मतली और रोशनी से परेशानी।",
    care_en=["Rest in a dark, quiet room during an attack", "Keep a headache diary to find triggers", "Sleep and eat on time; drink water", "See a neurologist if attacks are frequent"],
    care_hi=["दौरे के समय अंधेरे, शांत कमरे में आराम करें", "ट्रिगर पहचानने के लिए डायरी रखें", "समय पर सोएँ, खाएँ और पानी पिएँ", "बार-बार हो तो न्यूरोलॉजिस्ट को दिखाएँ"],
    urgent_en=["Worst headache of your life, sudden onset", "Headache with weakness, confusion or fever and stiff neck"],
    urgent_hi=["अचानक ज़िंदगी का सबसे तेज़ सिरदर्द", "कमज़ोरी, भ्रम या बुखार और गर्दन अकड़न के साथ सिरदर्द"])

add(id="heart_disease", name_en="Heart Disease", name_hi="हृदय रोग", specialist="Cardiologist",
    kaggle=["Heart attack"], s2d=[],
    core=["chest pain", "chest pressure", "shortness of breath", "sweating", "pain spreading to left arm"],
    extra=["fatigue", "palpitations", "dizziness", "nausea", "swelling in legs", "jaw pain"],
    desc_en="Conditions affecting the heart, most commonly blocked heart arteries (coronary artery disease), which can lead to heart attack.",
    desc_hi="हृदय से जुड़ी बीमारियाँ, सबसे आम दिल की नसों में रुकावट, जिससे हार्ट अटैक हो सकता है।",
    care_en=["Chest pain with sweating needs emergency care — call 108/112", "Control BP, sugar and cholesterol", "Stop smoking", "Get an ECG and see a cardiologist"],
    care_hi=["पसीने के साथ सीने में दर्द आपातकाल है — 108/112 पर कॉल करें", "BP, शुगर और कोलेस्ट्रॉल नियंत्रित रखें", "धूम्रपान बंद करें", "ECG कराएँ और हृदय रोग विशेषज्ञ से मिलें"],
    urgent_en=["Chest pain lasting more than a few minutes", "Pain spreading to arm, jaw or back with sweating", "Fainting"],
    urgent_hi=["कुछ मिनटों से ज़्यादा सीने में दर्द", "पसीने के साथ हाथ, जबड़े या पीठ तक दर्द", "बेहोशी"])

add(id="kidney_disease", name_en="Kidney Disease", name_hi="गुर्दे (किडनी) की बीमारी", specialist="Nephrologist",
    kaggle=[], s2d=[],
    core=["swelling in feet and ankles", "puffiness around eyes", "reduced urine output", "fatigue"],
    extra=["foamy urine", "nausea", "loss of appetite", "itching", "shortness of breath", "high blood pressure"],
    desc_en="Gradual loss of kidney function. Diabetes and high blood pressure are the most common causes; early stages often have no symptoms.",
    desc_hi="किडनी की कार्यक्षमता का धीरे-धीरे घटना। डायबिटीज़ और हाई BP सबसे आम कारण हैं; शुरुआत में अक्सर लक्षण नहीं होते।",
    care_en=["Get serum creatinine, eGFR and urine tests", "Control blood sugar and BP", "Avoid regular painkillers without advice", "Limit salt; follow fluid advice from your doctor"],
    care_hi=["सीरम क्रिएटिनिन, eGFR और पेशाब की जाँच कराएँ", "शुगर और BP नियंत्रित रखें", "बिना सलाह नियमित दर्द की दवा न लें", "नमक कम करें; पानी डॉक्टर की सलाह अनुसार लें"],
    urgent_en=["Very little or no urine", "Breathlessness with swelling", "Confusion"],
    urgent_hi=["बहुत कम या बिल्कुल पेशाब न आना", "सूजन के साथ साँस फूलना", "भ्रम"])

add(id="uti", name_en="Urinary Tract Infection (UTI)", name_hi="मूत्र मार्ग संक्रमण (UTI)", specialist="General Physician / Urologist",
    kaggle=["Urinary tract infection"], s2d=["urinary tract infection"],
    core=["burning urination", "frequent urge to urinate", "lower abdominal pain", "cloudy urine"],
    extra=["foul smelling urine", "blood in urine", "mild fever", "back pain"],
    desc_en="A bacterial infection of the bladder or urinary tract, more common in women.",
    desc_hi="मूत्राशय या मूत्र मार्ग का बैक्टीरियल संक्रमण, महिलाओं में ज़्यादा आम।",
    care_en=["Drink plenty of water", "Get a urine routine and culture test", "Do not hold urine for long", "Take antibiotics only as prescribed and complete the course"],
    care_hi=["खूब पानी पिएँ", "पेशाब की रूटीन और कल्चर जाँच कराएँ", "पेशाब देर तक न रोकें", "एंटीबायोटिक केवल डॉक्टर की सलाह से और पूरा कोर्स लें"],
    urgent_en=["High fever with back/flank pain", "Vomiting", "UTI during pregnancy"],
    urgent_hi=["तेज़ बुखार के साथ कमर/बगल में दर्द", "उल्टी", "गर्भावस्था में UTI"])

add(id="psoriasis", name_en="Psoriasis", name_hi="सोरायसिस", specialist="Dermatologist",
    kaggle=["Psoriasis"], s2d=["Psoriasis"],
    core=["red scaly patches", "silvery scales on skin", "skin peeling", "itching"],
    extra=["dry cracked skin", "nail pitting", "joint pain", "patches on elbows knees and scalp"],
    desc_en="A long-term immune-related skin condition causing thick, red patches covered with silvery scales.",
    desc_hi="प्रतिरक्षा से जुड़ी लंबी त्वचा की बीमारी जिसमें मोटे, लाल चकत्ते और चाँदी जैसी पपड़ी होती है।",
    care_en=["Moisturise regularly", "Avoid scratching and skin injury", "Manage stress; avoid smoking and alcohol", "See a dermatologist — effective treatments exist"],
    care_hi=["नियमित मॉइस्चराइज़र लगाएँ", "खुजलाने और चोट से बचें", "तनाव कम करें; धूम्रपान और शराब से बचें", "त्वचा विशेषज्ञ से मिलें — असरदार इलाज उपलब्ध है"],
    urgent_en=["Red skin covering most of the body", "Fever with widespread pus-filled bumps"],
    urgent_hi=["लगभग पूरे शरीर पर लाल त्वचा", "बुखार के साथ पूरे शरीर पर मवाद वाले दाने"])

add(id="dermatitis", name_en="Dermatitis (Contact / Allergic)", name_hi="डर्मेटाइटिस (त्वचा की एलर्जी)", specialist="Dermatologist",
    kaggle=["Drug Reaction", "Allergy"], s2d=["drug reaction", "allergy"],
    core=["itchy skin rash", "red skin", "skin irritation after contact", "burning sensation on skin"],
    extra=["blisters", "swelling of skin", "dry patches", "rash after new soap or cosmetic", "hives"],
    desc_en="Skin inflammation caused by contact with an irritant or allergen (soap, metal, cosmetics, plants, medicines).",
    desc_hi="किसी जलन पैदा करने वाली या एलर्जी वाली चीज़ (साबुन, धातु, कॉस्मेटिक, पौधे, दवा) के संपर्क से त्वचा में सूजन।",
    care_en=["Identify and stop the trigger product", "Wash the area with plain water", "Use a soothing moisturiser or calamine", "If it started after a new medicine, tell your doctor"],
    care_hi=["ट्रिगर करने वाली चीज़ पहचानें और बंद करें", "जगह को सादे पानी से धोएँ", "आराम देने वाला मॉइस्चराइज़र या कैलामाइन लगाएँ", "नई दवा के बाद शुरू हुआ हो तो डॉक्टर को बताएँ"],
    urgent_en=["Swelling of lips, face or throat", "Difficulty breathing", "Peeling skin with fever after a medicine"],
    urgent_hi=["होंठ, चेहरे या गले में सूजन", "साँस लेने में दिक्कत", "दवा के बाद बुखार के साथ त्वचा छिलना"])

add(id="fungal_infection", name_en="Fungal Infection", name_hi="फंगल संक्रमण (दाद/खाज)", specialist="Dermatologist",
    kaggle=["Fungal infection"], s2d=["Fungal infection"],
    core=["itching", "ring shaped rash", "red itchy patch", "skin rash in folds"],
    extra=["scaling skin", "discoloured patches", "itching worse with sweat", "nail thickening", "nodal skin eruptions"],
    desc_en="Skin infections caused by fungi, such as ringworm (daad), common in hot and humid weather.",
    desc_hi="फफूंद से होने वाला त्वचा संक्रमण, जैसे दाद, गर्म और नम मौसम में आम।",
    care_en=["Keep the area clean and dry", "Wear loose cotton clothes; do not share towels", "Use antifungal cream for the full advised duration", "Avoid steroid creams unless prescribed"],
    care_hi=["जगह को साफ़ और सूखा रखें", "ढीले सूती कपड़े पहनें; तौलिया साझा न करें", "एंटीफंगल क्रीम पूरी अवधि तक लगाएँ", "बिना पर्चे स्टेरॉयड क्रीम न लगाएँ"],
    urgent_en=["Rapidly spreading rash with fever", "Infection in a person with uncontrolled diabetes or low immunity"],
    urgent_hi=["बुखार के साथ तेज़ी से फैलता चकत्ता", "अनियंत्रित डायबिटीज़ या कमज़ोर इम्यूनिटी वाले में संक्रमण"])

add(id="anemia", name_en="Anemia", name_hi="एनीमिया (खून की कमी)", specialist="General Physician / Haematologist",
    kaggle=[], s2d=[],
    core=["fatigue", "weakness", "pale skin", "shortness of breath on exertion", "dizziness"],
    extra=["cold hands and feet", "brittle nails", "headache", "fast heartbeat", "craving to eat mud or ice", "hair loss"],
    desc_en="A low level of hemoglobin in the blood, commonly due to iron deficiency. Very common in Indian women and children.",
    desc_hi="खून में हीमोग्लोबिन कम होना, अक्सर आयरन की कमी से। भारत में महिलाओं और बच्चों में बहुत आम।",
    care_en=["Get a CBC (hemoglobin) test", "Eat iron-rich food: green leafy vegetables, jaggery, dates, pulses, eggs/meat", "Take vitamin C (amla, lemon) with meals; avoid tea right after food", "Take iron tablets only as advised"],
    care_hi=["CBC (हीमोग्लोबिन) जाँच कराएँ", "आयरन वाला खाना: हरी पत्तेदार सब्ज़ियाँ, गुड़, खजूर, दालें, अंडा/मांस", "खाने के साथ विटामिन C (आँवला, नींबू); खाने के तुरंत बाद चाय न पिएँ", "आयरन की गोली केवल सलाह अनुसार लें"],
    urgent_en=["Fainting", "Chest pain or severe breathlessness", "Black stools or heavy bleeding"],
    urgent_hi=["बेहोशी", "सीने में दर्द या बहुत साँस फूलना", "काला मल या बहुत ज़्यादा खून बहना"])

add(id="cancer", name_en="Cancer (warning signs)", name_hi="कैंसर (चेतावनी संकेत)", specialist="Oncologist",
    kaggle=[], s2d=[],
    core=["unexplained weight loss", "lump in body", "persistent fatigue", "non healing ulcer"],
    extra=["unusual bleeding", "change in bowel habits", "persistent cough or hoarseness", "difficulty swallowing", "lump in breast", "white patch in mouth", "night sweats"],
    desc_en="A group of diseases where abnormal cells grow uncontrollably. The model only flags general warning signs — cancer can only be diagnosed with medical tests.",
    desc_hi="बीमारियों का समूह जिसमें असामान्य कोशिकाएँ अनियंत्रित बढ़ती हैं। यह मॉडल केवल सामान्य चेतावनी संकेत बताता है — कैंसर का निदान केवल मेडिकल जाँच से होता है।",
    care_en=["See a doctor promptly for any warning sign lasting over 2–3 weeks", "Do not ignore lumps, non-healing mouth ulcers or unusual bleeding", "Avoid tobacco (gutkha, khaini, cigarettes) and alcohol", "Ask about screening (breast, cervical, oral)"],
    care_hi=["कोई भी चेतावनी संकेत 2–3 हफ़्ते से ज़्यादा रहे तो जल्द डॉक्टर को दिखाएँ", "गाँठ, न भरने वाले मुँह के छाले या असामान्य खून बहने को नज़रअंदाज़ न करें", "तंबाकू (गुटखा, खैनी, सिगरेट) और शराब से बचें", "स्क्रीनिंग (स्तन, सर्वाइकल, मुँह) के बारे में पूछें"],
    urgent_en=["Heavy unexplained bleeding", "Rapidly growing lump"],
    urgent_hi=["बिना कारण बहुत ज़्यादा खून बहना", "तेज़ी से बढ़ती गाँठ"])


I18N_DIR = Path(__file__).resolve().parents[1] / "data" / "i18n" / "diseases"
# translation file field -> diseases.json field prefix (specialist_<lang>; the English specialist has no suffix)
I18N_FIELDS = {"name": "name", "description": "desc", "care": "care", "urgent": "urgent", "specialist": "specialist"}


def _complete(tr, en) -> bool:
    if isinstance(en, list):
        return isinstance(tr, list) and len(tr) == len(en) and all(isinstance(t, str) and t.strip() for t in tr)
    return isinstance(tr, str) and bool(tr.strip())


def merge_translations(diseases: list[dict]) -> dict[str, int]:
    """Add <field>_<lang> from training/data/i18n/diseases/<lang>.json (machine-translated, needs native review).
    Fields already written in this script (name_hi, desc_hi, ...) are kept; incomplete translations are skipped,
    so the app falls back to English for them."""
    added: dict[str, int] = {}
    for f in sorted(I18N_DIR.glob("*.json")):
        lang = f.stem
        if lang == "en":
            continue
        tr = json.loads(f.read_text(encoding="utf-8"))
        for d in diseases:
            t = tr.get(d["id"], {})
            for src, dst in I18N_FIELDS.items():
                en = d["specialist"] if dst == "specialist" else d[f"{dst}_en"]
                key = f"{dst}_{lang}"
                if key not in d and _complete(t.get(src), en):
                    d[key] = t[src]
                    added[lang] = added.get(lang, 0) + 1
    return added


def main():
    assert len(D) == 30, len(D)
    ids = [d["id"] for d in D]
    assert len(set(ids)) == 30
    out = Path(__file__).resolve().parents[2] / "backend" / "knowledge" / "diseases.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    added = merge_translations(D)
    out.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {len(D)} diseases -> {out}")
    print("Translated fields merged:", ", ".join(f"{k} {v}" for k, v in sorted(added.items())) or "none")


if __name__ == "__main__":
    main()
