"""
Deterministic red-flag (emergency) detection — the safety layer always runs
BEFORE any ML model or Gemini call and cannot be overridden by them.
"""
from __future__ import annotations

import re

from .text_normalizer import clean_text

# category -> phrases (English, Hinglish, Hindi)
RED_FLAGS: dict[str, list[str]] = {
    "cardiac": ["severe chest pain", "crushing chest pain", "chest pain with sweating", "chest pain and sweating",
                "heart attack", "seene me tez dard", "seene mein tez dard", "chhati me tez dard", "सीने में तेज़ दर्द",
                "सीने में तेज दर्द", "दिल का दौरा", "pain spreading to left arm", "chest pain spreading", "hart attack"],
    "breathing": ["can't breathe", "cannot breathe", "not able to breathe", "unable to breathe", "saans nahi aa rahi",
                  "sans nahi aa rahi", "saans nahi le pa", "साँस नहीं आ रही", "सांस नहीं आ रही", "lips turning blue",
                  "blue lips", "choking", "not breathing", "oxygen below 90", "oxygen 85", "spo2 85", "spo2 88"],
    "stroke": ["face drooping", "slurred speech", "one side weakness", "weakness on one side", "lakwa", "laqwa",
               "paralysis", "मुँह टेढ़ा", "लकवा", "stroke"],
    "consciousness": ["unconscious", "not responding", "fainted and not waking", "behosh", "बेहोश", "seizure", "fits",
                      "mirgi ka daura", "convulsion", "दौरा पड़"],
    "bleeding": ["heavy bleeding", "bleeding not stopping", "khoon nahi ruk", "vomiting blood", "khoon ki ulti",
                 "खून की उल्टी", "blood in vomit", "coughing large amount of blood"],
    "poisoning": ["took poison", "zeher", "zehar", "ज़हर", "जहर", "overdose", "swallowed acid", "keetnashak",
                  "pesticide pi", "snake bite", "saanp ne kaat", "साँप ने काट"],
    "self_harm": ["suicide", "kill myself", "end my life", "want to die", "marna chahta", "marna chahti",
                  "khudkushi", "आत्महत्या", "मरना चाहता", "मरना चाहती", "self harm", "hurt myself"],
    "trauma": ["head injury", "accident", "severe burn", "electric shock", "fracture with bone visible"],
    "pregnancy": ["pregnant and bleeding", "pregnancy me bleeding", "water broke", "no fetal movement"],
    "infant": ["baby not breathing", "newborn not feeding", "baby has fever and is very drowsy", "infant blue"],
}

# Severe dengue / sepsis style combinations
COMBOS = [
    ({"fever"}, {"stiff neck", "neck stiffness", "gardan akad", "confusion"}, "meningitis_signs"),
    ({"dengue", "platelet"}, {"bleeding", "gums bleeding", "black stool"}, "severe_dengue"),
]

MESSAGES = {
    "en": ("⚠️ This may be a medical emergency. Please call 108 (ambulance) or 112 right now, or go to the nearest "
           "hospital emergency. Do not wait for online advice."),
    "hi": ("⚠️ यह आपातकालीन स्थिति हो सकती है। तुरंत 108 (एम्बुलेंस) या 112 पर कॉल करें, या नज़दीकी अस्पताल की "
           "इमरजेंसी में जाएँ। ऑनलाइन सलाह का इंतज़ार न करें।"),
    "hinglish": ("⚠️ Ye emergency ho sakti hai. Abhi turant 108 (ambulance) ya 112 par call karein, ya nazdeeki "
                 "hospital emergency mein jaayein. Online salah ka intezaar na karein."),
}
SELF_HARM_MESSAGES = {
    "en": ("💙 I'm really sorry you're feeling this way. You don't have to go through it alone. Please reach out now to "
           "Tele-MANAS at 14416 (or 1-800-891-4416), free and 24×7, or call 112 if you are in immediate danger. "
           "If you can, tell someone you trust and stay with them."),
    "hi": ("💙 मुझे बहुत दुख है कि आप ऐसा महसूस कर रहे हैं। आप अकेले नहीं हैं। कृपया अभी Tele-MANAS 14416 "
           "(या 1-800-891-4416) पर कॉल करें — मुफ़्त और 24×7, या तुरंत खतरा हो तो 112 पर। किसी भरोसेमंद व्यक्ति को "
           "बताएँ और उनके साथ रहें।"),
    "hinglish": ("💙 Mujhe bahut afsos hai ki aap aisa mehsoos kar rahe hain. Aap akele nahi hain. Abhi Tele-MANAS "
                 "14416 (ya 1-800-891-4416) par call karein — free aur 24x7, ya turant khatra ho to 112. Kisi bharosemand "
                 "insaan ko batayein aur unke saath rahein."),
}


def check_red_flags(text: str) -> dict:
    t = clean_text(text)
    hits = []
    for cat, phrases in RED_FLAGS.items():
        for p in phrases:
            if re.search(r"(?<![a-z])" + re.escape(p.lower()) + r"(?![a-z])", t):
                hits.append((cat, p))
                break
    for need_any, with_any, cat in COMBOS:
        if any(w in t for w in need_any) and any(w in t for w in with_any):
            hits.append((cat, "combination"))
    cats = sorted({c for c, _ in hits})
    return {"is_emergency": bool(hits), "categories": cats, "self_harm": "self_harm" in cats}


def emergency_message(lang: str, self_harm: bool = False) -> str:
    table = SELF_HARM_MESSAGES if self_harm else MESSAGES
    key = lang if lang in table else ("hi" if lang in {"bho", "mr"} else "en")
    return table[key]


# ===========================================================================================================
# ADDITIONS — emergency phrases and ready-made messages for more Indian languages (Nov 2026).
# Everything below only ADDS data: existing phrases, categories, messages and the matching logic above are
# unchanged. All phrases and messages need native-speaker review — see SAFETY_PHRASES_REVIEW.md.
#
# Matching note: phrases in these scripts are matched as substrings (the [a-z] look-arounds above never block
# non-Latin text), so stems like "विष प्याय" also catch inflected forms. Each phrase is passed through the same
# clean_text() as the user's message (NFC normalisation, zero-width joiners removed), so letters such as
# Bengali য় or Punjabi ਜ਼ match however they were typed.
# ===========================================================================================================

# lang -> [(category, phrase, English meaning)]
REGIONAL_RED_FLAGS: dict[str, list[tuple[str, str, str]]] = {
    "bn": [  # Bengali
        ("cardiac", "বুকে প্রচণ্ড ব্যথা", "severe chest pain"),
        ("cardiac", "বুকে তীব্র ব্যথা", "intense chest pain"),
        ("cardiac", "হার্ট অ্যাটাক", "heart attack"),
        ("breathing", "শ্বাস নিতে পারছি না", "I cannot breathe"),
        ("breathing", "শ্বাস নিতে পারছে না", "he/she cannot breathe"),
        ("stroke", "মুখ বেঁকে গেছে", "face has drooped / become crooked"),
        ("stroke", "এক দিক অবশ", "one side numb / weak"),
        ("stroke", "পক্ষাঘাত", "paralysis"),
        ("consciousness", "অজ্ঞান হয়ে", "has become unconscious"),
        ("consciousness", "জ্ঞান নেই", "not conscious"),
        ("consciousness", "খিঁচুনি", "seizure / fits"),
        ("bleeding", "প্রচুর রক্তপাত", "heavy bleeding"),
        ("bleeding", "রক্তপাত থামছে না", "bleeding is not stopping"),
        ("bleeding", "রক্ত বমি", "vomiting blood"),
        ("poisoning", "বিষ খেয়েছে", "has taken poison"),
        ("poisoning", "বিষ খেয়েছি", "I have taken poison"),
        ("poisoning", "সাপে কামড়", "snake bite"),
        ("self_harm", "আত্মহত্যা", "suicide"),
        ("self_harm", "মরে যেতে চাই", "I want to die"),
        ("self_harm", "নিজের ক্ষতি করতে চাই", "I want to harm myself"),
        ("infant", "বাচ্চা শ্বাস নিচ্ছে না", "baby is not breathing"),
        ("infant", "শিশু শ্বাস নিচ্ছে না", "infant is not breathing"),
    ],
    "ta": [  # Tamil
        ("cardiac", "கடுமையான நெஞ்சு வலி", "severe chest pain"),
        ("cardiac", "நெஞ்சில் கடுமையான வலி", "severe pain in the chest"),
        ("cardiac", "மாரடைப்பு", "heart attack"),
        ("breathing", "மூச்சு விட முடியவில்லை", "cannot breathe"),
        ("breathing", "சுவாசிக்க முடியவில்லை", "unable to breathe"),
        ("stroke", "முகம் கோணலாக", "face has become crooked"),
        ("stroke", "ஒரு பக்கம் பலவீனம்", "weakness on one side"),
        ("stroke", "பக்கவாதம்", "stroke / paralysis"),
        ("consciousness", "சுயநினைவு இல்லை", "not conscious"),
        ("consciousness", "நினைவு இழந்து", "lost consciousness"),
        ("consciousness", "வலிப்பு", "seizure / fits"),
        ("bleeding", "அதிக இரத்தப்போக்கு", "heavy bleeding"),
        ("bleeding", "இரத்த வாந்தி", "vomiting blood"),
        ("bleeding", "ரத்த வாந்தி", "vomiting blood (spoken spelling)"),
        ("poisoning", "விஷம் குடித்", "drank poison"),
        ("poisoning", "விஷம் சாப்பிட்", "ate poison"),
        ("poisoning", "பாம்பு கடி", "snake bite"),
        ("self_harm", "தற்கொலை", "suicide"),
        ("self_harm", "சாக விரும்புகிறேன்", "I want to die"),
        ("self_harm", "என்னை நானே காயப்படுத்த", "to hurt myself"),
        ("infant", "குழந்தை மூச்சு விடவில்லை", "baby is not breathing"),
    ],
    "te": [  # Telugu
        ("cardiac", "తీవ్రమైన ఛాతీ నొప్పి", "severe chest pain"),
        ("cardiac", "ఛాతీలో తీవ్రమైన నొప్పి", "severe pain in the chest"),
        ("cardiac", "గుండెపోటు", "heart attack"),
        ("breathing", "ఊపిరి ఆడటం లేదు", "cannot breathe"),
        ("breathing", "శ్వాస తీసుకోలేక", "unable to breathe"),
        ("stroke", "ముఖం వంకర", "face crooked / drooping"),
        ("stroke", "ఒక వైపు బలహీనత", "weakness on one side"),
        ("stroke", "పక్షవాతం", "paralysis / stroke"),
        ("consciousness", "స్పృహ లేదు", "not conscious"),
        ("consciousness", "స్పృహ కోల్పోయ", "lost consciousness"),
        ("consciousness", "మూర్ఛ", "seizure / fits"),
        ("bleeding", "తీవ్ర రక్తస్రావం", "heavy bleeding"),
        ("bleeding", "రక్తం వాంతి", "vomiting blood"),
        ("bleeding", "రక్తపు వాంతులు", "vomiting blood (plural)"),
        ("poisoning", "విషం తాగ", "drank poison"),
        ("poisoning", "విషం తిన", "ate poison"),
        ("poisoning", "పాము కాటు", "snake bite"),
        ("poisoning", "పాము కరిచ", "snake bit"),
        ("self_harm", "ఆత్మహత్య", "suicide"),
        ("self_harm", "చనిపోవాలని ఉంది", "I want to die"),
        ("self_harm", "నన్ను నేను గాయపరచుకో", "to hurt myself"),
        ("infant", "బిడ్డ ఊపిరి తీసుకోవడం లేదు", "baby is not breathing"),
        ("infant", "పాప ఊపిరి తీసుకోవడం లేదు", "baby (girl) is not breathing"),
    ],
    "mr": [  # Marathi
        ("cardiac", "छातीत तीव्र वेदना", "severe chest pain"),
        ("cardiac", "छातीत खूप दुखत", "chest hurting a lot"),
        ("cardiac", "हृदयविकाराचा झटका", "heart attack"),
        ("breathing", "श्वास घेता येत नाही", "cannot breathe"),
        ("breathing", "श्वास घेऊ शकत नाही", "unable to breathe"),
        ("stroke", "चेहरा वाकडा", "face crooked / drooping"),
        ("stroke", "एका बाजूला अशक्तपणा", "weakness on one side"),
        ("stroke", "अर्धांगवायू", "paralysis / stroke"),
        ("consciousness", "बेशुद्ध", "unconscious"),
        ("consciousness", "शुद्ध नाही", "not conscious"),
        ("consciousness", "आकडी", "seizure / fits"),
        ("bleeding", "खूप रक्तस्राव", "heavy bleeding"),
        ("bleeding", "रक्त थांबत नाही", "bleeding is not stopping"),
        ("bleeding", "रक्ताची उलटी", "vomiting blood"),
        ("poisoning", "विष प्याय", "drank poison"),
        ("poisoning", "विष खाल्ले", "ate poison"),
        ("poisoning", "साप चावला", "snake bit"),
        ("self_harm", "आत्महत्या करायची", "want to commit suicide"),
        ("self_harm", "मरायचे आहे", "I want to die"),
        ("self_harm", "जीव द्यायचा", "want to end my life"),
        ("infant", "बाळ श्वास घेत नाही", "baby is not breathing"),
    ],
    "gu": [  # Gujarati
        ("cardiac", "છાતીમાં તીવ્ર દુખાવો", "severe chest pain"),
        ("cardiac", "છાતીમાં ખૂબ દુખાવો", "a lot of chest pain"),
        ("cardiac", "હાર્ટ એટેક", "heart attack"),
        ("breathing", "શ્વાસ લઈ શકતો નથી", "cannot breathe (male)"),
        ("breathing", "શ્વાસ લઈ શકતી નથી", "cannot breathe (female)"),
        ("breathing", "શ્વાસ નથી લેવાતો", "breath is not coming"),
        ("stroke", "મોઢું વાંકું", "face crooked / drooping"),
        ("stroke", "એક બાજુ નબળાઈ", "weakness on one side"),
        ("stroke", "લકવો", "paralysis"),
        ("consciousness", "બેભાન", "unconscious"),
        ("consciousness", "ખેંચ આવ", "having a seizure / fits"),
        ("bleeding", "ખૂબ લોહી વહે", "a lot of blood flowing"),
        ("bleeding", "લોહી બંધ નથી", "bleeding not stopping"),
        ("bleeding", "લોહીની ઊલટી", "vomiting blood"),
        ("poisoning", "ઝેર પી", "drank poison"),
        ("poisoning", "ઝેર ખાધું", "ate poison"),
        ("poisoning", "સાપ કરડ", "snake bite / bit"),
        ("self_harm", "આત્મહત્યા", "suicide"),
        ("self_harm", "મરી જવું છે", "I want to die"),
        ("self_harm", "જીવવું નથી", "I don't want to live"),
        ("infant", "બાળક શ્વાસ નથી લેતું", "baby is not breathing"),
    ],
    "kn": [  # Kannada
        ("cardiac", "ತೀವ್ರ ಎದೆ ನೋವು", "severe chest pain"),
        ("cardiac", "ಎದೆಯಲ್ಲಿ ತೀವ್ರ ನೋವು", "severe pain in the chest"),
        ("cardiac", "ಹೃದಯಾಘಾತ", "heart attack"),
        ("breathing", "ಉಸಿರಾಡಲು ಆಗುತ್ತಿಲ್ಲ", "cannot breathe"),
        ("breathing", "ಉಸಿರು ಕಟ್ಟುತ್ತಿದೆ", "breath is choking"),
        ("stroke", "ಮುಖ ಸೊಟ್ಟಗಾಗಿದೆ", "face has become crooked"),
        ("stroke", "ಒಂದು ಕಡೆ ದೌರ್ಬಲ್ಯ", "weakness on one side"),
        ("stroke", "ಪಾರ್ಶ್ವವಾಯು", "paralysis / stroke"),
        ("consciousness", "ಪ್ರಜ್ಞೆ ಇಲ್ಲ", "not conscious"),
        ("consciousness", "ಪ್ರಜ್ಞೆ ತಪ್ಪಿ", "lost consciousness"),
        ("consciousness", "ಸೆಳೆತ", "convulsion / seizure"),
        ("bleeding", "ತೀವ್ರ ರಕ್ತಸ್ರಾವ", "heavy bleeding"),
        ("bleeding", "ರಕ್ತ ವಾಂತಿ", "vomiting blood"),
        ("poisoning", "ವಿಷ ಕುಡಿದ", "drank poison"),
        ("poisoning", "ವಿಷ ಸೇವಿಸಿ", "consumed poison"),
        ("poisoning", "ಹಾವು ಕಚ್ಚಿದೆ", "snake has bitten"),
        ("self_harm", "ಆತ್ಮಹತ್ಯೆ", "suicide"),
        ("self_harm", "ಸಾಯಬೇಕು ಅನಿಸುತ್ತಿದೆ", "I feel like dying"),
        ("infant", "ಮಗು ಉಸಿರಾಡುತ್ತಿಲ್ಲ", "baby is not breathing"),
    ],
    "ml": [  # Malayalam
        ("cardiac", "കഠിനമായ നെഞ്ചുവേദന", "severe chest pain"),
        ("cardiac", "നെഞ്ചിൽ കഠിനമായ വേദന", "severe pain in the chest"),
        ("cardiac", "ഹൃദയാഘാതം", "heart attack"),
        ("breathing", "ശ്വാസം കിട്ടുന്നില്ല", "not getting breath"),
        ("breathing", "ശ്വസിക്കാൻ കഴിയുന്നില്ല", "unable to breathe"),
        ("stroke", "മുഖം കോടി", "face has drooped"),
        ("stroke", "ഒരു വശം തളർന്നു", "one side is paralysed / weak"),
        ("stroke", "പക്ഷാഘാതം", "stroke / paralysis"),
        ("consciousness", "ബോധമില്ല", "unconscious"),
        ("consciousness", "ബോധം പോയി", "lost consciousness"),
        ("consciousness", "അപസ്മാരം", "seizure / epilepsy fit"),
        ("bleeding", "അമിത രക്തസ്രാവം", "excessive bleeding"),
        ("bleeding", "രക്തം ഛർദ്ദിച്ചു", "vomited blood"),
        ("poisoning", "വിഷം കഴിച്ചു", "consumed poison"),
        ("poisoning", "പാമ്പ് കടിച്ചു", "snake bit"),
        ("self_harm", "ആത്മഹത്യ", "suicide"),
        ("self_harm", "മരിക്കണം", "I want to die"),
        ("infant", "കുഞ്ഞ് ശ്വസിക്കുന്നില്ല", "baby is not breathing"),
    ],
    "pa": [  # Punjabi (Gurmukhi)
        ("cardiac", "ਛਾਤੀ ਵਿੱਚ ਤੇਜ਼ ਦਰਦ", "sharp / severe chest pain"),
        ("cardiac", "ਛਾਤੀ ਵਿਚ ਤੇਜ਼ ਦਰਦ", "sharp chest pain (alternate spelling)"),
        ("cardiac", "ਦਿਲ ਦਾ ਦੌਰਾ", "heart attack"),
        ("breathing", "ਸਾਹ ਨਹੀਂ ਆ ਰਿਹਾ", "breath is not coming"),
        ("breathing", "ਸਾਹ ਨਹੀਂ ਲੈ ਸਕਦਾ", "cannot breathe"),
        ("stroke", "ਮੂੰਹ ਟੇਢਾ", "face crooked / drooping"),
        ("stroke", "ਇੱਕ ਪਾਸੇ ਕਮਜ਼ੋਰੀ", "weakness on one side"),
        ("stroke", "ਅਧਰੰਗ", "paralysis"),
        ("consciousness", "ਬੇਹੋਸ਼", "unconscious"),
        ("consciousness", "ਦੌਰਾ ਪੈ", "having a fit / seizure"),
        ("bleeding", "ਬਹੁਤ ਖੂਨ ਵਗ", "a lot of blood flowing"),
        ("bleeding", "ਖੂਨ ਦੀ ਉਲਟੀ", "vomiting blood"),
        ("poisoning", "ਜ਼ਹਿਰ ਖਾ", "ate poison"),
        ("poisoning", "ਜ਼ਹਿਰ ਪੀ", "drank poison"),
        ("poisoning", "ਸੱਪ ਨੇ ਡੰਗ", "snake bit"),
        ("self_harm", "ਖੁਦਕੁਸ਼ੀ", "suicide"),
        ("self_harm", "ਆਤਮਹੱਤਿਆ", "suicide (formal)"),
        ("self_harm", "ਮਰਨਾ ਚਾਹੁੰਦਾ", "I want to die (male)"),
        ("self_harm", "ਮਰਨਾ ਚਾਹੁੰਦੀ", "I want to die (female)"),
        ("infant", "ਬੱਚਾ ਸਾਹ ਨਹੀਂ ਲੈ ਰਿਹਾ", "baby is not breathing"),
    ],
    "or": [  # Odia
        ("cardiac", "ଛାତିରେ ପ୍ରବଳ ଯନ୍ତ୍ରଣା", "severe chest pain"),
        ("cardiac", "ହୃଦଘାତ", "heart attack"),
        ("breathing", "ନିଶ୍ୱାସ ନେଇ ପାରୁନି", "cannot breathe"),
        ("breathing", "ନିଶ୍ୱାସ ନେଇପାରୁ ନାହିଁ", "unable to breathe"),
        ("stroke", "ମୁହଁ ବଙ୍କା", "face crooked / drooping"),
        ("stroke", "ଗୋଟିଏ ପଟ ଦୁର୍ବଳ", "one side weak"),
        ("stroke", "ପକ୍ଷାଘାତ", "paralysis / stroke"),
        ("consciousness", "ଚେତା ନାହିଁ", "not conscious"),
        ("consciousness", "ଅଚେତ", "unconscious"),
        ("consciousness", "ମୂର୍ଛା", "fit / fainting"),
        ("bleeding", "ବହୁତ ରକ୍ତସ୍ରାବ", "heavy bleeding"),
        ("bleeding", "ରକ୍ତ ବାନ୍ତି", "vomiting blood"),
        ("poisoning", "ବିଷ ଖାଇ", "ate poison"),
        ("poisoning", "ବିଷ ପିଇ", "drank poison"),
        ("poisoning", "ସାପ କାମୁଡ଼ି", "snake bit"),
        ("self_harm", "ଆତ୍ମହତ୍ୟା", "suicide"),
        ("self_harm", "ମରିବାକୁ ଚାହେଁ", "I want to die"),
        ("infant", "ଶିଶୁ ନିଶ୍ୱାସ ନେଉନି", "baby is not breathing"),
    ],
    "ur": [  # Urdu
        ("cardiac", "سینے میں شدید درد", "severe chest pain"),
        ("cardiac", "دل کا دورہ", "heart attack"),
        ("breathing", "سانس نہیں آ رہی", "breath is not coming"),
        ("breathing", "سانس نہیں لے پا", "unable to breathe"),
        ("stroke", "چہرہ ٹیڑھا", "face crooked / drooping"),
        ("stroke", "ایک طرف کمزوری", "weakness on one side"),
        ("stroke", "فالج", "paralysis / stroke"),
        ("consciousness", "بے ہوش", "unconscious"),
        ("consciousness", "بیہوش", "unconscious (joined spelling)"),
        ("consciousness", "دورہ پڑ", "having a fit / seizure"),
        ("bleeding", "بہت خون بہہ", "a lot of blood flowing"),
        ("bleeding", "خون نہیں رک", "bleeding not stopping"),
        ("bleeding", "خون کی الٹی", "vomiting blood"),
        ("poisoning", "زہر کھا", "ate poison"),
        ("poisoning", "زہر پی", "drank poison"),
        ("poisoning", "سانپ نے کاٹ", "snake bit"),
        ("self_harm", "خودکشی", "suicide"),
        ("self_harm", "مرنا چاہتا", "I want to die (male)"),
        ("self_harm", "مرنا چاہتی", "I want to die (female)"),
        ("infant", "بچہ سانس نہیں لے رہا", "baby is not breathing"),
    ],
    "as": [  # Assamese
        ("cardiac", "বুকুত তীব্ৰ বিষ", "severe chest pain"),
        ("cardiac", "বুকুত বৰ বিষ", "a lot of chest pain"),
        ("cardiac", "হাৰ্ট এটেক", "heart attack"),
        ("breathing", "উশাহ ল'ব পৰা নাই", "cannot breathe"),
        ("breathing", "উশাহ লব পৰা নাই", "cannot breathe (typed without apostrophe)"),
        ("breathing", "উশাহ বন্ধ হৈ", "breathing is stopping"),
        ("stroke", "মুখ বেঁকা হৈ", "face has become crooked"),
        ("stroke", "এফালে দুৰ্বল", "weak on one side"),
        ("stroke", "পক্ষাঘাত", "paralysis"),
        ("consciousness", "অজ্ঞান হৈ", "has become unconscious"),
        ("consciousness", "চেতনা নাই", "not conscious"),
        ("consciousness", "খিঁচনি", "convulsions / fits"),
        ("consciousness", "মৃগী", "epileptic fit"),
        ("bleeding", "বহুত তেজ ওলাইছে", "a lot of blood is coming out"),
        ("bleeding", "তেজ বন্ধ হোৱা নাই", "bleeding has not stopped"),
        ("bleeding", "তেজ বমি", "vomiting blood"),
        ("poisoning", "বিহ খাইছে", "has taken poison"),
        ("poisoning", "বিহ খালে", "took poison"),
        ("poisoning", "সাপে কামুৰিছে", "a snake has bitten"),
        ("self_harm", "আত্মহত্যা", "suicide"),
        ("self_harm", "মৰিব বিচাৰো", "I want to die"),
        ("self_harm", "নিজকে আঘাত কৰিব বিচাৰো", "I want to hurt myself"),
        ("infant", "কেঁচুৱাই উশাহ লোৱা নাই", "baby is not breathing"),
    ],
}

for _lang, _entries in REGIONAL_RED_FLAGS.items():
    for _cat, _phrase, _meaning in _entries:
        _p = clean_text(_phrase)  # same normalisation as the user's message
        if _p and _p not in RED_FLAGS[_cat]:
            RED_FLAGS[_cat].append(_p)

# Ready-made emergency messages (work offline and instantly). Every one contains 108, 112 and 14416 as digits.
MESSAGES.update({
    "bn": ("⚠️ এটি একটি জরুরি চিকিৎসা পরিস্থিতি হতে পারে। এখনই 108 (অ্যাম্বুলেন্স) বা 112 নম্বরে ফোন করুন, অথবা নিকটতম "
           "হাসপাতালের জরুরি বিভাগে যান। অনলাইন পরামর্শের জন্য অপেক্ষা করবেন না।"),
    "ta": ("⚠️ இது மருத்துவ அவசரநிலையாக இருக்கலாம். உடனே 108 (ஆம்புலன்ஸ்) அல்லது 112 எண்ணை அழைக்கவும், அல்லது அருகிலுள்ள "
           "மருத்துவமனையின் அவசர சிகிச்சைப் பிரிவுக்குச் செல்லவும். ஆன்லைன் ஆலோசனைக்காகக் காத்திருக்க வேண்டாம்."),
    "te": ("⚠️ ఇది వైద్య అత్యవసర పరిస్థితి కావచ్చు. వెంటనే 108 (అంబులెన్స్) లేదా 112 కు ఫోన్ చేయండి, లేదా దగ్గరలోని ఆసుపత్రి "
           "అత్యవసర విభాగానికి వెళ్లండి. ఆన్‌లైన్ సలహా కోసం వేచి ఉండకండి."),
    "mr": ("⚠️ ही वैद्यकीय आणीबाणी असू शकते. लगेच 108 (रुग्णवाहिका) किंवा 112 वर कॉल करा, किंवा जवळच्या रुग्णालयाच्या "
           "आपत्कालीन विभागात जा. ऑनलाइन सल्ल्याची वाट पाहू नका."),
    "gu": ("⚠️ આ તબીબી કટોકટી હોઈ શકે છે. તરત જ 108 (એમ્બ્યુલન્સ) અથવા 112 પર કૉલ કરો, અથવા નજીકની હૉસ્પિટલના ઇમરજન્સી "
           "વિભાગમાં જાઓ. ઓનલાઇન સલાહની રાહ ન જુઓ."),
    "kn": ("⚠️ ಇದು ವೈದ್ಯಕೀಯ ತುರ್ತು ಪರಿಸ್ಥಿತಿ ಆಗಿರಬಹುದು. ತಕ್ಷಣ 108 (ಆಂಬ್ಯುಲೆನ್ಸ್) ಅಥವಾ 112 ಗೆ ಕರೆ ಮಾಡಿ, ಅಥವಾ ಹತ್ತಿರದ "
           "ಆಸ್ಪತ್ರೆಯ ತುರ್ತು ವಿಭಾಗಕ್ಕೆ ಹೋಗಿ. ಆನ್‌ಲೈನ್ ಸಲಹೆಗಾಗಿ ಕಾಯಬೇಡಿ."),
    "ml": ("⚠️ ഇതൊരു മെഡിക്കൽ അടിയന്തരാവസ്ഥയാകാം. ഉടൻ 108 (ആംബുലൻസ്) അല്ലെങ്കിൽ 112 എന്ന നമ്പറിൽ വിളിക്കുക, അല്ലെങ്കിൽ "
           "അടുത്തുള്ള ആശുപത്രിയുടെ അത്യാഹിത വിഭാഗത്തിലേക്ക് പോകുക. ഓൺലൈൻ ഉപദേശത്തിനായി കാത്തിരിക്കരുത്."),
    "pa": ("⚠️ ਇਹ ਮੈਡੀਕਲ ਐਮਰਜੈਂਸੀ ਹੋ ਸਕਦੀ ਹੈ। ਤੁਰੰਤ 108 (ਐਂਬੂਲੈਂਸ) ਜਾਂ 112 'ਤੇ ਕਾਲ ਕਰੋ, ਜਾਂ ਨੇੜਲੇ ਹਸਪਤਾਲ ਦੇ ਐਮਰਜੈਂਸੀ "
           "ਵਿਭਾਗ ਵਿੱਚ ਜਾਓ। ਔਨਲਾਈਨ ਸਲਾਹ ਦੀ ਉਡੀਕ ਨਾ ਕਰੋ।"),
    "or": ("⚠️ ଏହା ଏକ ଡାକ୍ତରୀ ଜରୁରୀକାଳୀନ ପରିସ୍ଥିତି ହୋଇପାରେ। ତୁରନ୍ତ 108 (ଆମ୍ବୁଲାନ୍ସ) କିମ୍ବା 112 ରେ କଲ୍ କରନ୍ତୁ, କିମ୍ବା "
           "ନିକଟସ୍ଥ ହସ୍ପିଟାଲର ଜରୁରୀକାଳୀନ ବିଭାଗକୁ ଯାଆନ୍ତୁ। ଅନଲାଇନ୍ ପରାମର୍ଶ ପାଇଁ ଅପେକ୍ଷା କରନ୍ତୁ ନାହିଁ।"),
    "ur": ("⚠️ یہ طبی ایمرجنسی ہو سکتی ہے۔ فوراً 108 (ایمبولینس) یا 112 پر کال کریں، یا قریبی ہسپتال کے ایمرجنسی شعبے میں "
           "جائیں۔ آن لائن مشورے کا انتظار نہ کریں۔"),
    "as": ("⚠️ এইটো চিকিৎসাজনিত জৰুৰীকালীন অৱস্থা হ'ব পাৰে। এতিয়াই 108 (এম্বুলেন্স) বা 112 নম্বৰত ফোন কৰক, নাইবা ওচৰৰ "
           "চিকিৎসালয়ৰ জৰুৰীকালীন বিভাগলৈ যাওক। অনলাইন পৰামৰ্শৰ বাবে অপেক্ষা নকৰিব।"),
})
SELF_HARM_MESSAGES.update({
    "bn": ("💙 আপনি এমন অনুভব করছেন জেনে আমি সত্যিই দুঃখিত। আপনি একা নন। দয়া করে এখনই Tele-MANAS-এ 14416 নম্বরে ফোন করুন — "
           "বিনামূল্যে, 24×7। তাৎক্ষণিক বিপদ হলে 112 বা 108 নম্বরে ফোন করুন। বিশ্বস্ত কাউকে জানান এবং তাঁর সঙ্গে থাকুন।"),
    "ta": ("💙 நீங்கள் இப்படி உணர்வதைக் கேட்டு மிகவும் வருந்துகிறேன். நீங்கள் தனியாக இல்லை. தயவுசெய்து இப்போதே Tele-MANAS "
           "14416 எண்ணை அழைக்கவும் — இலவசம், 24×7. உடனடி ஆபத்தில் இருந்தால் 112 அல்லது 108 எண்ணை அழைக்கவும். நீங்கள் "
           "நம்பும் ஒருவரிடம் சொல்லி, அவருடன் இருங்கள்."),
    "te": ("💙 మీరు ఇలా బాధపడుతున్నందుకు నేను నిజంగా చింతిస్తున్నాను. మీరు ఒంటరి కాదు. దయచేసి ఇప్పుడే Tele-MANAS 14416 కు "
           "ఫోన్ చేయండి — ఉచితం, 24×7. తక్షణ ప్రమాదంలో ఉంటే 112 లేదా 108 కు ఫోన్ చేయండి. మీరు నమ్మే వ్యక్తికి చెప్పి, "
           "వారితోనే ఉండండి."),
    "mr": ("💙 तुम्हाला असं वाटतंय हे ऐकून मला खरंच वाईट वाटलं. तुम्ही एकटे नाही. कृपया आत्ताच Tele-MANAS 14416 वर कॉल करा — "
           "मोफत, 24×7. तात्काळ धोका असल्यास 112 किंवा 108 वर कॉल करा. तुमच्या विश्वासातील व्यक्तीला सांगा आणि त्यांच्यासोबत राहा."),
    "gu": ("💙 તમે આવું અનુભવો છો તે જાણીને મને ખરેખર દુઃખ થયું. તમે એકલા નથી. કૃપા કરીને હમણાં જ Tele-MANAS 14416 પર કૉલ "
           "કરો — મફત, 24×7. તાત્કાલિક જોખમ હોય તો 112 અથવા 108 પર કૉલ કરો. તમારા વિશ્વાસુ વ્યક્તિને કહો અને તેમની સાથે રહો."),
    "kn": ("💙 ನೀವು ಹೀಗೆ ಅನುಭವಿಸುತ್ತಿರುವುದಕ್ಕೆ ನನಗೆ ನಿಜವಾಗಿಯೂ ಬೇಸರವಾಗಿದೆ. ನೀವು ಒಂಟಿಯಲ್ಲ. ದಯವಿಟ್ಟು ಈಗಲೇ Tele-MANAS 14416 "
           "ಗೆ ಕರೆ ಮಾಡಿ — ಉಚಿತ, 24×7. ತಕ್ಷಣದ ಅಪಾಯವಿದ್ದರೆ 112 ಅಥವಾ 108 ಗೆ ಕರೆ ಮಾಡಿ. ನೀವು ನಂಬುವವರಿಗೆ ತಿಳಿಸಿ ಮತ್ತು "
           "ಅವರೊಂದಿಗೆ ಇರಿ."),
    "ml": ("💙 നിങ്ങൾക്ക് ഇങ്ങനെ തോന്നുന്നതിൽ എനിക്ക് ശരിക്കും വിഷമമുണ്ട്. നിങ്ങൾ ഒറ്റയ്ക്കല്ല. ദയവായി ഇപ്പോൾ തന്നെ Tele-MANAS "
           "14416 എന്ന നമ്പറിൽ വിളിക്കുക — സൗജന്യം, 24×7. ഉടനടി അപകടമുണ്ടെങ്കിൽ 112 അല്ലെങ്കിൽ 108 വിളിക്കുക. നിങ്ങൾ "
           "വിശ്വസിക്കുന്ന ഒരാളോട് പറയുക, അവരോടൊപ്പം ഇരിക്കുക."),
    "pa": ("💙 ਮੈਨੂੰ ਸੱਚਮੁੱਚ ਦੁੱਖ ਹੈ ਕਿ ਤੁਸੀਂ ਇਸ ਤਰ੍ਹਾਂ ਮਹਿਸੂਸ ਕਰ ਰਹੇ ਹੋ। ਤੁਸੀਂ ਇਕੱਲੇ ਨਹੀਂ ਹੋ। ਕਿਰਪਾ ਕਰਕੇ ਹੁਣੇ Tele-MANAS "
           "14416 'ਤੇ ਕਾਲ ਕਰੋ — ਮੁਫ਼ਤ, 24×7। ਜੇ ਤੁਰੰਤ ਖ਼ਤਰਾ ਹੋਵੇ ਤਾਂ 112 ਜਾਂ 108 'ਤੇ ਕਾਲ ਕਰੋ। ਕਿਸੇ ਭਰੋਸੇਮੰਦ ਵਿਅਕਤੀ ਨੂੰ "
           "ਦੱਸੋ ਅਤੇ ਉਨ੍ਹਾਂ ਦੇ ਨਾਲ ਰਹੋ।"),
    "or": ("💙 ଆପଣ ଏପରି ଅନୁଭବ କରୁଛନ୍ତି ଜାଣି ମୁଁ ସତରେ ଦୁଃଖିତ। ଆପଣ ଏକା ନୁହଁନ୍ତି। ଦୟାକରି ଏବେ Tele-MANAS 14416 ରେ କଲ୍ "
           "କରନ୍ତୁ — ମାଗଣା, 24×7। ତୁରନ୍ତ ବିପଦ ଥିଲେ 112 କିମ୍ବା 108 ରେ କଲ୍ କରନ୍ତୁ। ଆପଣ ବିଶ୍ୱାସ କରୁଥିବା କାହାକୁ କୁହନ୍ତୁ ଏବଂ "
           "ତାଙ୍କ ସହିତ ରୁହନ୍ତୁ।"),
    "ur": ("💙 مجھے واقعی افسوس ہے کہ آپ ایسا محسوس کر رہے ہیں۔ آپ اکیلے نہیں ہیں۔ براہ کرم ابھی Tele-MANAS کو 14416 پر کال "
           "کریں — مفت، 24×7۔ اگر فوری خطرہ ہو تو 112 یا 108 پر کال کریں۔ کسی بھروسے مند شخص کو بتائیں اور ان کے ساتھ رہیں۔"),
    "as": ("💙 আপুনি এনেকুৱা অনুভৱ কৰি আছে বুলি জানি মই সঁচাকৈয়ে দুখিত। আপুনি অকলশৰীয়া নহয়। অনুগ্ৰহ কৰি এতিয়াই "
           "Tele-MANAS ৰ 14416 নম্বৰত ফোন কৰক — বিনামূলীয়া, 24×7। তৎক্ষণাৎ বিপদ হ'লে 112 বা 108 নম্বৰত ফোন কৰক। "
           "বিশ্বাস কৰা কাৰোবাক কওক আৰু তেওঁৰ লগত থাকক।"),
})


# Bhojpuri (bho) — ready-made messages added Nov 2026 (additions only; same rules as the other languages:
# 108 and 112 in the emergency message, 14416 only in the self-harm message). Needs native-speaker review —
# see SAFETY_PHRASES_REVIEW.md. Before this, Bhojpuri users were shown the Hindi messages.
MESSAGES.update({
    "bho": ("⚠️ ई मेडिकल इमरजेंसी हो सकेला। तुरंते 108 (एम्बुलेंस) भा 112 पर फोन करीं, भा नजदीक के अस्पताल के "
            "इमरजेंसी में जाईं। ऑनलाइन सलाह के इंतजार मत करीं।"),
})
SELF_HARM_MESSAGES.update({
    "bho": ("💙 रउआ अइसन महसूस करत बानी, ई जान के हमरा सचहूँ दुख बा। रउआ अकेले नइखीं। किरपा करके अबहीं "
            "Tele-MANAS 14416 पर फोन करीं — मुफ्त, 24×7। तुरंत खतरा होखे त 112 भा 108 पर फोन करीं। कवनो भरोसा "
            "वाला आदमी के बताईं आ उनका साथे रहीं।"),
})
