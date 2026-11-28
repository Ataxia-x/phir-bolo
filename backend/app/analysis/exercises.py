"""
Scoring for the extra therapy exercises. Each one is a well-known task in
speech therapy after stroke:

- loud  : "Say 'aaa' loudly and as long as you can" - voice strength and breath
          support (used in loudness-focused therapy for soft, weak voices).
          Measures maximum phonation time and loudness.
- ddk   : "pa-ta-ka" repetition (diadochokinesis) - how fast and how evenly
          the lips (pa), tongue tip (ta) and back of tongue (ka) can move.
          Classic test for slurred speech (dysarthria).
- sing  : Melodic intonation - singing a short phrase on a simple tune.
          Singing uses different brain pathways and often helps people with
          non-fluent aphasia get words out. Measures pitch movement + accuracy.
- count : Automatic speech - counting 1 to 5. Over-learned sequences are often
          easier than single words, and build confidence early in recovery.
"""
import unicodedata


def normalise_digits(text: str, number_words: list[str]) -> str:
    """'1 2 3' or '१ २ ३' -> number words, so counting can be compared to the target."""
    out = []
    for tok in text.split():
        digits = "".join(str(unicodedata.digit(c)) for c in tok if unicodedata.digit(c, None) is not None)
        if digits and len(digits) == len(tok) and 1 <= int(digits) <= len(number_words):
            out.append(number_words[int(digits) - 1])
        elif digits and len(digits) == len(tok) and len(digits) > 1 and all(1 <= int(d) <= len(number_words) for d in digits):
            out.extend(number_words[int(d) - 1] for d in digits)  # "12345"
        else:
            out.append(tok)
    return " ".join(out)


def score(kind: str, ac: dict, text_res: dict, rhythm: dict, loud_target_s: float = 6.0) -> dict:
    if not ac.get("speech_detected"):
        return {"kind": kind, "score": 0, "outcome": "none", "summary": "No voice detected"}
    if kind == "loud":
        dur = ac.get("longest_voiced_s", 0)
        lvl = ac.get("loudness_dbfs", -60)
        s_dur = min(1.0, dur / loud_target_s)
        s_lvl = min(1.0, max(0.0, (lvl + 45) / 25))  # -45 dBFS -> 0, -20 dBFS -> 1
        sc = round(100 * (0.6 * s_dur + 0.4 * s_lvl))
        outcome = "clear" if dur >= 0.7 * loud_target_s and lvl >= -32 else "close"
        return {"kind": kind, "score": sc, "outcome": outcome, "max_phonation_s": dur, "loudness_dbfs": lvl,
                "target_s": loud_target_s, "steadiness_db": ac.get("loudness_wobble_db"),
                "norm": "Healthy adults 65+ hold about 14-15 s (younger adults 20-30 s); after a stroke the therapist sets the goal",
                "summary": f"Held the sound for {dur:.1f}s (goal {loud_target_s:.0f}s) at {lvl:.0f} dBFS"}
    if kind == "ddk":
        rate, reg = rhythm.get("rate_sps"), rhythm.get("regularity")
        if rate is None:
            return {"kind": kind, "score": 10, "outcome": "close", "beats": rhythm.get("beats", 0),
                    "summary": "Fewer than 3 syllable beats heard"}
        sc = round(70 * min(1.0, rate / 4.5) + 30 * (reg or 0))
        outcome = "clear" if rate >= 2.5 and (reg or 0) >= 0.55 else "close"
        return {"kind": kind, "score": sc, "outcome": outcome, "rate_sps": rate, "regularity": reg,
                "beats": rhythm.get("beats"),
                "norm": "Healthy adults 65+ say pa-ta-ka at roughly 3-8 syllables per second",
                "summary": f"{rhythm.get('beats')} beats at {rate} per second, evenness {round(100 * (reg or 0))}%"}
    if kind == "sing":
        rng = (ac.get("pitch") or {}).get("range_semitones") or 0
        acc = text_res.get("word_accuracy", 0) * 0.5 + text_res.get("phoneme_accuracy", 0) * 0.5
        sc = round(50 * acc + 50 * min(1.0, rng / 5))
        outcome = "clear" if acc >= 0.65 and rng >= 3 else "close" if acc >= 0.35 or rng >= 3 else "unsure"
        return {"kind": kind, "score": sc, "outcome": outcome, "pitch_range_semitones": rng, "accuracy": round(acc, 2),
                "summary": f"Tune moved {rng:.1f} semitones; words {round(100 * acc)}% right"}
    if kind == "count":
        wa = text_res.get("word_accuracy", 0)
        n = sum(1 for w in text_res.get("word_results", []) if w["status"] == "correct")
        return {"kind": kind, "score": round(100 * (0.6 * wa + 0.4 * text_res.get("phoneme_accuracy", 0))),
                "outcome": "clear" if wa >= 0.8 else "close" if wa >= 0.4 else "unsure", "word_accuracy": wa,
                "summary": f"{n} of {len(text_res.get('word_results', []))} numbers clear"}
    return {}
