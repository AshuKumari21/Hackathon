"""Offline first-aid, diet, symptom-care and wellbeing guidance (English + Hindi). Educational content only."""
from __future__ import annotations

import re

FIRST_AID = {
    "burn": {
        "keys": ["burn", "jal gaya", "jal gayi", "jalna", "जल गया", "जल गई", "garam pani gir", "tel gir"],
        "en": ["Cool the burn under gently running tap water for 20 minutes.", "Remove rings or tight items near the area before swelling.",
               "Cover loosely with a clean cloth or cling film.", "Do NOT apply ice, toothpaste, butter or oil.",
               "Go to hospital for large, deep, facial or electrical burns, or burns in children."],
        "hi": ["जली जगह को 20 मिनट तक हल्के बहते नल के पानी में ठंडा करें।", "सूजन से पहले अंगूठी या तंग चीज़ें निकाल दें।",
               "साफ़ कपड़े से ढीला ढकें।", "बर्फ़, टूथपेस्ट, मक्खन या तेल न लगाएँ।",
               "बड़ा, गहरा, चेहरे का या बिजली से जलना हो, या बच्चा हो तो अस्पताल जाएँ।"]},
    "bleeding": {
        "keys": ["bleeding", "cut", "khoon nahi ruk", "kat gaya", "chot", "खून बह", "कट गया", "wound"],
        "en": ["Press firmly on the wound with a clean cloth for 10 minutes without lifting.", "Raise the injured part above heart level if possible.",
               "Add more cloth on top if blood soaks through — do not remove the first layer.", "Call 108 if bleeding is heavy, spurting or does not stop.",
               "A tetanus injection may be needed for dirty or deep wounds."],
        "hi": ["साफ़ कपड़े से घाव पर 10 मिनट तक बिना हटाए ज़ोर से दबाएँ।", "हो सके तो घायल हिस्से को दिल से ऊपर उठाएँ।",
               "खून भीग जाए तो ऊपर और कपड़ा रखें — पहला न हटाएँ।", "खून ज़्यादा, फव्वारे जैसा या न रुके तो 108 पर कॉल करें।",
               "गंदे या गहरे घाव में टिटनेस का इंजेक्शन ज़रूरी हो सकता है।"]},
    "snake_bite": {
        "keys": ["snake", "saanp", "sanp", "साँप", "सांप"],
        "en": ["Call 108 and go to the nearest hospital immediately — anti-snake venom is the only treatment.", "Keep the person calm and still; keep the bitten limb still and below heart level.",
               "Remove rings, watch and tight clothing near the bite.", "Do NOT cut, suck, apply ice, tie a tight tourniquet or use herbal remedies."],
        "hi": ["तुरंत 108 पर कॉल करें और नज़दीकी अस्पताल जाएँ — एंटी-स्नेक वेनम ही इलाज है।", "व्यक्ति को शांत और स्थिर रखें; काटा अंग हिलाएँ नहीं, दिल से नीचे रखें।",
               "काटने के पास की अंगूठी, घड़ी, तंग कपड़े हटाएँ।", "काटें नहीं, चूसें नहीं, बर्फ़ न लगाएँ, कसकर न बाँधें, झाड़-फूँक न कराएँ।"]},
    "dog_bite": {
        "keys": ["dog bite", "kutte ne", "kutta kaat", "कुत्ते ने", "monkey bite", "bandar ne", "cat bite"],
        "en": ["Wash the wound with soap and running water for 15 minutes.", "Apply an antiseptic; do not bandage tightly or apply chilli/oil.",
               "Get the anti-rabies vaccine course started the same day at a hospital or PHC.", "Rabies is almost 100% fatal once symptoms start, but fully preventable with timely vaccination."],
        "hi": ["घाव को साबुन और बहते पानी से 15 मिनट धोएँ।", "एंटीसेप्टिक लगाएँ; कसकर पट्टी न बाँधें, मिर्च/तेल न लगाएँ।",
               "उसी दिन अस्पताल या PHC में एंटी-रेबीज़ टीके का कोर्स शुरू करें।", "लक्षण शुरू होने पर रेबीज़ लगभग हमेशा जानलेवा है, पर समय पर टीके से पूरी तरह बचाव संभव है।"]},
    "fainting": {
        "keys": ["faint", "fainted", "chakkar kha ke gir", "behoshi", "गिर गया"],
        "en": ["Lay the person flat and raise their legs about 30 cm.", "Loosen tight clothing and ensure fresh air.",
               "If they do not wake within a minute, or are not breathing normally, call 108 and start CPR if trained.", "Once awake, give water slowly; check sugar if diabetic."],
        "hi": ["व्यक्ति को सीधा लिटाएँ और पैर लगभग 30 सेमी ऊपर करें।", "तंग कपड़े ढीले करें, ताज़ी हवा आने दें।",
               "एक मिनट में होश न आए या साँस सामान्य न हो तो 108 पर कॉल करें; प्रशिक्षित हों तो CPR शुरू करें।", "होश आने पर धीरे-धीरे पानी दें; डायबिटीज़ हो तो शुगर जाँचें।"]},
    "nosebleed": {
        "keys": ["nose bleed", "nosebleed", "naak se khoon", "nakseer", "naksir", "नाक से खून"],
        "en": ["Sit up and lean slightly FORWARD (not back).", "Pinch the soft part of the nose for 10–15 minutes and breathe through the mouth.",
               "A cold compress on the nose bridge can help.", "Seek care if it lasts over 20 minutes, follows an injury, or you take blood thinners."],
        "hi": ["बैठें और थोड़ा आगे झुकें (पीछे नहीं)।", "नाक के नरम हिस्से को 10–15 मिनट दबाएँ, मुँह से साँस लें।",
               "नाक की हड्डी पर ठंडी पट्टी मदद करती है।", "20 मिनट से ज़्यादा, चोट के बाद या खून पतला करने की दवा हो तो डॉक्टर को दिखाएँ।"]},
    "heat_stroke": {
        "keys": ["heat stroke", "lu lag", "loo lag", "लू लग", "sunstroke", "garmi se behosh"],
        "en": ["Move the person to shade or a cool room.", "Cool the body with wet cloths and fanning; apply cold packs to neck, armpits and groin.",
               "Give sips of water or ORS only if fully conscious.", "Confusion, very high temperature or unconsciousness — call 108 immediately."],
        "hi": ["व्यक्ति को छाँव या ठंडे कमरे में ले जाएँ।", "गीले कपड़े और पंखे से शरीर ठंडा करें; गर्दन, बगल, जाँघों पर ठंडी पट्टी रखें।",
               "पूरी तरह होश में हो तभी घूँट-घूँट पानी/ORS दें।", "भ्रम, बहुत तेज़ बुखार या बेहोशी हो तो तुरंत 108 पर कॉल करें।"]},
    "sprain": {
        "keys": ["sprain", "moch", "मोच", "twisted ankle", "fracture", "haddi toot", "हड्डी टूट"],
        "en": ["Rest the injured part and do not put weight on it.", "Apply ice wrapped in cloth for 15–20 minutes every 2–3 hours.",
               "Support with a bandage and keep it raised.", "If there is deformity, severe pain or you cannot move it, splint it as it lies and go to hospital for an X-ray."],
        "hi": ["चोट वाले हिस्से को आराम दें, वज़न न डालें।", "कपड़े में लपेटी बर्फ़ 15–20 मिनट, हर 2–3 घंटे पर लगाएँ।",
               "पट्टी से सहारा दें और ऊपर उठाकर रखें।", "टेढ़ापन, तेज़ दर्द या हिला न पाएँ तो जैसा है वैसे सहारा देकर एक्स-रे के लिए अस्पताल जाएँ।"]},
    "choking": {
        "keys": ["choking", "gale me atak", "गले में अटक", "khana atak"],
        "en": ["If the person can cough, encourage strong coughing.", "If they cannot breathe or speak: give 5 firm back blows between the shoulder blades, then 5 abdominal thrusts (Heimlich).",
               "Repeat until the object comes out; call 108 if it does not.", "For infants use back blows and chest thrusts, not abdominal thrusts."],
        "hi": ["अगर व्यक्ति खाँस पा रहा है, ज़ोर से खाँसने दें।", "साँस या बोल न पाए: कंधों के बीच 5 बार ज़ोर से थपकी, फिर 5 बार पेट पर दबाव (हाइमलिक)।",
               "चीज़ निकलने तक दोहराएँ; न निकले तो 108 पर कॉल करें।", "शिशुओं में पीठ पर थपकी और छाती पर दबाव दें, पेट पर नहीं।"]},
    "electric_shock": {
        "keys": ["electric shock", "current lag", "करंट लग", "bijli ka jhatka"],
        "en": ["Do not touch the person until the power is switched off.", "Use a dry wooden stick to separate them from the source if you cannot switch it off.",
               "Call 108; start CPR if they are not breathing and you are trained.", "All electric shocks need a medical check, even if the person seems fine."],
        "hi": ["बिजली बंद होने तक व्यक्ति को न छुएँ।", "बंद न हो सके तो सूखी लकड़ी से अलग करें।",
               "108 पर कॉल करें; साँस न चले और आप प्रशिक्षित हों तो CPR दें।", "ठीक लगे तब भी हर करंट के बाद डॉक्टर से जाँच ज़रूरी है।"]},
    "insect_sting": {
        "keys": ["sting", "bichhu", "बिच्छू", "madhumakhi", "bee sting", "wasp", "keeda kaat"],
        "en": ["Remove a bee sting by scraping sideways; do not squeeze it.", "Wash with soap and water and apply a cold compress.",
               "For scorpion stings, keep the limb still and go to hospital, especially for children.", "Swelling of face or throat, or breathing difficulty — call 108 immediately."],
        "hi": ["मधुमक्खी का डंक बगल से खुरचकर निकालें; दबाएँ नहीं।", "साबुन-पानी से धोएँ और ठंडी पट्टी लगाएँ।",
               "बिच्छू के डंक में अंग स्थिर रखें और अस्पताल जाएँ, खासकर बच्चों में।", "चेहरे या गले में सूजन या साँस में दिक्कत हो तो तुरंत 108।"]},
}

DIET = {
    "diabetes": {
        "en": ["Prefer whole grains: millets (ragi, bajra, jowar), brown rice, whole wheat roti.", "Fill half the plate with vegetables; add dal, curd, paneer, eggs or fish for protein.",
               "Avoid sugary drinks, sweets, maida and fried snacks; limit fruit juice (eat whole fruit instead).", "Eat at regular times; do not skip meals if you take sugar-lowering medicines."],
        "hi": ["साबुत अनाज लें: बाजरा, रागी, ज्वार, ब्राउन राइस, गेहूँ की रोटी।", "आधी थाली सब्ज़ियाँ; प्रोटीन के लिए दाल, दही, पनीर, अंडा या मछली।",
               "मीठे पेय, मिठाई, मैदा और तले नाश्ते से बचें; जूस की जगह साबुत फल।", "समय पर खाएँ; शुगर की दवा लेते हों तो खाना न छोड़ें।"]},
    "hypertension": {
        "en": ["Keep salt under 5 g/day (about 1 teaspoon in total); avoid pickles, papad, namkeen and processed food.", "Eat more fruits, vegetables, dal and low-fat dairy (DASH-style).",
               "Limit tea/coffee and avoid alcohol and tobacco.", "Bananas, coconut water and green leafy vegetables provide potassium (check with your doctor if you have kidney disease)."],
        "hi": ["नमक 5 ग्राम/दिन से कम (कुल लगभग 1 चम्मच); अचार, पापड़, नमकीन, पैकेट वाला खाना न लें।", "फल, सब्ज़ी, दाल और कम वसा वाला दूध ज़्यादा लें।",
               "चाय/कॉफ़ी कम, शराब और तंबाकू बंद।", "केला, नारियल पानी, हरी सब्ज़ियाँ पोटैशियम देती हैं (किडनी रोग हो तो डॉक्टर से पूछें)।"]},
    "anemia": {
        "en": ["Iron-rich foods: spinach, methi, beetroot, jaggery, dates, rajma, chana, sprouts, eggs, meat.", "Add vitamin C (amla, lemon, guava, orange) with meals to improve iron absorption.",
               "Avoid tea or coffee within 1 hour of meals.", "Cooking in an iron kadhai adds some iron to food."],
        "hi": ["आयरन वाला खाना: पालक, मेथी, चुकंदर, गुड़, खजूर, राजमा, चना, अंकुरित अनाज, अंडा, मांस।", "खाने के साथ विटामिन C (आँवला, नींबू, अमरूद, संतरा) लें।",
               "खाने के 1 घंटे के अंदर चाय या कॉफ़ी न पिएँ।", "लोहे की कढ़ाई में पकाने से खाने में आयरन बढ़ता है।"]},
    "gerd": {
        "en": ["Eat smaller meals and finish dinner 2–3 hours before bed.", "Reduce spicy, oily, fried food, chocolate, tea/coffee and carbonated drinks.",
               "Bananas, oats, curd, boiled vegetables and coconut water are usually gentle.", "Avoid lying down right after meals."],
        "hi": ["कम मात्रा में खाएँ, रात का खाना सोने से 2–3 घंटे पहले।", "तीखा, तला, चॉकलेट, चाय/कॉफ़ी और कोल्ड ड्रिंक कम करें।",
               "केला, ओट्स, दही, उबली सब्ज़ी, नारियल पानी आमतौर पर ठीक रहते हैं।", "खाने के तुरंत बाद न लेटें।"]},
    "obesity": {
        "en": ["Use a smaller plate: half vegetables, a quarter protein, a quarter whole grains.", "Cut sugary drinks, sweets, fried snacks and late-night eating.",
               "Prefer home-cooked food with less oil; eat slowly.", "Combine diet with 30–45 minutes of daily activity; aim for slow, steady weight loss (0.5–1 kg/week)."],
        "hi": ["छोटी थाली: आधी सब्ज़ी, चौथाई प्रोटीन, चौथाई साबुत अनाज।", "मीठे पेय, मिठाई, तले नाश्ते और देर रात खाना बंद करें।",
               "कम तेल में घर का खाना, धीरे-धीरे खाएँ।", "रोज़ 30–45 मिनट गतिविधि; धीरे वज़न घटाएँ (0.5–1 किलो/हफ़्ता)।"]},
    "kidney_disease": {
        "en": ["Limit salt and avoid processed/packaged food.", "Protein, potassium (banana, coconut water, tomato) and fluid limits depend on your stage — follow your nephrologist/dietitian.",
               "Avoid painkillers and unknown herbal supplements.", "Keep sugar and BP well controlled."],
        "hi": ["नमक कम करें, पैकेट वाला खाना न लें।", "प्रोटीन, पोटैशियम (केला, नारियल पानी, टमाटर) और पानी की मात्रा आपकी स्टेज पर निर्भर है — डॉक्टर/डायटीशियन की सलाह मानें।",
               "दर्द की दवाएँ और अनजान जड़ी-बूटियाँ न लें।", "शुगर और BP नियंत्रित रखें।"]},
    "typhoid": {
        "en": ["Eat soft, easily digestible food: khichdi, dal-rice, curd, boiled potatoes, bananas.", "Drink plenty of boiled water, ORS, coconut water and soups.",
               "Avoid raw salads, street food and spicy oily food until recovery.", "Increase calories gradually as appetite returns."],
        "hi": ["नरम, आसानी से पचने वाला खाना: खिचड़ी, दाल-चावल, दही, उबले आलू, केला।", "खूब उबला पानी, ORS, नारियल पानी और सूप लें।",
               "ठीक होने तक कच्चा सलाद, बाहर का और तीखा तला खाना न लें।", "भूख लौटने पर धीरे-धीरे खाना बढ़ाएँ।"]},
    "dengue": {
        "en": ["Drink plenty of fluids: ORS, coconut water, soups, fresh juices.", "Eat light, home-cooked food.",
               "No special food 'raises platelets' reliably — follow medical monitoring.", "Avoid ibuprofen/aspirin; use paracetamol only as advised."],
        "hi": ["खूब तरल लें: ORS, नारियल पानी, सूप, ताज़ा जूस।", "हल्का घर का खाना खाएँ।",
               "कोई खास खाना प्लेटलेट्स भरोसेमंद रूप से नहीं बढ़ाता — डॉक्टर की निगरानी में रहें।", "आइबुप्रोफेन/एस्पिरिन न लें; पैरासिटामोल केवल सलाह अनुसार।"]},
    "heart_disease": {
        "en": ["Choose whole grains, fruits, vegetables, nuts and dal.", "Use less oil; avoid vanaspati, deep-fried food and red/processed meat.",
               "Limit salt and sugar.", "Stop smoking; keep weight, BP, sugar and cholesterol in check."],
        "hi": ["साबुत अनाज, फल, सब्ज़ी, मेवे और दाल लें।", "तेल कम; वनस्पति घी, तला खाना और प्रोसेस्ड मांस न लें।",
               "नमक और चीनी कम करें।", "धूम्रपान बंद करें; वज़न, BP, शुगर, कोलेस्ट्रॉल नियंत्रित रखें।"]},
    "gastroenteritis": {
        "en": ["Sip ORS frequently; continue breastfeeding for babies.", "Eat banana, rice, curd, khichdi, toast.",
               "Avoid milk-heavy, oily and spicy food for a few days.", "Watch for dehydration: very little urine, dry mouth, drowsiness."],
        "hi": ["बार-बार ORS के घूँट लें; शिशु को स्तनपान जारी रखें।", "केला, चावल, दही, खिचड़ी, टोस्ट खाएँ।",
               "कुछ दिन ज़्यादा दूध, तला और तीखा न खाएँ।", "पानी की कमी पर नज़र रखें: बहुत कम पेशाब, सूखा मुँह, सुस्ती।"]},
}
DIET["peptic_ulcer"] = DIET["gerd"]
DIET["gastritis"] = DIET["gerd"]


def find_first_aid(text: str) -> dict | None:
    low = text.lower()
    for key, g in FIRST_AID.items():
        if any(k in low for k in g["keys"]):
            return dict(g, id=key)
    return None


# ---------------------------------------------------------------------------
# SYMPTOM_CARE — home care for common symptoms (English + Hindi).
# Medicines are described only in general terms. NEVER add a dose, number of tablets or frequency here:
# the dose must always come from the prescription, the label, a doctor or a pharmacist.
#   phrases: canonical symptom phrases (from the lexicon / diseases.json) that map to this entry
#   keys:    extra words used in requests like "X ki dawa" / "medicine for X"
# ---------------------------------------------------------------------------
SYMPTOM_CARE: dict[str, dict] = {
    "fever": {
        "phrases": ["fever", "high fever", "mild fever", "evening fever", "sudden high fever", "prolonged fever",
                    "fever that comes and goes", "fever rising step by step", "chills", "shivering"],
        "keys": ["fever", "bukhar", "bukhaar", "taap", "jwar", "temperature", "बुखार", "ज्वर"],
        "name": {"en": "Fever", "hi": "बुखार", "hinglish": "Bukhar"},
        "en": {"care": ["Rest and drink plenty of fluids — water, ORS, coconut water, soups.",
                        "Wear light clothes; sponge with lukewarm (not cold) water if you feel very hot.",
                        "Check your temperature every few hours and note it down."],
               "otc": "Paracetamol is commonly used for fever — take it only as per the label or a doctor's advice.",
               "caution": ["Avoid ibuprofen and aspirin if dengue is possible (fever with body or joint pain, rash or pain behind the eyes).",
                           "For children, the medicine and dose must be decided by a doctor or pharmacist."],
               "doctor": "the fever lasts more than 3 days, is very high, or comes with a rash, bleeding, severe headache, stiff neck, breathlessness or confusion — or in a baby under 3 months.",
               "ask": ["Since how many days do you have fever?", "What is the highest temperature you measured?",
                       "Any other symptoms — body ache, cough, rash, vomiting or loose motions?"],
               "food": ["Light, easy-to-digest food: khichdi, dal-rice, soups, fruits.", "Plenty of fluids: water, ORS, coconut water, buttermilk."]},
        "hi": {"care": ["आराम करें और खूब तरल लें — पानी, ORS, नारियल पानी, सूप।",
                        "हल्के कपड़े पहनें; बहुत गर्मी लगे तो गुनगुने (ठंडे नहीं) पानी से शरीर पोंछें।",
                        "हर कुछ घंटे में बुखार नापें और लिख लें।"],
               "otc": "बुखार के लिए आम तौर पर पैरासिटामोल इस्तेमाल होती है — इसे सिर्फ़ लेबल के अनुसार या डॉक्टर की सलाह से लें।",
               "caution": ["अगर डेंगू की संभावना हो (बुखार के साथ बदन/जोड़ों में दर्द, चकत्ते या आँखों के पीछे दर्द) तो आइबुप्रोफ़ेन और एस्पिरिन न लें।",
                           "बच्चों के लिए दवा और खुराक डॉक्टर या फार्मासिस्ट ही तय करें।"],
               "doctor": "बुखार 3 दिन से ज़्यादा रहे, बहुत तेज़ हो, या साथ में चकत्ते, खून आना, तेज़ सिरदर्द, गर्दन में अकड़न, साँस फूलना या भ्रम हो — या 3 महीने से छोटे बच्चे को बुखार हो।",
               "ask": ["बुखार कितने दिन से है?", "सबसे ज़्यादा तापमान कितना आया?", "और कोई लक्षण — बदन दर्द, खाँसी, चकत्ते, उल्टी या दस्त?"],
               "food": ["हल्का, आसानी से पचने वाला खाना: खिचड़ी, दाल-चावल, सूप, फल।", "खूब तरल: पानी, ORS, नारियल पानी, छाछ।"]},
    },
    "headache": {
        "phrases": ["headache", "severe headache", "throbbing headache on one side", "headache lasting hours"],
        "keys": ["headache", "head ache", "sir dard", "sar dard", "sirdard", "सिरदर्द", "सिर दर्द"],
        "name": {"en": "Headache", "hi": "सिरदर्द", "hinglish": "Sir dard"},
        "en": {"care": ["Rest in a quiet, dark room.", "Drink enough water and don't skip meals.",
                        "Take breaks from screens; a cold or warm compress on the forehead may help."],
               "otc": "Paracetamol is commonly used for headache — take it only as per the label or a doctor's advice.",
               "caution": ["Using painkillers very often can itself cause headaches — see a doctor if you need them often."],
               "doctor": "the headache is sudden and very severe, follows a head injury, or comes with fever and a stiff neck, vomiting, weakness, confusion or vision changes — or keeps getting worse.",
               "ask": ["How long have you had the headache?", "Where is the pain — one side, forehead or the whole head?",
                       "Any fever, vomiting or blurred vision?"],
               "food": ["Regular meals and enough water through the day.", "Limit tea and coffee, and don't skip meals."]},
        "hi": {"care": ["शांत, अँधेरे कमरे में आराम करें।", "पर्याप्त पानी पिएँ और खाना न छोड़ें।",
                        "स्क्रीन से ब्रेक लें; माथे पर ठंडी या गर्म पट्टी से आराम मिल सकता है।"],
               "otc": "सिरदर्द के लिए आम तौर पर पैरासिटामोल इस्तेमाल होती है — इसे सिर्फ़ लेबल के अनुसार या डॉक्टर की सलाह से लें।",
               "caution": ["दर्द की दवा बहुत बार लेने से खुद सिरदर्द हो सकता है — बार-बार ज़रूरत पड़े तो डॉक्टर को दिखाएँ।"],
               "doctor": "सिरदर्द अचानक और बहुत तेज़ हो, सिर पर चोट के बाद हो, या साथ में बुखार और गर्दन में अकड़न, उल्टी, कमज़ोरी, भ्रम या धुंधला दिखना हो — या लगातार बढ़ रहा हो।",
               "ask": ["सिरदर्द कब से है?", "दर्द कहाँ है — एक तरफ़, माथे में या पूरे सिर में?", "बुखार, उल्टी या धुंधला दिखना तो नहीं?"],
               "food": ["समय पर खाना और दिन भर पर्याप्त पानी।", "चाय/कॉफ़ी कम करें और खाना न छोड़ें।"]},
    },
    "cough": {
        "phrases": ["cough", "dry cough", "cough with phlegm", "cough with mucus", "mild cough", "persistent cough", "chronic cough",
                    "cough at night", "cough for more than two weeks", "persistent cough or hoarseness"],
        "keys": ["cough", "khansi", "khaansi", "खाँसी", "खांसी"],
        "name": {"en": "Cough", "hi": "खाँसी", "hinglish": "Khansi"},
        "en": {"care": ["Drink warm fluids; honey in warm water can soothe the throat (not for babies under 1 year).",
                        "Take steam and avoid smoke, dust and cold drinks.", "Rest and sleep with your head slightly raised."],
               "otc": "Cough syrups and lozenges are sold over the counter — ask a pharmacist which suits a dry or wet cough, and follow the label.",
               "caution": ["Do not give cough or cold medicines to young children without a doctor's advice."],
               "doctor": "the cough lasts more than 3 weeks, or comes with blood in the sputum, breathlessness, chest pain, high fever or weight loss.",
               "ask": ["Is it a dry cough or with phlegm?", "Since how many days?", "Any fever or breathlessness?"],
               "food": ["Warm fluids: water, soups, herbal tea, haldi doodh.", "Avoid very cold drinks and fried food while coughing."]},
        "hi": {"care": ["गर्म तरल लें; गुनगुने पानी में शहद से गले को आराम मिलता है (1 साल से छोटे बच्चे को शहद न दें)।",
                        "भाप लें; धुएँ, धूल और ठंडे पेय से बचें।", "आराम करें और सिर थोड़ा ऊँचा रखकर सोएँ।"],
               "otc": "खाँसी के सिरप और लोज़ेंज बिना पर्चे मिलते हैं — सूखी या बलगम वाली खाँसी के हिसाब से फार्मासिस्ट से पूछें और लेबल के अनुसार लें।",
               "caution": ["छोटे बच्चों को डॉक्टर की सलाह के बिना खाँसी-ज़ुकाम की दवा न दें।"],
               "doctor": "खाँसी 3 हफ़्ते से ज़्यादा रहे, या बलगम में खून, साँस फूलना, सीने में दर्द, तेज़ बुखार या वज़न घटना हो।",
               "ask": ["सूखी खाँसी है या बलगम वाली?", "कितने दिन से है?", "बुखार या साँस फूलना तो नहीं?"],
               "food": ["गर्म तरल: पानी, सूप, हर्बल चाय, हल्दी वाला दूध।", "खाँसी में बहुत ठंडे पेय और तला खाना न लें।"]},
    },
    "cold": {
        "phrases": ["runny nose", "nasal congestion", "sneezing", "watery eyes"],
        "keys": ["cold", "common cold", "zukam", "jukam", "zukaam", "sardi", "sardi zukam", "सर्दी", "ज़ुकाम", "जुकाम"],
        "name": {"en": "Cold", "hi": "सर्दी-ज़ुकाम", "hinglish": "Sardi-zukam"},
        "en": {"care": ["Rest, drink warm fluids and take steam.", "Saline nose drops can ease a blocked nose.",
                        "Wash your hands often and cover coughs and sneezes."],
               "otc": "Paracetamol for fever or body ache and saline nose drops are commonly used; anti-allergy tablets may help sneezing — follow the label or ask a pharmacist.",
               "caution": ["Antibiotics do not work for a common cold.", "Children's cold medicines need a doctor's or pharmacist's advice."],
               "doctor": "it lasts more than 10 days, or comes with high fever, breathlessness, ear pain or severe pain in the face.",
               "ask": ["Since when do you have the cold?", "Any fever?", "Mostly sneezing, a runny nose or a blocked nose?"],
               "food": ["Warm soups, haldi doodh and plenty of water.", "Fresh fruits and vegetables."]},
        "hi": {"care": ["आराम करें, गर्म तरल लें और भाप लें।", "नमक वाले पानी की नाक की बूँदों (सलाइन ड्रॉप्स) से बंद नाक में आराम मिलता है।",
                        "बार-बार हाथ धोएँ और खाँसते-छींकते समय मुँह ढकें।"],
               "otc": "बुखार या बदन दर्द के लिए पैरासिटामोल और नाक के लिए सलाइन ड्रॉप्स आम तौर पर इस्तेमाल होते हैं; छींक के लिए एलर्जी की गोली मदद कर सकती है — लेबल के अनुसार लें या फार्मासिस्ट से पूछें।",
               "caution": ["सामान्य ज़ुकाम में एंटीबायोटिक काम नहीं करती।", "बच्चों की ज़ुकाम की दवा डॉक्टर या फार्मासिस्ट की सलाह से ही दें।"],
               "doctor": "ज़ुकाम 10 दिन से ज़्यादा रहे, या साथ में तेज़ बुखार, साँस फूलना, कान में दर्द या चेहरे में तेज़ दर्द हो।",
               "ask": ["ज़ुकाम कब से है?", "बुखार है क्या?", "ज़्यादातर छींक, बहती नाक या बंद नाक?"],
               "food": ["गर्म सूप, हल्दी वाला दूध और खूब पानी।", "ताज़े फल और सब्ज़ियाँ।"]},
    },
    "sore_throat": {
        "phrases": ["sore throat"],
        "keys": ["sore throat", "throat", "gala", "gale", "गला", "गले"],
        "name": {"en": "Sore throat", "hi": "गले में दर्द", "hinglish": "Gale me dard"},
        "en": {"care": ["Gargle with warm salt water a few times a day.", "Drink warm fluids and rest your voice.",
                        "Avoid smoking and very cold or spicy food."],
               "otc": "Throat lozenges and paracetamol are commonly used for throat pain — follow the label.",
               "caution": ["Do not take leftover antibiotics — they need a doctor's prescription."],
               "doctor": "you have difficulty swallowing or breathing, drooling, high fever or swelling in the neck, or it lasts more than a week.",
               "ask": ["Since when do you have throat pain?", "Any fever?", "Is it hard to swallow?"],
               "food": ["Soft, warm food: dalia, khichdi, soups.", "Warm water and herbal tea."]},
        "hi": {"care": ["दिन में कुछ बार गुनगुने नमक वाले पानी से गरारे करें।", "गर्म तरल लें और आवाज़ को आराम दें।",
                        "धूम्रपान और बहुत ठंडा या मसालेदार खाना न लें।"],
               "otc": "गले के दर्द के लिए आम तौर पर लोज़ेंज और पैरासिटामोल इस्तेमाल होते हैं — लेबल के अनुसार लें।",
               "caution": ["बची हुई एंटीबायोटिक न लें — इसके लिए डॉक्टर का पर्चा ज़रूरी है।"],
               "doctor": "निगलने या साँस लेने में दिक्कत हो, मुँह से लार गिरे, तेज़ बुखार हो, गर्दन में सूजन हो, या एक हफ़्ते से ज़्यादा रहे।",
               "ask": ["गले में दर्द कब से है?", "बुखार है क्या?", "निगलने में दिक्कत होती है?"],
               "food": ["नरम, गर्म खाना: दलिया, खिचड़ी, सूप।", "गुनगुना पानी और हर्बल चाय।"]},
    },
    "diarrhoea": {
        "phrases": ["diarrhoea"],
        "keys": ["diarrhoea", "diarrhea", "loose motion", "loose motions", "dast", "दस्त"],
        "name": {"en": "Loose motions", "hi": "दस्त", "hinglish": "Loose motion"},
        "en": {"care": ["Drink ORS after every loose stool, plus water and other fluids.", "Keep eating light food: khichdi, curd-rice, banana.",
                        "Wash hands with soap and drink safe — boiled or filtered — water."],
               "otc": "ORS is the most important treatment; for children, zinc is often added on a doctor's or health worker's advice.",
               "caution": ["Avoid anti-diarrhoea tablets in children, or if there is blood in the stool or high fever, unless a doctor advises."],
               "doctor": "there is blood in the stool, signs of dehydration (very little urine, dry mouth, dizziness), high fever, or it lasts more than 2 days — sooner for babies and elderly people.",
               "ask": ["How many times today?", "Any blood in the stool, or fever?", "Are you able to drink fluids and pass urine normally?"],
               "food": ["ORS, coconut water, rice water, buttermilk.", "Khichdi, curd-rice, banana; avoid oily and spicy food."]},
        "hi": {"care": ["हर पतले दस्त के बाद ORS पिएँ, साथ में पानी और दूसरे तरल।", "हल्का खाना जारी रखें: खिचड़ी, दही-चावल, केला।",
                        "साबुन से हाथ धोएँ और साफ़ — उबला या फ़िल्टर किया — पानी पिएँ।"],
               "otc": "ORS सबसे ज़रूरी इलाज है; बच्चों को अक्सर डॉक्टर या स्वास्थ्य कार्यकर्ता की सलाह से ज़िंक भी दिया जाता है।",
               "caution": ["बच्चों में, या मल में खून या तेज़ बुखार हो तो, डॉक्टर की सलाह के बिना दस्त रोकने की गोली न लें।"],
               "doctor": "मल में खून हो, पानी की कमी के लक्षण हों (बहुत कम पेशाब, मुँह सूखना, चक्कर), तेज़ बुखार हो, या 2 दिन से ज़्यादा रहे — बच्चों और बुज़ुर्गों में और जल्दी।",
               "ask": ["आज कितनी बार दस्त हुए?", "मल में खून या बुखार तो नहीं?", "तरल पी पा रहे हैं और पेशाब सामान्य है?"],
               "food": ["ORS, नारियल पानी, चावल का पानी, छाछ।", "खिचड़ी, दही-चावल, केला; तला और मसालेदार खाना न लें।"]},
    },
    "vomiting": {
        "phrases": ["vomiting", "nausea"],
        "keys": ["vomiting", "vomit", "nausea", "ulti", "उल्टी", "जी मिचलाना"],
        "name": {"en": "Vomiting", "hi": "उल्टी", "hinglish": "Ulti"},
        "en": {"care": ["Take small, frequent sips of ORS or water.", "Rest; once vomiting settles, start with bland food like rice, toast or banana.",
                        "Avoid strong smells and oily or spicy food."],
               "otc": "Medicines to stop vomiting should be taken only on a doctor's or pharmacist's advice.",
               "caution": ["Children and pregnant women should see a doctor before taking any medicine for vomiting."],
               "doctor": "there is blood in the vomit, you can't keep fluids down, there is severe stomach pain or signs of dehydration, or vomiting follows a head injury.",
               "ask": ["How many times have you vomited?", "Any loose motions, fever or stomach pain?", "Are you able to keep water down?"],
               "food": ["Small sips of ORS, water or coconut water.", "Bland food once it settles: rice, toast, banana."]},
        "hi": {"care": ["ORS या पानी के छोटे-छोटे घूँट बार-बार लें।", "आराम करें; उल्टी रुकने पर चावल, टोस्ट या केले जैसा हल्का खाना शुरू करें।",
                        "तेज़ गंध और तला या मसालेदार खाना न लें।"],
               "otc": "उल्टी रोकने की दवा सिर्फ़ डॉक्टर या फार्मासिस्ट की सलाह से लें।",
               "caution": ["बच्चे और गर्भवती महिलाएँ उल्टी की कोई भी दवा लेने से पहले डॉक्टर को दिखाएँ।"],
               "doctor": "उल्टी में खून हो, पानी भी न टिके, पेट में तेज़ दर्द या पानी की कमी के लक्षण हों, या सिर पर चोट के बाद उल्टी हो।",
               "ask": ["कितनी बार उल्टी हुई?", "दस्त, बुखार या पेट दर्द तो नहीं?", "पानी टिक रहा है?"],
               "food": ["ORS, पानी या नारियल पानी के छोटे घूँट।", "उल्टी रुकने पर हल्का खाना: चावल, टोस्ट, केला।"]},
    },
    "acidity": {
        "phrases": ["acidity", "heartburn", "burning in stomach", "sour taste in mouth", "belching", "indigestion", "bloating",
                    "chest burning after meals", "burning stomach pain", "regurgitation of food"],
        "keys": ["acidity", "gas", "heartburn", "indigestion", "एसिडिटी", "गैस"],
        "name": {"en": "Acidity", "hi": "एसिडिटी", "hinglish": "Acidity"},
        "en": {"care": ["Eat smaller meals and don't lie down for 2–3 hours after eating.",
                        "Cut down spicy and oily food, tea, coffee, alcohol and smoking.", "Raise the head end of your bed if it is worse at night."],
               "otc": "Antacids are commonly used for occasional acidity — follow the label.",
               "caution": ["If you need antacids often for more than 2 weeks, see a doctor."],
               "doctor": "you have chest pain (it can be the heart), vomit blood, have black stools, difficulty swallowing or weight loss.",
               "ask": ["Is it after meals or on an empty stomach?", "How often does it happen?", "Any chest pain or vomiting?"],
               "food": ["Regular, smaller meals; fruits like banana and papaya.", "Avoid spicy, oily and fried food, especially late at night."]},
        "hi": {"care": ["थोड़ा-थोड़ा खाएँ और खाने के बाद 2–3 घंटे न लेटें।", "मसालेदार, तला खाना, चाय, कॉफ़ी, शराब और धूम्रपान कम करें।",
                        "रात में ज़्यादा हो तो पलंग का सिर वाला हिस्सा थोड़ा ऊँचा करें।"],
               "otc": "कभी-कभार की एसिडिटी के लिए आम तौर पर एंटासिड इस्तेमाल होता है — लेबल के अनुसार लें।",
               "caution": ["अगर 2 हफ़्ते से ज़्यादा बार-बार एंटासिड लेना पड़े तो डॉक्टर को दिखाएँ।"],
               "doctor": "सीने में दर्द हो (यह दिल से जुड़ा हो सकता है), खून की उल्टी हो, काला मल हो, निगलने में दिक्कत या वज़न घटे।",
               "ask": ["खाने के बाद होती है या खाली पेट?", "कितनी बार होती है?", "सीने में दर्द या उल्टी तो नहीं?"],
               "food": ["समय पर, थोड़ा-थोड़ा खाना; केला और पपीता जैसे फल।", "मसालेदार, तला खाना न लें, ख़ासकर रात में।"]},
    },
    "stomach_pain": {
        "phrases": ["stomach pain", "lower abdominal pain", "upper abdominal pain", "stomach cramps", "abdominal pain on right side",
                    "pain on empty stomach"],
        "keys": ["stomach pain", "stomach ache", "tummy", "pet dard", "pet me dard", "पेट दर्द", "पेट में दर्द"],
        "name": {"en": "Stomach pain", "hi": "पेट दर्द", "hinglish": "Pet dard"},
        "en": {"care": ["Rest and eat light food; sip water.", "A hot water bag on the tummy can ease cramps.", "Avoid oily, spicy food and alcohol."],
               "otc": "Avoid taking painkillers for stomach pain without advice — they can irritate the stomach or hide a serious problem.",
               "caution": ["Pregnant women and children with stomach pain should see a doctor."],
               "doctor": "the pain is severe or getting worse, is in the lower right side, comes with fever or repeated vomiting, the belly is hard or swollen, or there is blood in the stool or vomit.",
               "ask": ["Where exactly is the pain?", "Since when?", "Any fever, vomiting or loose motions?"],
               "food": ["Light food: khichdi, curd-rice, soups.", "Small sips of water; avoid oily and spicy food."]},
        "hi": {"care": ["आराम करें और हल्का खाना खाएँ; पानी घूँट-घूँट पिएँ।", "पेट पर गर्म पानी की थैली से ऐंठन में आराम मिल सकता है।",
                        "तला, मसालेदार खाना और शराब न लें।"],
               "otc": "बिना सलाह के पेट दर्द में दर्द की गोली न लें — इससे पेट में जलन हो सकती है या कोई गंभीर समस्या छिप सकती है।",
               "caution": ["गर्भवती महिलाएँ और बच्चे पेट दर्द में डॉक्टर को दिखाएँ।"],
               "doctor": "दर्द तेज़ हो या बढ़ रहा हो, दाईं तरफ़ नीचे हो, साथ में बुखार या बार-बार उल्टी हो, पेट सख़्त या फूला हो, या मल या उल्टी में खून हो।",
               "ask": ["दर्द ठीक कहाँ है?", "कब से है?", "बुखार, उल्टी या दस्त तो नहीं?"],
               "food": ["हल्का खाना: खिचड़ी, दही-चावल, सूप।", "पानी घूँट-घूँट पिएँ; तला और मसालेदार खाना न लें।"]},
    },
    "body_ache": {
        "phrases": ["body ache", "mild body ache", "muscle pain"],
        "keys": ["body ache", "body pain", "badan dard", "बदन दर्द", "शरीर में दर्द"],
        "name": {"en": "Body ache", "hi": "बदन दर्द", "hinglish": "Badan dard"},
        "en": {"care": ["Rest and drink plenty of fluids.", "A warm bath or warm compress can relax sore muscles.", "Do gentle stretching once you feel better."],
               "otc": "Paracetamol is commonly used for body ache — take it only as per the label or a doctor's advice.",
               "caution": ["Avoid ibuprofen and aspirin if dengue is possible (with fever, rash or pain behind the eyes)."],
               "doctor": "it comes with high fever for more than 3 days, a rash, severe weakness or dark urine, or does not improve.",
               "ask": ["Do you also have fever?", "Since when?", "Any rash or swelling in the joints?"],
               "food": ["Fluids: water, ORS, soups.", "Balanced home food with dal, vegetables and fruits."]},
        "hi": {"care": ["आराम करें और खूब तरल लें।", "गुनगुने पानी से नहाने या सेंक से मांसपेशियों को आराम मिलता है।", "बेहतर लगने पर हल्की स्ट्रेचिंग करें।"],
               "otc": "बदन दर्द के लिए आम तौर पर पैरासिटामोल इस्तेमाल होती है — इसे सिर्फ़ लेबल के अनुसार या डॉक्टर की सलाह से लें।",
               "caution": ["अगर डेंगू की संभावना हो (बुखार, चकत्ते या आँखों के पीछे दर्द के साथ) तो आइबुप्रोफ़ेन और एस्पिरिन न लें।"],
               "doctor": "साथ में 3 दिन से ज़्यादा तेज़ बुखार, चकत्ते, बहुत कमज़ोरी या गहरा पेशाब हो, या आराम न मिले।",
               "ask": ["बुखार भी है क्या?", "कब से है?", "चकत्ते या जोड़ों में सूजन तो नहीं?"],
               "food": ["तरल: पानी, ORS, सूप।", "दाल, सब्ज़ी और फल वाला संतुलित घर का खाना।"]},
    },
    "constipation": {
        "phrases": ["constipation"],
        "keys": ["constipation", "kabz", "kabj", "कब्ज", "कब्ज़"],
        "name": {"en": "Constipation", "hi": "कब्ज़", "hinglish": "Kabz"},
        "en": {"care": ["Drink more water through the day.", "Eat more fibre: fruits, vegetables, whole grains; isabgol husk with plenty of water.",
                        "Walk daily and keep a regular toilet time."],
               "otc": "Fibre supplements like isabgol are commonly used; laxatives should be used only occasionally and as per the label.",
               "caution": ["Don't use laxatives regularly without a doctor's advice; children need a doctor's advice."],
               "doctor": "there is blood in the stool, severe pain or vomiting, you can't pass stool or gas, you are losing weight, or it lasts more than 2 weeks.",
               "ask": ["Since how many days?", "Any pain or bleeding?", "How much water and fibre do you usually have?"],
               "food": ["Fruits (papaya, guava, pear), vegetables, whole grains, dal.", "Plenty of water; less maida and fried food."]},
        "hi": {"care": ["दिन भर ज़्यादा पानी पिएँ।", "रेशे वाला खाना ज़्यादा लें: फल, सब्ज़ियाँ, साबुत अनाज; ईसबगोल खूब पानी के साथ।",
                        "रोज़ टहलें और शौच का समय नियमित रखें।"],
               "otc": "ईसबगोल जैसे फ़ाइबर सप्लीमेंट आम तौर पर इस्तेमाल होते हैं; जुलाब (लैक्सेटिव) सिर्फ़ कभी-कभार और लेबल के अनुसार लें।",
               "caution": ["डॉक्टर की सलाह के बिना नियमित जुलाब न लें; बच्चों के लिए डॉक्टर की सलाह ज़रूरी है।"],
               "doctor": "मल में खून हो, तेज़ दर्द या उल्टी हो, मल या गैस न निकले, वज़न घटे, या 2 हफ़्ते से ज़्यादा रहे।",
               "ask": ["कितने दिन से है?", "दर्द या खून तो नहीं?", "आम तौर पर पानी और रेशे वाला खाना कितना लेते हैं?"],
               "food": ["फल (पपीता, अमरूद, नाशपाती), सब्ज़ियाँ, साबुत अनाज, दाल।", "खूब पानी; मैदा और तला खाना कम।"]},
    },
    "itching": {
        "phrases": ["itching", "intense itching", "itchy skin rash", "itching worse at night", "itching worse with sweat",
                    "red itchy patches", "red itchy patch", "hives"],
        "keys": ["itching", "itch", "khujli", "खुजली"],
        "name": {"en": "Itching", "hi": "खुजली", "hinglish": "Khujli"},
        "en": {"care": ["Keep the skin clean and dry; wear loose cotton clothes.", "Use a mild soap and a moisturiser; avoid scratching.",
                        "Wash clothes and towels well and don't share them."],
               "otc": "Calamine lotion and anti-allergy tablets are commonly used for itching — follow the label or ask a pharmacist.",
               "caution": ["Don't apply steroid creams without a doctor's advice — they can make fungal infections worse."],
               "doctor": "the rash spreads widely, comes with fever, ring-shaped patches keep spreading, or it lasts more than 2 weeks. Swelling of the lips or face, or difficulty breathing, is an emergency — call 108.",
               "ask": ["Where is the itching?", "Is there a rash or ring-shaped patches?", "Does anyone else at home have it?"],
               "food": ["Drink enough water.", "Notice whether any food seems to trigger the itching."]},
        "hi": {"care": ["त्वचा साफ़ और सूखी रखें; ढीले सूती कपड़े पहनें।", "हल्का साबुन और मॉइस्चराइज़र लगाएँ; खुजाएँ नहीं।",
                        "कपड़े और तौलिये अच्छे से धोएँ और साझा न करें।"],
               "otc": "खुजली के लिए आम तौर पर कैलामाइन लोशन और एलर्जी की गोली इस्तेमाल होती है — लेबल के अनुसार लें या फार्मासिस्ट से पूछें।",
               "caution": ["डॉक्टर की सलाह के बिना स्टेरॉयड क्रीम न लगाएँ — इससे फंगल इन्फ़ेक्शन बढ़ सकता है।"],
               "doctor": "चकत्ते पूरे शरीर में फैलें, साथ में बुखार हो, गोल दाग फैलते जाएँ, या 2 हफ़्ते से ज़्यादा रहे। होंठ या चेहरे पर सूजन या साँस में तकलीफ़ आपातकाल है — 108 पर कॉल करें।",
               "ask": ["खुजली कहाँ है?", "चकत्ते या गोल दाग हैं क्या?", "घर में किसी और को भी है?"],
               "food": ["पर्याप्त पानी पिएँ।", "ध्यान दें कि कोई खाना खुजली बढ़ाता तो नहीं।"]},
    },
}

_PHRASE_TO_CARE = {p: key for key, c in SYMPTOM_CARE.items() for p in c["phrases"]}


def care_keys_for(symptoms: list[str], text: str = "") -> list[str]:
    """SYMPTOM_CARE keys for recognised symptom phrases, plus plain words in the text ("cold", "gas", "khujli")."""
    keys: list[str] = []
    for s in symptoms:
        k = _PHRASE_TO_CARE.get(s)
        if k and k not in keys:
            keys.append(k)
    low = text.lower()
    for key, c in SYMPTOM_CARE.items():
        if key in keys:
            continue
        for w in c["keys"]:
            if re.search(r"(?<![a-zऀ-ॿ])" + re.escape(w) + r"(?![a-zऀ-ॿ])", low):
                keys.append(key)
                break
    order = list(SYMPTOM_CARE)
    return sorted(keys, key=order.index)  # stable, readable order: fever, headache, cough, ...


# ---------------------------------------------------------------------------
# General wellbeing topics without a disease (sleep, weight, stress). English + Hindi.
# ---------------------------------------------------------------------------
HEALTH_TOPICS: dict[str, dict] = {
    "sleep": {
        "keys": ["neend", "sleep", "insomnia", "so nahi pa", "नींद", "अनिद्रा"],
        "name": {"en": "Better sleep", "hi": "अच्छी नींद", "hinglish": "Achhi neend"},
        "en": ["Go to bed and wake up at the same time every day.", "Avoid tea, coffee and heavy meals in the evening; stop screens an hour before bed.",
               "Keep the room dark, quiet and cool; daylight and a walk during the day help.",
               "Don't take sleeping pills without a doctor's advice. See a doctor if poor sleep lasts weeks, or you snore loudly and feel sleepy all day."],
        "hi": ["रोज़ एक ही समय पर सोएँ और उठें।", "शाम को चाय, कॉफ़ी और भारी खाना न लें; सोने से एक घंटा पहले स्क्रीन बंद करें।",
               "कमरा अँधेरा, शांत और ठंडा रखें; दिन में धूप और टहलना मदद करता है।",
               "डॉक्टर की सलाह के बिना नींद की गोली न लें। हफ़्तों तक नींद ठीक न हो, या ज़ोर से खर्राटे और दिन भर नींद आए, तो डॉक्टर को दिखाएँ।"],
    },
    "weight": {
        "keys": ["weight kam", "weight kaise", "vajan kam", "wajan kam", "wazan kam", "lose weight", "reduce weight", "weight loss tips",
                 "motapa kam", "pet kam", "वज़न कम", "वजन कम", "मोटापा कम"],
        "name": {"en": "Healthy weight loss", "hi": "सेहतमंद तरीके से वज़न कम करना", "hinglish": "Healthy tarike se weight kam karna"},
        "en": ["Aim for slow, steady weight loss through food and activity — not crash diets.",
               "Fill half your plate with vegetables; choose whole grains and dal; cut sugar, sweets, fried snacks and sugary drinks.",
               "Be active: brisk walking for about 150 minutes a week is a good start.",
               "Sleep well and avoid late-night eating. Talk to a doctor before any weight-loss pills."],
        "hi": ["खाने और व्यायाम से धीरे-धीरे वज़न कम करें — एकदम भूखे रहने वाली डाइट से नहीं।",
               "आधी थाली सब्ज़ियों से भरें; साबुत अनाज और दाल लें; चीनी, मिठाई, तले स्नैक्स और मीठे पेय कम करें।",
               "सक्रिय रहें: हफ़्ते में लगभग 150 मिनट तेज़ चलना अच्छी शुरुआत है।",
               "अच्छी नींद लें और देर रात खाने से बचें। वज़न कम करने की गोली से पहले डॉक्टर से बात करें।"],
    },
    "stress": {
        "keys": ["stress", "tension", "tanav", "anxiety", "ghabrahat", "तनाव", "चिंता"],
        "name": {"en": "Managing stress", "hi": "तनाव कम करना", "hinglish": "Stress kam karna"},
        "en": ["Try slow breathing: breathe in for a count of four and out for a count of six, for a few minutes.",
               "Stay active, keep a regular sleep routine and limit alcohol and tobacco.", "Talk to someone you trust about how you feel.",
               "If stress or low mood affects daily life, or you have thoughts of self-harm, call Tele-MANAS on 14416 (free, 24×7)."],
        "hi": ["धीमी साँस लें: चार गिनती तक साँस अंदर और छह गिनती तक बाहर, कुछ मिनट तक।",
               "सक्रिय रहें, नींद का समय नियमित रखें और शराब व तंबाकू कम करें।", "जिस पर भरोसा हो, उससे अपने मन की बात करें।",
               "अगर तनाव या उदासी रोज़मर्रा के काम पर असर डाले, या खुद को नुकसान पहुँचाने के विचार आएँ, तो Tele-MANAS 14416 पर कॉल करें (मुफ़्त, 24×7)।"],
    },
}


def find_health_topic(text: str) -> tuple[str, dict] | None:
    low = text.lower()
    for key, t in HEALTH_TOPICS.items():
        if any(re.search(r"(?<![a-zऀ-ॿ])" + re.escape(k) + r"(?![a-zऀ-ॿ])", low) for k in t["keys"]):
            return key, t
    return None
