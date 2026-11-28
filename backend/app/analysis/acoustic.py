"""
Acoustic analysis of one recorded attempt (16 kHz mono WAV).

The transcript tells us WHAT was said; the sound wave tells us HOW it was
said. These measures are the ones speech therapists use when they listen to
slurred speech (dysarthria) and word-finding problems (aphasia):

- response latency : how long before the patient started speaking
                     (long delays are a sign of word-finding effort)
- pauses           : count, total and longest silence inside the answer
- speaking rate    : syllables per second (slow = effortful / slurred)
- loudness         : average level in dBFS (soft voice is common after stroke)
- signal-to-noise  : speech level vs background (is the TV on?)
- pitch range      : variation in semitones (flat = "monotone", a dysarthria sign)
- voice steadiness : how much loudness wobbles while voicing

All of this is computed with numpy only (no keys, no internet).
"""
from __future__ import annotations

import io
import wave

import numpy as np

FRAME_MS, HOP_MS = 30, 10


def read_wav(data: bytes) -> tuple[np.ndarray, int]:
    with wave.open(io.BytesIO(data), "rb") as w:
        sr, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    if width == 2:
        x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif width == 4:
        x = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    else:
        x = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128) / 128.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def _frames(x: np.ndarray, sr: int):
    flen, hop = int(sr * FRAME_MS / 1000), int(sr * HOP_MS / 1000)
    if len(x) < flen:
        x = np.pad(x, (0, flen - len(x)))
    n = 1 + (len(x) - flen) // hop
    idx = np.arange(flen)[None, :] + hop * np.arange(n)[:, None]
    return x[idx], hop


def _pitch(frame: np.ndarray, sr: int) -> float | None:
    """Autocorrelation pitch estimate for one frame (70-400 Hz)."""
    f = frame - frame.mean()
    if np.max(np.abs(f)) < 1e-4:
        return None
    ac = np.correlate(f, f, mode="full")[len(f) - 1:]
    lo, hi = int(sr / 400), int(sr / 70)
    if hi >= len(ac):
        return None
    seg = ac[lo:hi]
    k = int(np.argmax(seg)) + lo
    if ac[0] <= 0 or ac[k] / ac[0] < 0.35:  # weak periodicity: unvoiced/noise
        return None
    return sr / k


def analyze(x: np.ndarray, sr: int, syllables: int = 1) -> dict:
    duration = len(x) / sr
    if duration < 0.2:
        return {"duration_s": round(duration, 2), "speech_detected": False, "quality": "too_short"}

    frames, hop = _frames(x, sr)
    rms = np.sqrt(np.mean(frames ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    noise_floor = float(np.percentile(db, 10))
    peak = float(np.percentile(db, 98))
    threshold = max(noise_floor + 9.0, peak - 30.0, -55.0)
    voiced = db > threshold

    # smooth: fill gaps < 150 ms, drop blips < 80 ms
    voiced = _fill_short(voiced, int(150 / HOP_MS), True)
    voiced = _fill_short(voiced, int(80 / HOP_MS), False)

    t = np.arange(len(voiced)) * hop / sr
    clipping = float(np.mean(np.abs(x) > 0.98))
    if not voiced.any():
        return {"duration_s": round(duration, 2), "speech_detected": False, "noise_floor_db": round(noise_floor, 1),
                "peak_db": round(peak, 1), "quality": "silent" if peak < -45 else "noise_only"}

    segs = _segments(voiced)
    onset, offset = t[segs[0][0]], t[segs[-1][1] - 1] + FRAME_MS / 1000
    speech_span = max(offset - onset, 0.05)
    phonation = sum((e - s) for s, e in segs) * hop / sr
    gaps = [(t[segs[k + 1][0]] - t[segs[k][1] - 1]) for k in range(len(segs) - 1)]
    pauses = [g for g in gaps if g >= 0.25]
    longest_voiced = max((e - s) for s, e in segs) * hop / sr

    speech_db = db[voiced]
    level = float(np.mean(speech_db))
    snr = level - noise_floor

    # pitch on the louder voiced frames
    loud_idx = np.where(voiced & (db > level - 6))[0]
    step = max(1, len(loud_idx) // 120)
    f0 = [p for p in (_pitch(frames[i], sr) for i in loud_idx[::step]) if p]
    pitch = {}
    if len(f0) >= 5:
        f0 = np.array(f0)
        semis = 12 * np.log2(f0 / np.median(f0))
        semis = semis[np.abs(semis) < 12]  # discard octave errors
        pitch = {"median_hz": round(float(np.median(f0)), 1),
                 "range_semitones": round(float(np.percentile(semis, 90) - np.percentile(semis, 10)), 2),
                 "voiced_frames": int(len(f0))}

    steadiness = float(np.std(np.diff(speech_db))) if len(speech_db) > 3 else 0.0

    rate = syllables / speech_span
    artic = syllables / max(phonation, 0.05)
    return {
        "duration_s": round(duration, 2),
        "speech_detected": True,
        "response_latency_s": round(float(onset), 2),
        "speech_duration_s": round(float(speech_span), 2),
        "phonation_time_s": round(float(phonation), 2),
        "pause_count": len(pauses),
        "total_pause_s": round(float(sum(pauses)), 2),
        "longest_pause_s": round(float(max(pauses) if pauses else 0.0), 2),
        "pause_ratio": round(float(sum(pauses) / speech_span), 3),
        "longest_voiced_s": round(float(longest_voiced), 2),
        "syllables": syllables,
        "speech_rate_sps": round(float(rate), 2),
        "articulation_rate_sps": round(float(artic), 2),
        "loudness_dbfs": round(level, 1),
        "noise_floor_db": round(noise_floor, 1),
        "snr_db": round(float(snr), 1),
        "clipping_ratio": round(clipping, 4),
        "loudness_wobble_db": round(steadiness, 2),
        "pitch": pitch,
        "quality": _quality(level, snr, clipping),
        "envelope": [round(float(v), 1) for v in db[:: max(1, len(db) // 80)]][:80],
    }


def _quality(level, snr, clipping) -> str:
    if clipping > 0.01:
        return "too_loud"
    if level < -42:
        return "too_soft"
    if snr < 10:
        return "noisy"
    return "good"


def _fill_short(mask: np.ndarray, max_len: int, value: bool) -> np.ndarray:
    """Set runs of (not value) shorter than max_len, surrounded by value, to value."""
    m = mask.copy()
    n, i = len(m), 0
    while i < n:
        if m[i] != value:
            j = i
            while j < n and m[j] != value:
                j += 1
            if i > 0 and j < n and (j - i) < max_len:
                m[i:j] = value
            i = j
        else:
            i += 1
    return m


def _segments(mask: np.ndarray):
    segs, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            segs.append((i, j))
            i = j
        else:
            i += 1
    return segs


# ---------------------------------------------------------------------------
# Scores (0-100) shown to caregiver / therapist
# ---------------------------------------------------------------------------

def scores(text_res: dict, ac: dict, kind: str = "word", ai: dict | None = None, sound: float | None = None) -> dict:
    """Combine text and acoustic measures into five friendly scores."""
    accuracy = 100 * text_res.get("phoneme_accuracy", 0.0)
    if kind == "phrase":
        accuracy = 0.5 * accuracy + 50 * text_res.get("word_accuracy", 0.0)

    if not ac.get("speech_detected"):
        return {"accuracy": round(accuracy), "clarity": 0, "fluency": 0, "voice": 0, "sound": None,
                "overall": round(accuracy * 0.5)}

    # Fluency: latency, pauses, fillers, stutters, rate far from typical
    lat = ac["response_latency_s"]
    fl = 100.0
    fl -= max(0.0, lat - 1.5) * 8
    fl -= ac["pause_count"] * (6 if kind == "word" else 8)
    fl -= ac["longest_pause_s"] * 10
    fl -= 8 * len(text_res.get("fillers", [])) + 10 * text_res.get("stutter_events", 0)
    typical = (2.0, 6.5) if kind == "phrase" else (1.0, 6.0)
    r = ac["speech_rate_sps"]
    if r < typical[0]:
        fl -= (typical[0] - r) * 25
    elif r > typical[1]:
        fl -= (r - typical[1]) * 8
    fluency = _clip(fl)

    # Voice strength: loudness + noise + pitch variation
    v = 100.0
    v -= max(0.0, -30 - ac["loudness_dbfs"]) * 3
    v -= max(0.0, 20 - ac["snr_db"]) * 2
    rng = (ac.get("pitch") or {}).get("range_semitones")
    if rng is not None and kind == "phrase" and rng < 2.0:
        v -= (2.0 - rng) * 10  # monotone
    v -= min(20.0, max(0.0, ac["loudness_wobble_db"] - 3) * 4)
    voice = _clip(v)

    # Clarity: how understandable. Average of every opinion we have:
    # recogniser match, AI listener, and the transcript-free sound score.
    opinions = [accuracy]
    if ai and isinstance(ai.get("intelligibility"), (int, float)):
        opinions.append(float(ai["intelligibility"]))
    if sound is not None:
        opinions.append(float(sound))
    clarity = sum(opinions) / len(opinions)
    if ac["quality"] == "noisy":
        clarity = clarity * 0.9
    clarity = _clip(clarity)

    overall = _clip(0.45 * accuracy + 0.2 * clarity + 0.2 * fluency + 0.15 * voice)
    return {"accuracy": round(_clip(accuracy)), "clarity": round(clarity), "fluency": round(fluency),
            "voice": round(voice), "sound": None if sound is None else round(sound), "overall": round(overall)}


def _clip(v: float) -> float:
    return float(max(0.0, min(100.0, v)))
