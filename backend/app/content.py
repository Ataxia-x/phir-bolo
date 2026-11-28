"""
Static content: supported languages, starter word lists and "control words".

Every language here is supported by Sarvam for BOTH speech-to-text and
text-to-speech. The `code` is the BCP-47 code Sarvam expects.
"""

LANGUAGES = {
    "hi": {"code": "hi-IN", "name": "Hindi", "native": "हिन्दी"},
    "bn": {"code": "bn-IN", "name": "Bengali", "native": "বাংলা"},
    "ta": {"code": "ta-IN", "name": "Tamil", "native": "தமிழ்"},
    "te": {"code": "te-IN", "name": "Telugu", "native": "తెలుగు"},
    "kn": {"code": "kn-IN", "name": "Kannada", "native": "ಕನ್ನಡ"},
    "ml": {"code": "ml-IN", "name": "Malayalam", "native": "മലയാളം"},
    "mr": {"code": "mr-IN", "name": "Marathi", "native": "मराठी"},
    "gu": {"code": "gu-IN", "name": "Gujarati", "native": "ગુજરાતી"},
    "pa": {"code": "pa-IN", "name": "Punjabi", "native": "ਪੰਜਾਬੀ"},
    "or": {"code": "od-IN", "name": "Odia", "native": "ଓଡ଼ିଆ"},
    "en": {"code": "en-IN", "name": "English", "native": "English"},
}

# Picture (emoji) + romanised hint for each concept. Emoji work offline and
# are large and colourful, which suits patients with reading difficulty.
CONCEPTS = [
    ("water", "💧"), ("tea", "☕"), ("food", "🍛"), ("yes", "👍"), ("no", "✋"),
    ("medicine", "💊"), ("home", "🏠"), ("sleep", "😴"), ("pain", "🤕"), ("help", "🙏"),
]

WORDS = {
    "hi": ["पानी", "चाय", "खाना", "हाँ", "नहीं", "दवाई", "घर", "नींद", "दर्द", "मदद"],
    "bn": ["জল", "চা", "ভাত", "হ্যাঁ", "না", "ওষুধ", "বাড়ি", "ঘুম", "ব্যথা", "সাহায্য"],
    "ta": ["தண்ணீர்", "தேநீர்", "சாப்பாடு", "ஆமாம்", "இல்லை", "மருந்து", "வீடு", "தூக்கம்", "வலி", "உதவி"],
    "te": ["నీళ్ళు", "టీ", "అన్నం", "అవును", "కాదు", "మందు", "ఇల్లు", "నిద్ర", "నొప్పి", "సహాయం"],
    "kn": ["ನೀರು", "ಚಹಾ", "ಊಟ", "ಹೌದು", "ಇಲ್ಲ", "ಔಷಧಿ", "ಮನೆ", "ನಿದ್ರೆ", "ನೋವು", "ಸಹಾಯ"],
    "ml": ["വെള്ളം", "ചായ", "ചോറ്", "അതെ", "ഇല്ല", "മരുന്ന്", "വീട്", "ഉറക്കം", "വേദന", "സഹായം"],
    "mr": ["पाणी", "चहा", "जेवण", "हो", "नाही", "औषध", "घर", "झोप", "वेदना", "मदत"],
    "gu": ["પાણી", "ચા", "જમવાનું", "હા", "ના", "દવા", "ઘર", "ઊંઘ", "દુખાવો", "મદદ"],
    "pa": ["ਪਾਣੀ", "ਚਾਹ", "ਖਾਣਾ", "ਹਾਂ", "ਨਹੀਂ", "ਦਵਾਈ", "ਘਰ", "ਨੀਂਦ", "ਦਰਦ", "ਮਦਦ"],
    "or": ["ପାଣି", "ଚା", "ଖାଇବା", "ହଁ", "ନା", "ଔଷଧ", "ଘର", "ନିଦ", "ଯନ୍ତ୍ରଣା", "ସାହାଯ୍ୟ"],
    "en": ["water", "tea", "food", "yes", "no", "medicine", "home", "sleep", "pain", "help"],
}

# Short phrases for "repeat the sentence" practice (useful for slurred speech).
PHRASES = {
    "hi": [("मुझे पानी चाहिए", "💧"), ("राहुल को बुलाओ", "📞")],
    "bn": [("আমি জল খাব", "💧"), ("রাহুলকে ডাকো", "📞")],
    "ta": [("எனக்கு தண்ணீர் வேண்டும்", "💧"), ("ராகுலைக் கூப்பிடு", "📞")],
    "te": [("నాకు నీళ్ళు కావాలి", "💧"), ("రాహుల్‌ని పిలువు", "📞")],
    "kn": [("ನನಗೆ ನೀರು ಬೇಕು", "💧"), ("ರಾಹುಲ್‌ನನ್ನು ಕರೆ", "📞")],
    "ml": [("എനിക്ക് വെള്ളം വേണം", "💧"), ("രാഹുലിനെ വിളിക്കൂ", "📞")],
    "mr": [("मला पाणी हवं आहे", "💧"), ("राहुलला बोलवा", "📞")],
    "gu": [("મને પાણી જોઈએ છે", "💧"), ("રાહુલને બોલાવો", "📞")],
    "pa": [("ਮੈਨੂੰ ਪਾਣੀ ਚਾਹੀਦਾ ਹੈ", "💧"), ("ਰਾਹੁਲ ਨੂੰ ਬੁਲਾਓ", "📞")],
    "or": [("ମୋତେ ପାଣି ଦରକାର", "💧"), ("ରାହୁଲକୁ ଡାକ", "📞")],
    "en": [("I want some water", "💧"), ("Please call Rahul", "📞")],
}

# Words that mean "stop / I'm tired" in any session language (romanised and
# native). If the patient says one, the session ends kindly.
STOP_WORDS = {
    "bas", "ruko", "stop", "enough", "thak", "thaka", "thak gaya", "thak gayi", "band",
    "बस", "रुको", "थक", "थक गया", "थक गई", "बंद", "पुरे", "थांबा",
    "ব্যস", "থামো", "আর না", "போதும்", "நிறுத்து", "చాలు", "ఆపు", "ಸಾಕು", "ನಿಲ್ಲಿಸು",
    "മതി", "നിർത്ത്", "બસ", "ਬੱਸ", "ਰੁਕੋ", "ବସ", "ଥାଅ",
}

YES_WORDS = {
    "haan", "han", "ha", "ji", "yes", "aam", "hyan", "ok", "okay", "हाँ", "हां", "जी", "हो",
    "হ্যাঁ", "ஆமாம்", "ஆம்", "అవును", "ಹೌದು", "അതെ", "હા", "ਹਾਂ", "ਜੀ", "ହଁ",
}


# Extra exercise items (proven therapy tasks). Shown in the patient's script.
COUNTING = {
    "hi": "एक दो तीन चार पाँच", "bn": "এক দুই তিন চার পাঁচ", "ta": "ஒன்று இரண்டு மூன்று நான்கு ஐந்து",
    "te": "ఒకటి రెండు మూడు నాలుగు ఐదు", "kn": "ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು", "ml": "ഒന്ന് രണ്ട് മൂന്ന് നാല് അഞ്ച്",
    "mr": "एक दोन तीन चार पाच", "gu": "એક બે ત્રણ ચાર પાંચ", "pa": "ਇੱਕ ਦੋ ਤਿੰਨ ਚਾਰ ਪੰਜ",
    "or": "ଏକ ଦୁଇ ତିନି ଚାରି ପାଞ୍ଚ", "en": "one two three four five",
}
DDK = {"hi": "प-ट-क", "bn": "প-ট-ক", "ta": "ப-ட-க", "te": "ప-ట-క", "kn": "ಪ-ಟ-ಕ", "ml": "പ-ട-ക",
       "mr": "प-ट-क", "gu": "પ-ટ-ક", "pa": "ਪ-ਟ-ਕ", "or": "ପ-ଟ-କ", "en": "pa-ta-ka"}
LOUD = {"hi": "आ", "bn": "আ", "ta": "ஆ", "te": "ఆ", "kn": "ಆ", "ml": "ആ", "mr": "आ", "gu": "આ",
        "pa": "ਆ", "or": "ଆ", "en": "aah"}
EXERCISE_ITEMS = [("count", COUNTING, "🔢"), ("ddk", DDK, "👄"), ("loud", LOUD, "📣")]


def exercise_items(lang: str):
    return [{"text": table[lang], "emoji": emoji, "concept": kind, "kind": kind} for kind, table, emoji in EXERCISE_ITEMS]


# Words native to each language and region: a staple food, a local dish or drink,
# the everyday word for mother, and the usual greeting. Personally meaningful,
# culturally familiar words are easier to practise and more useful at home.
LOCAL_WORDS = {
    "hi": [("staple", "रोटी"), ("drink", "लस्सी"), ("mother", "माँ"), ("greet", "नमस्ते")],
    "bn": [("staple", "মাছ"), ("dish", "মিষ্টি"), ("mother", "মা"), ("greet", "নমস্কার")],
    "ta": [("staple", "இட்லி"), ("drink", "காபி"), ("mother", "அம்மா"), ("greet", "வணக்கம்")],
    "te": [("staple", "పెసరట్టు"), ("drink", "మజ్జిగ"), ("mother", "అమ్మ"), ("greet", "నమస్కారం")],
    "kn": [("staple", "ರಾಗಿ ಮುದ್ದೆ"), ("drink", "ಕಾಫಿ"), ("mother", "ಅಮ್ಮ"), ("greet", "ನಮಸ್ಕಾರ")],
    "ml": [("staple", "പുട്ട്"), ("drink", "കട്ടൻ ചായ"), ("mother", "അമ്മ"), ("greet", "നമസ്കാരം")],
    "mr": [("staple", "भाकरी"), ("dish", "पोहे"), ("mother", "आई"), ("greet", "नमस्कार")],
    "gu": [("staple", "રોટલી"), ("dish", "ઢોકળા"), ("mother", "બા"), ("greet", "જય શ્રી કૃષ્ણ")],
    "pa": [("staple", "ਰੋਟੀ"), ("drink", "ਲੱਸੀ"), ("mother", "ਬੇਬੇ"), ("greet", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ")],
    "or": [("staple", "ପଖାଳ"), ("dish", "ଛେନାପୋଡ଼"), ("mother", "ମା"), ("greet", "ନମସ୍କାର")],
    "en": [("staple", "bread"), ("drink", "coffee"), ("mother", "mum"), ("greet", "hello")],
}
LOCAL_EMOJI = {"staple": "🫓", "drink": "🥤", "dish": "🍲", "mother": "👵", "greet": "🙏"}


def local_words(lang: str):
    return [{"text": text, "emoji": LOCAL_EMOJI[c], "concept": c, "kind": "word"} for c, text in LOCAL_WORDS[lang]]


def default_words(lang: str):
    """Starter list for a language: 10 everyday words + 2 phrases."""
    out = []
    for (concept, emoji), text in zip(CONCEPTS, WORDS[lang]):
        out.append({"text": text, "emoji": emoji, "concept": concept, "kind": "word"})
    for text, emoji in PHRASES[lang]:
        out.append({"text": text, "emoji": emoji, "concept": "phrase", "kind": "phrase"})
    # A personal name, as in the brief ("Rahul" recorded by a grandchild).
    rahul = {"hi": "राहुल", "bn": "রাহুল", "ta": "ராகுல்", "te": "రాహుల్", "kn": "ರಾಹುಲ್",
             "ml": "രാഹുൽ", "mr": "राहुल", "gu": "રાહુલ", "pa": "ਰਾਹੁਲ", "or": "ରାହୁଲ", "en": "Rahul"}
    out.insert(10, {"text": rahul[lang], "emoji": "👦", "concept": "name", "kind": "word"})
    out[11:11] = local_words(lang)
    return out + exercise_items(lang)


# Words for the "How are you feeling?" check (native + romanised). Substring match.
MOOD_WORDS = {
    "tired": ["tired", "thak", "थक", "नींद", "कमज़ोर", "कमजोर", "थकवा", "थकलो", "থক", "ক্লান্ত", "களைப்", "சோர்",
              "అలసి", "ಸುಸ್ತು", "ದಣಿ", "ക്ഷീണ", "થાક", "ਥੱਕ", "ଥକି", "sleepy", "weak"],
    "bad": ["bad", "not good", "nahi accha", "अच्छा नहीं", "ठीक नहीं", "दर्द", "बुरा", "খারাপ", "சரியில்லை", "బాగాలేదు",
            "ಚೆನ್ನಾಗಿಲ್ಲ", "സുഖമില്ല", "बरं नाही", "સારું નથી", "ਠੀਕ ਨਹੀਂ", "ଭଲ ନାହିଁ", "sad", "pain"],
    "good": ["good", "fine", "accha", "theek", "badhiya", "अच्छा", "ठीक", "बढ़िया", "मस्त", "छान", "बरं", "ভালো",
             "நல்லா", "நன்று", "బాగు", "ಚೆನ್ನಾಗಿ", "ಚೆನ್ನಾ", "സുഖം", "നന്നായി", "સારું", "મજામાં", "ਵਧੀਆ", "ਠੀਕ", "ଭଲ", "great", "ok"],
}
