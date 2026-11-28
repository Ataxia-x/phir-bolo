"""
Mood and tiredness check.

People after a stroke tire quickly, and practising while exhausted is
discouraging. Before a session the patient (or caregiver) says or taps how
they feel. During the session we watch the voice for signs of tiredness,
comparing the latest tries with the first tries of the same session:

  voice getting softer     loudness drop (dB)
  speech getting slower    speaking-rate drop (%)
  longer to start          response-latency increase (s)
  more mistakes            score drop
  flatter voice            pitch-range narrowing
  several hard tries in a row

These add up to a 0-100 tiredness score. Above 60 the app gently asks
"You seem a little tired. Shall we stop here?" - the patient decides.
"""
from statistics import median

from ..content import MOOD_WORDS


def mood_from_text(text: str) -> str | None:
    low = (text or "").lower()
    for mood in ("tired", "bad", "good"):  # tired/bad checked first: "not good" style answers
        if any(w in low for w in MOOD_WORDS[mood]):
            return "tired" if mood in ("tired", "bad") else "good"
    return "ok" if low.strip() else None


def _m(vals):
    vals = [v for v in vals if v is not None]
    return median(vals) if vals else None


def tiredness(attempts: list[dict], mood: str | None, minutes: float = 0) -> dict:
    """attempts: this session's analyses in order (each with 'acoustic', 'scores', 'outcome')."""
    signals, score = [], 0
    if mood == "tired":
        score += 15
        signals.append("said they feel tired at the start")
    speech = [a for a in attempts if (a.get("acoustic") or {}).get("speech_detected")]
    if len(speech) >= 3:
        first, last = speech[:2], speech[-2:]

        def g(rows, key, sub=None):
            out = []
            for r in rows:
                v = (r.get("acoustic") or {}).get(key)
                if sub:
                    v = (v or {}).get(sub)
                out.append(v)
            return _m(out)

        l0, l1 = g(first, "loudness_dbfs"), g(last, "loudness_dbfs")
        if l0 is not None and l1 is not None and l0 - l1 >= 4:
            score += 35 if l0 - l1 >= 7 else 25
            signals.append(f"voice {l0 - l1:.0f} dB softer than at the start")
        r0, r1 = g(first, "speech_rate_sps"), g(last, "speech_rate_sps")
        if r0 and r1 and r1 < 0.75 * r0:
            score += 20
            signals.append(f"speaking {round(100 * (1 - r1 / r0))}% slower")
        t0, t1 = g(first, "response_latency_s"), g(last, "response_latency_s")
        if t0 is not None and t1 is not None and (t1 - t0 >= 2 or (t0 > 0.3 and t1 > 1.8 * t0 and t1 - t0 >= 1)):
            score += 20
            signals.append(f"taking {t1 - t0:.1f}s longer to start")
        p0, p1 = g(first, "pitch", "range_semitones"), g(last, "pitch", "range_semitones")
        if p0 and p1 is not None and p0 >= 2 and p1 < 0.6 * p0:
            score += 10
            signals.append("voice becoming flatter")
    sc = [(a.get("scores") or {}).get("overall") for a in attempts]
    sc = [s for s in sc if s is not None]
    if len(sc) >= 4 and _m(sc[:2]) - _m(sc[-2:]) >= 20:
        score += 20
        signals.append("scores dropping")
    streak = 0
    for a in reversed(attempts):
        if a.get("outcome") in ("clear",):
            break
        streak += 1
    if streak >= 3:
        score += 15
        signals.append(f"{streak} hard tries in a row")
    if minutes > 15:
        score += 10
        signals.append(f"{minutes:.0f} minutes of practice")
    score = min(100, score)
    return {"score": score, "signals": signals, "suggest_stop": score >= 60 and len(attempts) >= 3}
