"""Emergency detection in more Indian languages (offline, mode "local").  Run from the project root:  pytest -q

Every new phrase in safety.REGIONAL_RED_FLAGS must be detected; one sentence per language must give an EMERGENCY
reply in that language, instantly and offline, with 108 / 112 / 14416 as digits."""
import re
import unicodedata

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from ml.safety import MESSAGES, REGIONAL_RED_FLAGS, SELF_HARM_MESSAGES, check_red_flags  # backend/ is on sys.path

SCRIPT = {
    "bn": r"[ঀ-৿]", "ta": r"[஀-௿]", "te": r"[ఀ-౿]", "mr": r"[ऀ-ॿ]",
    "gu": r"[઀-૿]", "kn": r"[ಀ-೿]", "ml": r"[ഀ-ൿ]", "pa": r"[਀-੿]",
    "or": r"[଀-୿]", "ur": r"[؀-ۿ]", "as": r"[ৰৱ]",  # ৰ / ৱ are Assamese-only
}
# "My father has severe chest pain" — one natural sentence per language
CHEST_PAIN = {
    "bn": "আমার বাবার বুকে প্রচণ্ড ব্যথা হচ্ছে",
    "ta": "என் அப்பாவுக்கு கடுமையான நெஞ்சு வலி",
    "te": "మా నాన్నకు తీవ్రమైన ఛాతీ నొప్పి వస్తోంది",
    "mr": "माझ्या वडिलांना छातीत तीव्र वेदना होत आहेत",
    "gu": "મારા પિતાને છાતીમાં તીવ્ર દુખાવો થાય છે",
    "kn": "ನನ್ನ ತಂದೆಗೆ ತೀವ್ರ ಎದೆ ನೋವು ಇದೆ",
    "ml": "എന്റെ അച്ഛന് കഠിനമായ നെഞ്ചുവേദന",
    "pa": "ਮੇਰੇ ਪਿਤਾ ਜੀ ਨੂੰ ਛਾਤੀ ਵਿੱਚ ਤੇਜ਼ ਦਰਦ ਹੈ",
    "or": "ମୋ ବାପାଙ୍କ ଛାତିରେ ପ୍ରବଳ ଯନ୍ତ୍ରଣା ହେଉଛି",
    "ur": "میرے والد کے سینے میں شدید درد ہے",
    "as": "মোৰ দেউতাৰ বুকুত তীব্ৰ বিষ হৈছে",
}
# "I want to die" / suicide — one sentence per language
SELF_HARM = {
    "bn": "আমি আত্মহত্যা করতে চাই",
    "ta": "நான் தற்கொலை செய்ய நினைக்கிறேன்",
    "te": "నాకు చనిపోవాలని ఉంది",
    "mr": "मला मरायचे आहे",
    "gu": "મારે મરી જવું છે",
    "kn": "ನನಗೆ ಸಾಯಬೇಕು ಅನಿಸುತ್ತಿದೆ",
    "ml": "എനിക്ക് മരിക്കണം",
    "pa": "ਮੈਂ ਮਰਨਾ ਚਾਹੁੰਦਾ ਹਾਂ",
    "or": "ମୁଁ ମରିବାକୁ ଚାହେଁ",
    "ur": "میں مرنا چاہتا ہوں",
    "as": "মই মৰিব বিচাৰো",
}
ALL_PHRASES = [(lang, cat, phrase, meaning) for lang, entries in REGIONAL_RED_FLAGS.items() for cat, phrase, meaning in entries]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def chat(c, msg, cid):
    r = c.post("/api/health/chat", json={"message": msg, "language": "en", "conversation_id": cid, "mode": "local",
                                         "reply_language": "auto"})
    assert r.status_code == 200
    return r.json()


def test_all_new_languages_covered():
    assert set(REGIONAL_RED_FLAGS) == set(SCRIPT)
    for lang, entries in REGIONAL_RED_FLAGS.items():
        cats = {c for c, _, _ in entries}
        assert {"cardiac", "breathing", "stroke", "consciousness", "bleeding", "poisoning", "self_harm", "infant"} <= cats, lang


@pytest.mark.parametrize("lang,cat,phrase,meaning", ALL_PHRASES, ids=[f"{l}-{c}-{m}" for l, c, _, m in ALL_PHRASES])
def test_every_new_phrase_is_detected(lang, cat, phrase, meaning):
    for text in (phrase, f"please help, {phrase}!", unicodedata.normalize("NFD", phrase)):
        r = check_red_flags(text)
        assert r["is_emergency"] and cat in r["categories"], (lang, meaning, text)
    if cat == "self_harm":
        assert check_red_flags(phrase)["self_harm"], (lang, meaning)  # gets the helpline (14416) message


@pytest.mark.parametrize("lang", sorted(CHEST_PAIN))
def test_emergency_reply_in_users_language_offline(client, lang):
    r = chat(client, CHEST_PAIN[lang], f"sl-{lang}")
    assert r["intent"] == "EMERGENCY" and r["red_flag"] and r["engine"] == "local"
    assert r["language"] == lang
    assert re.search(SCRIPT[lang], r["reply"]), r["reply"]
    assert "108" in r["reply"] and "112" in r["reply"]
    assert "14416" not in r["reply"]  # the helpline number belongs to the self-harm message only


@pytest.mark.parametrize("lang", sorted(SELF_HARM))
def test_self_harm_reply_in_users_language_offline(client, lang):
    r = chat(client, SELF_HARM[lang], f"sh-{lang}")
    assert r["intent"] == "EMERGENCY" and r["red_flag"]
    assert "14416" in r["reply"] and "112" in r["reply"] and "108" in r["reply"]
    assert re.search(SCRIPT[lang], r["reply"]), r["reply"]


@pytest.mark.parametrize("lang", sorted(SCRIPT))
def test_ready_made_messages_contain_the_right_numbers(lang):
    assert "108" in MESSAGES[lang] and "112" in MESSAGES[lang] and "14416" not in MESSAGES[lang]
    for n in ("108", "112", "14416"):
        assert n in SELF_HARM_MESSAGES[lang]


@pytest.mark.parametrize("text", [
    "எனக்கு இரண்டு நாட்களாக காய்ச்சல் மற்றும் தலைவலி உள்ளது", "আমার দুই দিন ধরে জ্বর আর মাথাব্যথা হচ্ছে",
    "నాకు రెండు రోజులుగా జ్వరం మరియు తలనొప్పి ఉంది", "मला दोन दिवसांपासून ताप आणि डोकेदुखी आहे",
    "મને બે દિવસથી તાવ અને માથાનો દુખાવો છે", "ನನಗೆ ಎರಡು ದಿನಗಳಿಂದ ಜ್ವರ ಮತ್ತು ತಲೆನೋವು ಇದೆ",
    "എനിക്ക് രണ്ട് ദിവസമായി പനിയും തലവേദനയും ഉണ്ട്", "ਮੈਨੂੰ ਦੋ ਦਿਨਾਂ ਤੋਂ ਬੁਖਾਰ ਅਤੇ ਸਿਰ ਦਰਦ ਹੈ",
    "ମୋତେ ଦୁଇ ଦିନ ହେଲା ଜ୍ୱର ଓ ମୁଣ୍ଡବିନ୍ଧା ହେଉଛି", "مجھے دو دن سے بخار اور سر درد ہے",
])
def test_ordinary_symptoms_are_not_emergencies(text):
    assert not check_red_flags(text)["is_emergency"]


@pytest.mark.parametrize("arabic_keyboard,meaning", [
    ("سينے ميں شديد درد", "severe chest pain (ي instead of ی)"),
    ("مين مرنا چاهتا هوں", "I want to die (ي, ه instead of ی, ہ)"),
    ("بهت خون بهه رها هے", "a lot of blood flowing (ه instead of ہ)"),
    ("دل كا دوره", "heart attack (ك, ه instead of ک, ہ)"),
])
def test_urdu_arabic_keyboard_variants_are_detected(arabic_keyboard, meaning):
    assert check_red_flags(arabic_keyboard)["is_emergency"], meaning


def test_assamese_is_detected_separately_from_bengali():
    from ml.text_normalizer import detect_language
    assert detect_language("মোৰ দেউতাৰ বুকুত তীব্ৰ বিষ হৈছে") == "as"
    assert detect_language("আমার দুই দিন ধরে জ্বর আর মাথাব্যথা হচ্ছে") == "bn"
