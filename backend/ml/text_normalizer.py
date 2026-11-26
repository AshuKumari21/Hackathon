"""
Multilingual text processing for SwasthyaSaaS (fully offline).

* detect_language(text)   -> 'hi' | 'hinglish' | 'en' | 'pa' | 'bn' | 'ta' | 'te' | ... (script based)
* normalize_symptom_text  -> lower-cased English text where symptom phrases are mapped to their English
                             equivalent: Hindi / Hinglish (lexicon below) and the other app languages
                             (translated symptom phrases + everyday words, backend/knowledge/i18n/).

The lexicon is ordered longest-phrase-first so that multi-word phrases
("sir mein dard") are replaced before single words ("dard").
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Script ranges for Indian languages
# ---------------------------------------------------------------------------
SCRIPT_RANGES = {
    "hi": (0x0900, 0x097F),   # Devanagari (Hindi / Marathi / Bhojpuri)
    "bn": (0x0980, 0x09FF),   # Bengali / Assamese
    "pa": (0x0A00, 0x0A7F),   # Gurmukhi
    "gu": (0x0A80, 0x0AFF),
    "or": (0x0B00, 0x0B7F),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
    "kn": (0x0C80, 0x0CFF),
    "ml": (0x0D00, 0x0D7F),
    "ur": (0x0600, 0x06FF),   # Arabic script (Urdu)
}

# Common roman-Hindi function words. If enough of these appear in a Latin-script
# message, the message is treated as Hinglish (code-mixed).
HINGLISH_MARKERS = {
    "hai", "hain", "ho", "raha", "rahi", "rahe", "mujhe", "mera", "meri", "mere", "mein", "me",
    "ka", "ki", "ke", "ko", "se", "aur", "bhi", "nahi", "nahin", "kya", "kaise", "kyun", "kab",
    "bahut", "bohot", "bht", "thoda", "zyada", "jyada", "din", "dino", "raat", "subah", "sath",
    "saath", "lag", "lagta", "lagti", "ho gaya", "hua", "hui", "kuch", "koi", "abhi", "kal",
    "dard", "bukhar", "khansi", "ulti", "dawa", "dawai", "batao", "bataiye", "karu", "karun",
    "kare", "karna", "chahiye", "wala", "wali", "pet", "sir", "sar", "gala", "aankh", "ji",
    "namaste", "doctor sahab", "theek", "thik", "hoti", "hota", "tha", "thi",
    # question / request words common in Hinglish health questions (fixes "paracetamol kitni baar le sakte hai")
    "kitni", "kitna", "kitne", "baar", "bar", "sakte", "sakta", "sakti", "le", "lena", "lu", "lun", "lein",
    "karo", "kariye", "karein", "lagi", "lage", "dava", "davai", "dawaai", "goli", "batao", "bataye", "kaun", "konsi",
    "kaunsi", "kaise", "tak", "hoga", "hogi", "isme", "iska", "iski", "khaye", "khayen", "khau", "aata", "aati",
    "nahi", "neend", "jaldi", "accha", "achha", "wala", "chahiye",
}


# Marathi is written in Devanagari like Hindi; these common Marathi words (not used in Hindi) tell them apart.
MARATHI_MARKERS = {"आहे", "आहेत", "नाही", "मला", "आणि", "कसे", "काय", "झाले", "झाला", "झाली", "होत", "आम्हाला", "तुम्हाला",
                   "माझ्या", "माझे", "माझी", "खूप", "दिवसांपासून", "करावे"}


_URDU_VARIANTS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ",
                                "ة": "ۃ"})


def _is_marathi(text: str) -> bool:
    words = re.findall(r"[ऀ-ॿ]+", unicodedata.normalize("NFC", text))
    return any(w in MARATHI_MARKERS for w in words) or "होत आहे" in text


def _script_counts(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for ch in text:
        cp = ord(ch)
        for lang, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                counts[lang] = counts.get(lang, 0) + 1
                break
    return counts


def detect_language(text: str) -> str:
    """Detect language from Unicode script; Latin text is split into en / hinglish."""
    if not text or not text.strip():
        return "en"
    counts = _script_counts(text)
    letters = sum(1 for c in text if c.isalpha())
    if counts:
        lang, n = max(counts.items(), key=lambda kv: kv[1])
        if letters and n / letters > 0.3:
            if lang == "hi" and _is_marathi(text):
                return "mr"
            if lang == "bn" and re.search(r"[ৰৱ]", text):  # ৰ / ৱ are used in Assamese, not Bengali
                return "as"
            return lang
    tokens = re.findall(r"[a-z]+", text.lower())
    if not tokens:
        return "en"
    hits = sum(1 for t in tokens if t in HINGLISH_MARKERS)
    if hits >= 2 or (len(tokens) <= 4 and hits >= 1):
        return "hinglish"
    return "en"


# ---------------------------------------------------------------------------
# Symptom lexicon: Hindi (Devanagari) + Hinglish (roman) -> English
# ---------------------------------------------------------------------------
_LEXICON_GROUPS: dict[str, list[str]] = {
    # fever family
    "high fever": ["तेज़ बुखार", "तेज बुखार", "बहुत बुखार", "tez bukhar", "tej bukhar", "bahut bukhar", "bohot bukhar", "high bukhar"],
    "mild fever": ["हल्का बुखार", "halka bukhar", "thoda bukhar"],
    "evening fever": ["शाम को बुखार", "sham ko bukhar", "shaam ko bukhar"],
    "fever": ["बुखार", "ज्वर", "bukhar", "bukhaar", "bukhār", "taap", "tap chadh", "jwar", "fever hai"],
    "chills": ["ठंड लगना", "ठंड लग", "कंपकंपी", "thand lag", "thand lagna", "thandi lag", "kapkapi", "kampkampi"],
    "shivering": ["काँपना", "कांपना", "kaanpna", "kaamp"],
    "sweating": ["पसीना", "paseena", "pasina"],
    "night sweats": ["रात को पसीना", "raat ko paseena", "raat ko pasina"],
    # head
    "throbbing headache on one side": ["आधे सिर में दर्द", "आधासीसी", "aadhe sir me dard", "aadhe sar me dard", "adhe sir mein dard", "aadha sir dard"],
    "severe headache": ["तेज़ सिरदर्द", "तेज सिर दर्द", "bahut sir dard", "tez sir dard", "tej sir dard"],
    "headache": ["सिरदर्द", "सिर दर्द", "सिर में दर्द", "sir dard", "sar dard", "sirdard", "sardard", "sir me dard", "sir mein dard", "sar me dard", "sar mein dard", "sir dukh", "head ache", "head pain"],
    "dizziness": ["चक्कर", "chakkar", "chakar", "sir ghoom", "sir ghumna"],
    "pain behind the eyes": ["आँखों के पीछे दर्द", "aankhon ke peeche dard", "ankhon ke piche dard", "aankh ke peeche dard"],
    "blurred vision": ["धुंधला दिखना", "धुँधला", "dhundhla", "dhundla dikhna", "dhundhla dikh"],
    "sensitivity to light": ["रोशनी से परेशानी", "roshni se pareshani", "roshni chubhna", "light se dikkat"],
    # respiratory
    "dry cough": ["सूखी खाँसी", "सूखी खांसी", "sukhi khansi", "sookhi khansi"],
    "cough with phlegm": ["बलगम वाली खाँसी", "बलगम", "balgam", "balgam wali khansi", "kaf", "cough me balgam"],
    "blood in sputum": ["खाँसी में खून", "बलगम में खून", "khansi me khoon", "khansi mein khoon", "balgam me khoon", "khoon wali khansi"],
    "cough for more than two weeks": ["दो हफ्ते से खाँसी", "2 hafte se khansi", "do hafte se khansi", "15 din se khansi"],
    "cough": ["खाँसी", "खांसी", "khansi", "khaansi", "khasi", "khansee"],
    "sore throat": ["गले में दर्द", "गला खराब", "गले में खराश", "gale me dard", "gale mein dard", "gala kharab", "gale me kharash", "gala dukh", "throat pain", "painful throat"],
    "runny nose": ["नाक बहना", "बहती नाक", "naak behna", "nak behna", "naak beh", "nak beh rahi", "running nose"],
    "nasal congestion": ["नाक बंद", "naak band", "nak band", "band naak"],
    "sneezing": ["छींक", "chheenk", "chheek", "chink", "chhink"],
    "shortness of breath": ["साँस फूलना", "सांस फूलना", "साँस लेने में तकलीफ", "सांस लेने में दिक्कत", "saans phoolna", "sans phoolna", "saans fulna", "sans fulna", "saans lene me dikkat", "saans lene mein taklif", "sans lene me problem", "saas phool"],
    "wheezing": ["घरघराहट", "सीटी की आवाज़", "ghar ghar", "ghargharahat", "seeti ki awaaz"],
    "chest tightness": ["सीने में जकड़न", "seene me jakdan", "chhati me jakdan", "chest tight"],
    "loss of smell": ["गंध नहीं आ रही", "सूँघने की क्षमता", "smell nahi aa rahi", "gandh nahi", "khushboo nahi aa rahi", "lost my sense of smell", "cannot smell", "can't smell"],
    "loss of taste": ["स्वाद नहीं आ रहा", "swad nahi", "swaad nahi aa raha", "taste nahi aa raha", "taste chala gaya", "lost my sense of taste", "cannot taste", "can't taste"],
    # chest / heart
    "chest pain": ["सीने में दर्द", "छाती में दर्द", "seene me dard", "seene mein dard", "sine me dard", "chhati me dard", "chhati mein dard", "chati me dard"],
    "pain spreading to left arm": ["बाएँ हाथ में दर्द", "baye haath me dard", "left haath me dard", "baen hath mein dard"],
    "palpitations": ["धड़कन तेज़", "दिल की धड़कन", "dhadkan tez", "dhadkan badh", "dil dhadakna", "ghabrahat"],
    "chest burning after meals": ["खाने के बाद सीने में जलन", "khane ke baad seene me jalan", "khana khane ke baad jalan"],
    "heartburn": ["सीने में जलन", "छाती में जलन", "seene me jalan", "seene mein jalan", "chhati me jalan", "chati me jalan"],
    "acidity": ["एसिडिटी", "खट्टी डकार", "acidity", "khatti dakar", "khatti dakaar", "tezaab"],
    "belching": ["डकार", "dakar", "dakaar"],
    # stomach
    "burning in stomach": ["पेट में जलन", "pet me jalan", "pet mein jalan", "pait me jalan"],
    "stomach pain": ["पेट दर्द", "पेट में दर्द", "pet dard", "pet me dard", "pet mein dard", "pait dard", "pet dukh", "stomach ache", "stomachache", "tummy pain", "belly pain"],
    "lower abdominal pain": ["नीचे पेट में दर्द", "पेड़ू में दर्द", "neeche pet me dard", "pedu me dard", "niche pet dard", "pain in the lower abdomen", "pain in lower abdomen", "lower abdomen pain", "lower belly pain"],
    "abdominal pain on right side": ["दाहिनी तरफ पेट दर्द", "right side pet dard", "daayi taraf pet me dard"],
    "vomiting": ["उल्टी", "उलटी", "ulti", "ulti ho rahi", "vomit", "ultiyan", "ulti aana"],
    "nausea": ["जी मिचलाना", "मितली", "मिचली", "ji michlana", "jee machalna", "ji machal", "michli", "matli", "ulti jaisa"],
    "diarrhoea": ["दस्त", "पतले दस्त", "loose motion", "loose motions", "dast", "patle dast", "pet kharab", "diarrhea", "loose stools"],
    "constipation": ["कब्ज", "कब्ज़", "kabz", "kabj", "pet saaf nahi"],
    "bloating": ["पेट फूलना", "गैस", "pet phoolna", "pet fulna", "gas ho rahi", "gas banna", "pet me gas"],
    "indigestion": ["अपच", "badhazmi", "apach", "khana nahi pachta", "hazma kharab"],
    "loss of appetite": ["भूख नहीं लगना", "भूख कम", "bhookh nahi", "bhukh nahi lagti", "bhook nahi lagti", "bhukh kam", "khane ka man nahi"],
    "increased hunger": ["बहुत भूख", "बार-बार भूख", "bahut bhookh", "baar baar bhukh", "zyada bhukh"],
    "blood in stool": ["मल में खून", "पॉटी में खून", "potty me khoon", "mal me khoon", "latrine me khoon"],
    "black tarry stools": ["काला मल", "kala mal", "kali potty", "kaali latrine"],
    "dehydration": ["पानी की कमी", "pani ki kami", "dehydration"],
    # urinary
    "burning urination": ["पेशाब में जलन", "peshab me jalan", "peshab mein jalan", "pishab me jalan", "susu me jalan", "urine me jalan", "burning while urinating", "burning when urinating", "burning during urination", "painful urination", "pain while urinating"],
    "frequent urination": ["बार-बार पेशाब", "बार बार पेशाब", "baar baar peshab", "bar bar peshab", "baar baar pishab", "jyada peshab", "zyada peshab"],
    "blood in urine": ["पेशाब में खून", "peshab me khoon", "urine me khoon"],
    "reduced urine output": ["पेशाब कम", "peshab kam", "kam peshab", "pishab kam aana"],
    "foamy urine": ["झागदार पेशाब", "peshab me jhaag", "jhaag wala peshab"],
    "dark urine": ["गहरा पेशाब", "पीला पेशाब", "gehra peshab", "peela peshab", "dark peshab"],
    "excessive thirst": ["बहुत प्यास", "ज़्यादा प्यास", "bahut pyaas", "bahut pyas", "zyada pyaas", "jyada pyas", "baar baar pyaas"],
    # liver / skin colour
    "yellowing of eyes": ["आँखें पीली", "आंखें पीली", "aankhen peeli", "ankhe peeli", "aankh peeli", "ankh pili", "peeliya"],
    "yellowish skin": ["त्वचा पीली", "पीलिया", "skin peeli", "twacha peeli", "jaundice"],
    "pale skin": ["पीला चेहरा", "चेहरा सफ़ेद", "chehra peela", "chehra safed", "rang peela pad"],
    # body
    "body ache": ["बदन दर्द", "शरीर में दर्द", "badan dard", "sharir me dard", "body pain", "poora badan dukh", "jism dard"],
    "muscle pain": ["मांसपेशियों में दर्द", "muscles me dard", "maaspeshiyon me dard", "naso me dard"],
    "joint pain": ["जोड़ों में दर्द", "जोड़ों का दर्द", "jodo me dard", "jodon me dard", "jodon ka dard", "jod dard", "ghutno me dard", "ghutne me dard"],
    "knee pain": ["घुटने में दर्द", "घुटनों में दर्द", "ghutne me dard", "ghutno mein dard", "ghutna dard"],
    "joint stiffness": ["जोड़ों में अकड़न", "अकड़न", "akdan", "jakdan", "jodo me akdan"],
    "swelling of joints": ["जोड़ों में सूजन", "jodo me sujan", "jodon me soojan"],
    "back pain": ["कमर दर्द", "पीठ दर्द", "kamar dard", "peeth dard", "kamar me dard"],
    "swelling in feet and ankles": ["पैरों में सूजन", "pairon me sujan", "pair me soojan", "pairo me sujan", "pair suj"],
    "puffiness around eyes": ["आँखों के आसपास सूजन", "aankhon me sujan", "aankh ke neeche sujan", "chehre pe sujan"],
    "fatigue": ["थकान", "थकावट", "thakan", "thakaan", "thakawat", "thaka hua", "thaki hui", "tiredness"],
    "weakness": ["कमज़ोरी", "कमजोरी", "kamzori", "kamjori", "kamzoree", "weakness"],
    "weight loss": ["वज़न कम", "वजन घटना", "wajan kam", "vajan kam", "wazan kam", "weight kam", "wazan ghat"],
    "unexplained weight loss": ["बिना कारण वज़न कम", "bina wajah wajan kam", "apne aap weight kam"],
    "weight gain": ["वज़न बढ़ना", "मोटापा", "wajan badh", "vajan badh", "wazan badh", "weight badh", "motapa", "mota ho"],
    "snoring": ["खर्राटे", "kharrate", "kharate"],
    "cold hands and feet": ["हाथ पैर ठंडे", "haath pair thande", "hath pair thande"],
    "tingling in hands and feet": ["हाथ पैर में झुनझुनी", "jhunjhuni", "haath pair sunn", "hath pair jhanjhanahat"],
    "slow healing wounds": ["घाव नहीं भरता", "ghaav nahi bharta", "ghav jaldi nahi bharta", "zakhm nahi bharta"],
    "lump in body": ["गाँठ", "गांठ", "gaanth", "ganth", "gaath"],
    "lump in breast": ["स्तन में गाँठ", "breast me gaanth", "stan me ganth"],
    "non healing ulcer": ["छाला नहीं भरता", "mooh ka chhala nahi bharta", "chala nahi bhar raha", "ghav nahi bhar raha"],
    "unusual bleeding": ["असामान्य खून बहना", "khoon behna", "bina wajah khoon"],
    "nosebleed": ["नाक से खून", "naak se khoon", "nakseer", "naksir"],
    # skin
    "red scaly patches": ["लाल पपड़ीदार चकत्ते", "laal papdi", "lal chakatte papdi"],
    "silvery scales on skin": ["चाँदी जैसी पपड़ी", "chandi jaisi papdi", "safed papdi"],
    "skin peeling": ["त्वचा छिलना", "skin chhil", "chamdi utarna", "khaal utar"],
    "ring shaped rash": ["दाद", "daad", "dad ho gaya", "gol chakatta"],
    "intense itching": ["बहुत खुजली", "bahut khujli", "bohot khujli", "tez khujli"],
    "itching": ["खुजली", "khujli", "khujlee", "kharish", "khaj"],
    "skin rash": ["चकत्ते", "दाने", "रैश", "chakatte", "dane", "daane", "rash", "lal dane"],
    "red itchy patches": ["लाल खुजली वाले धब्बे", "lal khujli wale dhabbe", "laal dhabbe khujli"],
    "dry skin": ["सूखी त्वचा", "रूखी त्वचा", "sukhi skin", "rukhi twacha", "sookhi twacha", "dry skin"],
    "pimples on face": ["मुहाँसे", "मुंहासे", "muhase", "muhanse", "pimple", "pimples", "dane chehre pe", "chehre par dane"],
    "blackheads": ["ब्लैकहेड्स", "blackheads", "kaale daane"],
    "oily skin": ["तैलीय त्वचा", "oily skin", "chehra chipchipa"],
    "hives": ["पित्ती", "pitti", "shit pitti"],
    "blisters": ["फफोले", "chhale", "phaphole", "fafole"],
    # misc
    "excess body fat": ["पेट की चर्बी", "charbi", "pet ki charbi", "fat badh"],
    "difficulty swallowing": ["निगलने में दिक्कत", "nigalne me dikkat", "khana nigalne me taklif"],
    "sour taste in mouth": ["मुँह में खट्टा स्वाद", "munh me khatta", "muh khatta"],
    "irregular sugar level": ["शुगर ऊपर नीचे", "sugar upar neeche", "sugar badh", "sugar high"],
    "craving to eat mud or ice": ["मिट्टी खाने का मन", "mitti khane ka man", "baraf khane ka man"],
    "hair loss": ["बाल झड़ना", "baal jhadna", "bal jhad", "baal girna"],
    "brittle nails": ["नाखून टूटना", "nakhun tootna", "nakhoon toot"],
    "fast heartbeat": ["दिल तेज़ धड़कना", "dil tez dhadakta", "dhadkan tej"],
    "loss of balance": ["संतुलन खोना", "santulan", "balance nahi ban raha"],
}

# Devanagari number-of-days etc. are not normalised; models rely on symptom phrases.

_STOP_FILLERS = [
    # roman hindi fillers that carry no symptom meaning
    "mujhe", "mujhko", "mera", "meri", "mere", "hai", "hain", "ho raha", "ho rahi", "ho rahe",
    "raha hai", "rahi hai", "lag raha", "lag rahi", "kaafi", "bahut", "bohot", "aur", "bhi",
    "se", "ke", "ki", "ka", "ko", "ho", "gaya", "gayi", "din", "dino", "dinon", "hafte",
]


def _build_lexicon() -> list[tuple[re.Pattern, str]]:
    pairs: list[tuple[str, str]] = []
    for en, variants in _LEXICON_GROUPS.items():
        for v in variants:
            pairs.append((v.lower(), en))
    pairs.sort(key=lambda p: len(p[0]), reverse=True)
    compiled = []
    for src, dst in pairs:
        if re.search(r"[a-z]", src):
            pat = re.compile(r"(?<![a-z])" + re.escape(src) + r"(?![a-z])")
        else:
            pat = re.compile(re.escape(src))
        compiled.append((pat, dst))
    return compiled


_LEXICON = _build_lexicon()


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "")
    # Zero-width (non-)joiners are common inside Malayalam / Kannada / Bengali / Telugu words; drop them so a
    # word typed with or without them matches the same phrase (they would otherwise become spaces below).
    text = text.replace("‌", "").replace("‍", "")
    # Urdu typed on an Arabic keyboard uses Arabic letter variants; map them to the Urdu letters
    # (ي/ى→ی, ك→ک, ه→ہ, ة→ۃ) so the same word matches however it was typed.
    text = text.translate(_URDU_VARIANTS)
    text = text.lower()
    text = text.replace("_", " ")
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^\w\s\u0900-\u0DFF\u0600-\u06FF.,%/-]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------
# Symptom words in the other app languages (native scripts) -> English symptom phrases
#   backend/knowledge/i18n/symptoms/<lang>.json       translated symptom phrases (shown to users)
#   backend/knowledge/i18n/symptom_words/<lang>.json  everyday words people type ("તાવ", "காய்ச்சல்", "జ్వరం")
# Indian languages add endings to words ("காய்ச்சலும்", "દુખાવા"), so each word is matched by its stem: the word without
# its final vowel sign / virama, followed by any ending. Very short words must match exactly.
# Machine-translated word lists — see TRANSLATIONS.md (needs native speaker review).
# ---------------------------------------------------------------------------
_I18N_DIR = Path(__file__).resolve().parents[1] / "knowledge" / "i18n"
REGIONAL_LANGS = ("hi", "mr", "bho", "bn", "as", "pa", "gu", "or", "ta", "te", "kn", "ml", "ur")
_SEP = r"\s.,;:!?।॥۔،()\[\]/'\"-"
_MIN_STEM = 3  # letters (not counting vowel signs); shorter stems would match unrelated words


def _stem(word: str) -> str:
    while word and unicodedata.category(word[-1]) in ("Mn", "Mc"):  # vowel signs, virama, anusvara …
        word = word[:-1]
    return word


def _alternatives(phrase: str) -> list[str]:
    """'हाई BP (उच्च रक्तचाप)' -> ['हाई BP', 'उच्च रक्तचाप']; 'a / b' -> ['a', 'b']."""
    inner = re.findall(r"\(([^)]*)\)", phrase)
    outer = re.sub(r"\([^)]*\)", " ", phrase)
    out = []
    for part in [outer, *inner]:
        for alt in part.split("/"):
            alt = clean_text(alt)
            if alt and re.search(r"[ऀ-෿؀-ۿ]", alt):  # must contain a native-script letter
                out.append(alt)
    return out


def _letters(s: str) -> int:
    return sum(1 for ch in s if unicodedata.category(ch).startswith("L"))


def _regional_pattern(src: str) -> re.Pattern:
    """Each word: its stem (final vowel sign / virama removed) + any ending, when the stem keeps >= _MIN_STEM letters;
    a shorter word keeps its full form and may only be followed by an ending ("ઝાડા" matches "ઝાડાથી" but not "ઝાડ"
    = tree; "வலி" matches "வலியும்"). Words without native letters must match exactly."""
    parts = []
    for w in src.split():
        if not re.search(r"[ऀ-෿؀-ۿ]", w):
            parts.append(re.escape(w) + f"(?=[{_SEP}]|$)")
            continue
        if re.search(r"[؀-ۿ]", w):
            # Urdu adds few endings (postpositions are separate words): allow only short noun endings, so that
            # "دست" (loose motions) does not match "دستیاب" (available)
            parts.append(re.escape(w) + f"(?:وں|یں|ے|ی|ا)?(?=[{_SEP}]|$)")
            continue
        s = _stem(w)
        base = s if _letters(s) >= _MIN_STEM else w
        parts.append(re.escape(base) + f"[^{_SEP}]*")
    return re.compile(f"(?<![^{_SEP}])" + r"\s+".join(parts))


def _script_of(s: str) -> str | None:
    for ch in s:
        cp = ord(ch)
        for lang, (lo, hi) in SCRIPT_RANGES.items():
            if lo <= cp <= hi:
                return lang
    return None


_REGIONAL: list[tuple[str, str, re.Pattern, str]] | None = None  # (script, lang, pattern, english phrase), longest first


def _regional_lexicon() -> list[tuple[str, str, re.Pattern, str]]:
    global _REGIONAL
    if _REGIONAL is None:
        pairs: dict[str, tuple[str, str]] = {}  # native phrase -> (english phrase, language it came from)
        for lang in REGIONAL_LANGS:
            for kind in ("symptoms", "symptom_words"):
                try:
                    data = json.loads((_I18N_DIR / kind / f"{lang}.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                for a, b in data.items():
                    en, native = (a, b) if kind == "symptoms" else (b, a)  # symptoms: {english: native}; words: {native: english}
                    for alt in _alternatives(native):
                        pairs.setdefault(alt, (en, lang))
        items = sorted(pairs.items(), key=lambda kv: len(kv[0]), reverse=True)
        _REGIONAL = [(_script_of(src) or "", lang, _regional_pattern(src), en) for src, (en, lang) in items]
    return _REGIONAL


# Everyday words that start like a symptom word but mean something else — never matched as symptoms.
_NOT_SYMPTOMS = [
    "ਮਤਲਬ",            # pa "meaning"       (not ਮਤਲੀ, nausea)
    "ਸਿਰਫ਼", "ਸਿਰਫ",     # pa "only"          (not ਸਿਰ ਦਰਦ, headache)
    "ചുമതല",          # ml "responsibility" (not ചുമ, cough)
    "दस्तावेज़", "दस्तावेज", "دستاویز", "دستیاب", "دستخط",  # "document", "available", "signature" (not दस्त / دست)
]
_PROTECT_RE = re.compile(f"(?<![^{_SEP}])(?:" + "|".join(map(re.escape, _NOT_SYMPTOMS)) + f")[^{_SEP}]*")


def _map_regional(t: str, matched: list[str]) -> tuple[str, list[str]]:
    """Map native-script symptom words to English. Returns (text, protected words hidden as §n§ placeholders)."""
    scripts = set(_script_counts(t))
    # Bengali and Assamese share a script: Assamese-only words apply only to Assamese text (ৰ / ৱ), so that e.g.
    # Assamese "কাহ" (cough) does not match Bengali "কাহিল" (exhausted).
    assamese = bool(re.search(r"[ৰৱ]", t))
    saved: list[str] = []

    def protect(m: re.Match) -> str:
        saved.append(m.group(0))
        return f" §{len(saved) - 1}§ "

    t = _PROTECT_RE.sub(protect, f" {t} ")
    for script, lang, pat, en in _regional_lexicon():
        if lang == "as" and not assamese:
            continue
        if script in scripts and pat.search(t):
            matched.append(en)
            t = pat.sub(f" {en} ", t)
    return t, saved


def normalize_symptom_text(text: str) -> tuple[str, list[str]]:
    """Return (normalized_english_text, matched_english_symptoms)."""
    t = clean_text(text)
    matched: list[str] = []
    t, protected = _map_regional(t, matched) if _script_counts(t) else (t, [])
    for pat, dst in _LEXICON:
        if pat.search(t):
            matched.append(dst)
            t = pat.sub(f" {dst} ", t)
    if protected:  # put the protected everyday words back (they were hidden from both lexicons)
        t = re.sub(r"§(\d+)§", lambda m: protected[int(m.group(1))], t)
    t = re.sub(r"\s+", " ", t).strip()
    # de-duplicate while preserving order
    seen, uniq = set(), []
    for m in matched:
        if m not in seen:
            seen.add(m)
            uniq.append(m)
    return t, uniq


def lexicon_variants() -> dict[str, list[str]]:
    """Exposed for the synthetic Hinglish data generator."""
    return _LEXICON_GROUPS
