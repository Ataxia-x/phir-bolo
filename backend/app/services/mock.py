"""
Demo mode. Used automatically when an API key is missing, so the app always
starts and every screen works. Everything produced here is labelled "demo".

- simulate_transcript(): pretends to be the speech recogniser by producing a
  realistic attempt (correct, small slip, cut-off word, different word...).
  The acoustic analysis is still REAL, because it is computed from your
  actual recording.
- listen() / report(): rule-based versions of the Gemini features.
"""
import random

from ..analysis.phonetics import PATTERN_LABELS, first_sound_cue

ASPIRATED = {0x16: 0x15, 0x18: 0x17, 0x1B: 0x1A, 0x1D: 0x1C, 0x20: 0x1F, 0x22: 0x21, 0x25: 0x24,
             0x27: 0x26, 0x2B: 0x2A, 0x2D: 0x2C}
LONG_MATRA = {0x3E: None, 0x40: 0x3F, 0x42: 0x41}  # aa->a, ii->i, uu->u
VOICE = {0x15: 0x17, 0x1A: 0x1C, 0x24: 0x26, 0x2A: 0x2C, 0x1F: 0x21}


def _mutate(word: str, table: dict) -> str | None:
    chars = list(word)
    idx = [i for i, c in enumerate(chars) if 0x0900 <= ord(c) < 0x0E00 and (ord(c) & 0x7F) in table]
    if not idx:
        return None
    i = random.choice(idx)
    base = ord(chars[i]) & ~0x7F
    new = table[ord(chars[i]) & 0x7F]
    chars[i] = "" if new is None else chr(base + new)
    return "".join(chars)


def simulate_transcript(target: str, lang: str, vocabulary: list[str], attempt_no: int = 1) -> dict:
    r = random.random() - 0.12 * (attempt_no - 1)  # later tries (after cues) go better
    out = target
    if r < 0.05:
        out = ""
    elif r < 0.13:
        out = first_sound_cue(target, lang)
    elif r < 0.21 and len(vocabulary) > 1:
        out = random.choice([v for v in vocabulary if v != target] or [target])
    elif r < 0.50:
        if target.isascii():
            out = target[:-1] if len(target) > 3 else target + "a"
        else:
            out = (_mutate(target, ASPIRATED) or _mutate(target, LONG_MATRA) or _mutate(target, VOICE) or target)
    return {"transcript": out, "source": "demo", "note": "Simulated recogniser (Sarvam key not set)"}


def listen(analysis: dict, lang_name: str) -> dict:
    acc = analysis.get("phoneme_accuracy", 0)
    ac = analysis.get("acoustic", {})
    patterns = list((analysis.get("patterns") or {}).keys())
    lat = ac.get("response_latency_s", 0) or 0
    if not ac.get("speech_detected"):
        pattern = "unclear"
    elif analysis.get("error_type") in ("semantic", "perseveration", "no_response") or lat > 4:
        pattern = "aphasia word-finding"
    elif any(p in patterns for p in ("aspiration", "voicing", "cluster_reduced", "final_deleted")) and \
            (ac.get("speech_rate_sps", 3) < 2.0 or ac.get("loudness_dbfs", -20) < -35):
        pattern = "dysarthria-like"
    elif analysis.get("error_type") == "phonemic":
        pattern = "phonemic paraphasia"
    else:
        pattern = "none"
    voice = "soft" if ac.get("loudness_dbfs", -20) < -35 else "normal loudness"
    rng = (ac.get("pitch") or {}).get("range_semitones")
    if rng is not None and rng < 1.5:
        voice += ", rather flat (monotone)"
    return {
        "heard_as": analysis.get("heard", ""),
        "said_target": acc >= 0.75,
        "intelligibility": round(100 * acc * (0.9 if ac.get("quality") == "noisy" else 1.0)),
        "articulation": ("Consonants and vowels mostly precise." if acc > 0.9 else
                         "Some sounds changed: " + ", ".join(PATTERN_LABELS[p] for p in patterns[:2]) + "."
                         if patterns else "Hard to judge articulation."),
        "voice_quality": voice.capitalize() + ".",
        "fluency": (f"Started after {lat:.1f}s, {ac.get('pause_count', 0)} pause(s)." if ac.get("speech_detected")
                    else "No speech detected."),
        "likely_pattern": pattern,
        "caregiver_tip": "",
        "encouragement": "",
        "source": "demo",
    }


L10N = {
    "hi": ("इस हफ़्ते आपने {n} बार अभ्यास किया। बहुत बढ़िया!", "ऐसे ही चलते रहिए, आप अच्छा कर रहे हैं!",
           ["शांति से पास बैठें।", "समय दें, उनके शब्द ख़ुद पूरे न करें।", "हर कोशिश की तारीफ़ करें।"]),
    "bn": ("এই সপ্তাহে আপনি {n} বার অনুশীলন করেছেন। খুব ভালো!", "এভাবেই চালিয়ে যান, আপনি ভালো করছেন!",
           ["শান্তভাবে পাশে বসুন।", "সময় দিন, ওঁর কথা নিজে শেষ করবেন না।", "প্রতিটি চেষ্টার প্রশংসা করুন।"]),
    "ta": ("இந்த வாரம் நீங்கள் {n} முறை பயிற்சி செய்தீர்கள். மிக நன்று!", "இப்படியே தொடருங்கள், நன்றாகச் செய்கிறீர்கள்!",
           ["அமைதியாக அருகில் அமருங்கள்.", "நேரம் கொடுங்கள், அவர்கள் வார்த்தையை நீங்கள் முடிக்காதீர்கள்.", "ஒவ்வொரு முயற்சியையும் பாராட்டுங்கள்."]),
    "te": ("ఈ వారం మీరు {n} సార్లు సాధన చేశారు. చాలా బాగుంది!", "ఇలాగే కొనసాగించండి, మీరు బాగా చేస్తున్నారు!",
           ["ప్రశాంతంగా పక్కన కూర్చోండి.", "సమయం ఇవ్వండి, వారి మాటలు మీరు పూర్తి చేయకండి.", "ప్రతి ప్రయత్నాన్ని మెచ్చుకోండి."]),
    "kn": ("ಈ ವಾರ ನೀವು {n} ಬಾರಿ ಅಭ್ಯಾಸ ಮಾಡಿದಿರಿ. ತುಂಬಾ ಒಳ್ಳೆಯದು!", "ಹೀಗೆಯೇ ಮುಂದುವರಿಸಿ, ನೀವು ಚೆನ್ನಾಗಿ ಮಾಡುತ್ತಿದ್ದೀರಿ!",
           ["ಶಾಂತವಾಗಿ ಪಕ್ಕದಲ್ಲಿ ಕುಳಿತುಕೊಳ್ಳಿ.", "ಸಮಯ ಕೊಡಿ, ಅವರ ಮಾತನ್ನು ನೀವೇ ಮುಗಿಸಬೇಡಿ.", "ಪ್ರತಿ ಪ್ರಯತ್ನವನ್ನೂ ಹೊಗಳಿ."]),
    "ml": ("ഈ ആഴ്ച നിങ്ങൾ {n} തവണ പരിശീലിച്ചു. വളരെ നന്നായി!", "ഇങ്ങനെ തുടരൂ, നിങ്ങൾ നന്നായി ചെയ്യുന്നു!",
           ["ശാന്തമായി അടുത്തിരിക്കുക.", "സമയം കൊടുക്കുക, അവരുടെ വാക്കുകൾ നിങ്ങൾ പൂർത്തിയാക്കരുത്.", "ഓരോ ശ്രമത്തെയും അഭിനന്ദിക്കുക."]),
    "mr": ("या आठवड्यात तुम्ही {n} वेळा सराव केला. छान!", "असेच चालू ठेवा, तुम्ही छान करत आहात!",
           ["शांतपणे शेजारी बसा.", "वेळ द्या, त्यांचे शब्द तुम्ही पूर्ण करू नका.", "प्रत्येक प्रयत्नाचे कौतुक करा."]),
    "gu": ("આ અઠવાડિયે તમે {n} વાર અભ્યાસ કર્યો. ખૂબ સરસ!", "આમ જ ચાલુ રાખો, તમે સરસ કરી રહ્યા છો!",
           ["શાંતિથી બાજુમાં બેસો.", "સમય આપો, તેમના શબ્દો તમે પૂરા ન કરો.", "દરેક પ્રયત્નની પ્રશંસા કરો."]),
    "pa": ("ਇਸ ਹਫ਼ਤੇ ਤੁਸੀਂ {n} ਵਾਰ ਅਭਿਆਸ ਕੀਤਾ। ਬਹੁਤ ਵਧੀਆ!", "ਇਸੇ ਤਰ੍ਹਾਂ ਜਾਰੀ ਰੱਖੋ, ਤੁਸੀਂ ਵਧੀਆ ਕਰ ਰਹੇ ਹੋ!",
           ["ਸ਼ਾਂਤੀ ਨਾਲ ਕੋਲ ਬੈਠੋ।", "ਸਮਾਂ ਦਿਓ, ਉਹਨਾਂ ਦੇ ਸ਼ਬਦ ਆਪ ਪੂਰੇ ਨਾ ਕਰੋ।", "ਹਰ ਕੋਸ਼ਿਸ਼ ਦੀ ਤਾਰੀਫ਼ ਕਰੋ।"]),
    "or": ("ଏହି ସପ୍ତାହରେ ଆପଣ {n} ଥର ଅଭ୍ୟାସ କଲେ। ବହୁତ ଭଲ!", "ଏମିତି ଜାରି ରଖନ୍ତୁ, ଆପଣ ଭଲ କରୁଛନ୍ତି!",
           ["ଶାନ୍ତ ଭାବେ ପାଖରେ ବସନ୍ତୁ।", "ସମୟ ଦିଅନ୍ତୁ, ତାଙ୍କ କଥା ଆପଣ ଶେଷ କରନ୍ତୁ ନାହିଁ।", "ପ୍ରତ୍ୟେକ ଚେଷ୍ଟାର ପ୍ରଶଂସା କରନ୍ତୁ।"]),
    "en": ("You practised {n} times this week. Well done!", "Keep going, you are doing well!",
           ["Sit calmly beside them.", "Give time; don't finish their words for them.", "Praise every try."]),
}


def report(p: dict, lang: str) -> dict:
    head, enc, tips = L10N.get(lang, L10N["en"])
    words = p.get("words", [])
    improving = [w["text"] for w in words if w.get("trend", 0) >= 8][:6]
    hard = [w["text"] for w in sorted(words, key=lambda w: w.get("latest_score", 100)) if w.get("latest_score", 100) < 70 and w["text"] not in improving][:6]
    pt = p.get("pattern_totals", {})
    top = sorted(pt.items(), key=lambda kv: -kv[1])[:3]
    et = p.get("error_type_totals", {})
    av = p.get("averages", {})
    obs = []
    for code, n in top:
        obs.append({"area": "articulation", "finding": f"{PATTERN_LABELS.get(code, code)} seen {n} times.",
                    "severity": "marked" if n > 10 else "moderate" if n > 4 else "mild"})
    if av.get("latency"):
        obs.append({"area": "word-finding", "finding": f"Average delay before answering: {av['latency']} s.",
                    "severity": "marked" if av["latency"] > 4 else "moderate" if av["latency"] > 2 else "mild"})
    if av.get("rate"):
        obs.append({"area": "fluency", "finding": f"Average speaking rate {av['rate']} syllables/s.",
                    "severity": "moderate" if (av["rate"] or 0) < 1.5 else "mild"})
    if p.get("needs_therapist_review"):
        nr = p["needs_therapist_review"]
        obs.append({"area": "consistency", "severity": "mild",
                    "finding": f"{len(nr)} tries could not be judged by the app (listeners disagreed or too little sound): "
                               f"{', '.join(sorted({x['word'] for x in nr}))}. Please listen and give a verdict."})
    moods = p.get("mood_checkins") or {}
    tired_sessions = p.get("sessions_with_tiredness", 0)
    if moods.get("tired") or tired_sessions:
        obs.append({"area": "mood-and-tiredness", "finding": f"Felt tired at the start of {moods.get('tired', 0)} session(s); "
                    f"voice showed tiredness in {tired_sessions} session(s).",
                    "severity": "moderate" if tired_sessions > 2 else "mild"})
    exr = p.get("exercise_results") or {}
    names = {"loud": ("breath-support", "Held 'aaa' {first}s → {latest}s (best {best}s)"),
             "ddk": ("articulation", "pa-ta-ka speed {first} → {latest} beats/s"),
             "sing": ("fluency", "Singing pitch range {first} → {latest} semitones"),
             "count": ("word-finding", "Counting accuracy {first} → {latest}")}
    for k, v in exr.items():
        area, tpl = names[k]
        obs.append({"area": area, "finding": tpl.format(**v), "severity": "mild"})
    wc = p.get("weekly_checks") or []
    if wc:
        obs.append({"area": "consistency", "finding": f"Weekly word check (no hints): {wc[0]['percent']}% → {wc[-1]['percent']}% over {len(wc)} check(s).",
                    "severity": "mild"})
    if et.get("semantic", 0) + et.get("perseveration", 0) > 2:
        profile = ("Several attempts replaced the target with another real word, which is consistent with "
                   "word-finding difficulty (anomic/semantic pattern). Please confirm clinically.")
    elif any(c in pt for c in ("aspiration", "voicing", "cluster_reduced", "final_deleted")):
        profile = ("Errors are mostly consistent sound simplifications (aspiration, voicing, final sounds) "
                   "with intact word choice, which is consistent with a dysarthria-like pattern. Please confirm clinically.")
    else:
        profile = "Not enough errors to suggest a pattern. Keep practising and review recordings."
    plan = []
    if hard:
        plan.append({"goal": "Improve accuracy on difficult words", "words": hard[:4], "frequency": "10 min daily",
                     "exercise": "Repeat-after-me with slow model, then first-sound cue; 3 tries per word."})
    if (av.get("latency") or 0) > 2.5:
        plan.append({"goal": "Faster word retrieval", "words": [w["text"] for w in words[:4]], "frequency": "5 min daily",
                     "exercise": "Picture naming with semantic cue (what it is used for) before the first-sound cue."})
    plan.append({"goal": "Keep gains on improving words", "words": improving[:4] or [w["text"] for w in words[:3]],
                 "frequency": "3 times a week", "exercise": "Use the word in a short phrase (e.g. 'I want ...')."})
    n = p.get("sessions_done", 0)
    headline = head.format(n=n) if n else enc
    return {
        "headline": headline,
        "summary_patient_language": (headline + " " + enc) if n else enc,
        "summary_therapist": (f"{p.get('sessions_done', 0)} sessions on {p.get('days_practised', 0)} days, "
                              f"{p.get('attempts', 0)} attempts. Average accuracy {av.get('accuracy', '-')}, clarity "
                              f"{av.get('clarity', '-')}, fluency {av.get('fluency', '-')}, voice {av.get('voice', '-')}. "
                              f"Improving: {', '.join(improving) or 'none yet'}. Still hard: {', '.join(hard) or 'none'}."),
        "observations": obs,
        "possible_profile": profile,
        "words_improving": improving,
        "words_hard": hard,
        "plan": plan,
        "mood_and_energy": (f"Mood check-ins: {moods.get('good', 0)} good, {moods.get('ok', 0)} okay, "
                            f"{moods.get('tired', 0)} tired. Tiredness signs in {tired_sessions} session(s). "
                            + ("Consider shorter sessions (3 words) or practising earlier in the day."
                               if (moods.get("tired", 0) + tired_sessions) > 2 else "Current session length seems fine.")),
        "next_week_focus_words": (hard + improving)[:6],
        "caregiver_tips": tips,
        "questions_for_therapist": ["Should we add more picture-naming or more repetition practice?",
                                    "Are the sound errors we see expected at this stage of recovery?"],
        "encouragement": enc,
        "source": "demo",
    }
