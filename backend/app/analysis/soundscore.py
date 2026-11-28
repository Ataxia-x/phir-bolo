"""
Sound-level scoring straight from the audio, without trusting the transcript.

Why: speech recognisers are trained to guess the most likely WORD, so they
often "auto-correct" unclear speech (the patient says "baani", the recogniser
writes "paani"), or give up and write nothing. For therapy we also need a
judgement of the SOUND itself. This module gives three transcript-free signals:

1. Syllable beats  - counts syllable "beats" (energy peaks) in the attempt and
                     compares with how many syllables the target has. A dropped
                     or added syllable shows up even if the recogniser hides it.
2. Model-voice match - compares the attempt with a model recording of the word
                     (the family's own recording, or Sarvam's voice) using
                     MFCC features + Dynamic Time Warping (DTW). DTW lines up
                     the two recordings even if the patient speaks 3x slower,
                     then measures how different each part sounds.
                     This gives a score per SYLLABLE (akshara), e.g. पा ✓ नी ✗.
3. Gemini per-syllable judgement (added in main.py when a key is set).

The DTW score is "relative": we compare the distance to the model voice with
the distance to the SAME model played backwards (same sounds, wrong order).
Being much closer to the forward version means the sounds came in the right
order and shape. 50 = chance, 100 = very close. It is experimental and is
shown as one opinion next to the others, never alone.
"""
from __future__ import annotations

import numpy as np

SR = 16000
HOP = 0.02   # 20 ms
WIN = 0.025  # 25 ms


# ---------------------------------------------------------------- features
def resample(x: np.ndarray, sr: int, to: int = SR) -> np.ndarray:
    if sr == to:
        return x
    n = int(len(x) * to / sr)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def _mel_filterbank(n_fft: int, n_mels: int = 26, sr: int = SR) -> np.ndarray:
    def hz2mel(h): return 2595 * np.log10(1 + h / 700)
    def mel2hz(m): return 700 * (10 ** (m / 2595) - 1)
    mels = np.linspace(hz2mel(80), hz2mel(7600), n_mels + 2)
    bins = np.floor((n_fft + 1) * mel2hz(mels) / sr).astype(int)
    fb = np.zeros((n_mels, n_fft // 2 + 1))
    for m in range(1, n_mels + 1):
        a, b, c = bins[m - 1], bins[m], bins[m + 1]
        for k in range(a, b):
            fb[m - 1, k] = (k - a) / max(b - a, 1)
        for k in range(b, c):
            fb[m - 1, k] = (c - k) / max(c - b, 1)
    return fb


_FB = _mel_filterbank(512)
_DCT = np.cos(np.pi / 26 * (np.arange(26)[None, :] + 0.5) * np.arange(13)[:, None])


def frames_db(x: np.ndarray):
    win, hop = int(WIN * SR), int(HOP * SR)
    if len(x) < win:
        x = np.pad(x, (0, win - len(x)))
    n = 1 + (len(x) - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    fr = x[idx]
    db = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-10)
    return fr, db


def mfcc(x: np.ndarray):
    x = np.append(x[0], x[1:] - 0.97 * x[:-1])  # pre-emphasis
    fr, db = frames_db(x)
    spec = np.abs(np.fft.rfft(fr * np.hamming(fr.shape[1]), 512)) ** 2
    mel = np.log(spec @ _FB.T + 1e-8)
    c = mel @ _DCT.T
    return c[:, 1:], db  # drop c0 (loudness) so a soft voice isn't penalised


def voiced_span(db: np.ndarray):
    floor = np.percentile(db, 10)
    thr = max(floor + 9, np.percentile(db, 98) - 30)
    v = np.where(db > thr)[0]
    if len(v) < 3:
        return None
    return int(v[0]), int(v[-1]) + 1


# ---------------------------------------------------------------- 1. syllable beats
def syllable_nuclei(x: np.ndarray) -> list[float]:
    """Times (s) of syllable nuclei: peaks of band-limited (300-3000 Hz) energy."""
    win, hop = int(WIN * SR), int(0.01 * SR)
    if len(x) < win * 2:
        return []
    n = 1 + (len(x) - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * np.hanning(win), 512)) ** 2
    f = np.fft.rfftfreq(512, 1 / SR)
    band = spec[:, (f > 300) & (f < 3000)].sum(axis=1)
    e = 10 * np.log10(band + 1e-10)
    k = np.ones(7) / 7
    e = np.convolve(e, k, mode="same")  # ~70 ms smoothing
    floor, top = np.percentile(e, 10), np.percentile(e, 99)
    thr = max(floor + 10, top - 25)
    peaks, last = [], -999
    for i in range(1, len(e) - 1):
        if e[i] > thr and e[i] >= e[i - 1] and e[i] > e[i + 1]:
            # prominence: dip of >= 3 dB to the previous kept peak
            if peaks and i - last < 12:  # closer than 120 ms: keep the higher one
                if e[i] > e[last]:
                    peaks[-1], last = i, i
                continue
            if peaks and np.min(e[last:i + 1]) > min(e[last], e[i]) - 3:
                if e[i] > e[last]:
                    peaks[-1], last = i, i
                continue
            peaks.append(i)
            last = i
    return [p * hop / SR for p in peaks]


def beats_score(nuclei: list[float], expected: int) -> dict:
    n = len(nuclei)
    if expected <= 0:
        return {"detected": n, "expected": expected, "score": None}
    score = max(0.0, 1 - abs(n - expected) / expected)
    note = ("syllable count matches" if n == expected else
            f"{expected - n} syllable(s) fewer than expected" if n < expected else
            f"{n - expected} extra syllable beat(s) (repetition or added sound?)")
    return {"detected": n, "expected": expected, "score": round(100 * score), "note": note}


def rhythm(nuclei: list[float]) -> dict:
    """Rate and regularity of syllable beats (for pa-ta-ka practice)."""
    if len(nuclei) < 3:
        return {"rate_sps": None, "regularity": None, "beats": len(nuclei)}
    iv = np.diff(nuclei)
    rate = (len(nuclei) - 1) / max(nuclei[-1] - nuclei[0], 1e-3)
    cv = float(np.std(iv) / max(np.mean(iv), 1e-3))
    return {"rate_sps": round(float(rate), 2), "regularity": round(max(0.0, 1 - cv), 2), "beats": len(nuclei)}


# ---------------------------------------------------------------- 2. model-voice match (DTW)
def _cmvn(c):
    return (c - c.mean(axis=0)) / (c.std(axis=0) + 1e-6)


def _dtw(A: np.ndarray, B: np.ndarray):
    """Classic DTW on cosine distance. Returns (avg path cost, path, local cost matrix)."""
    An = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-9)
    Bn = B / (np.linalg.norm(B, axis=1, keepdims=True) + 1e-9)
    C = 1 - An @ Bn.T
    n, m = C.shape
    D = np.full((n + 1, m + 1), np.inf)
    D[0, 0] = 0
    for i in range(1, n + 1):
        row_prev, row = D[i - 1], D[i]
        ci = C[i - 1]
        for j in range(1, m + 1):
            best = row_prev[j - 1]
            if row_prev[j] < best:
                best = row_prev[j]
            if row[j - 1] < best:
                best = row[j - 1]
            row[j] = ci[j - 1] + best
    i, j, path = n, m, []
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        k = np.argmin([D[i - 1, j - 1], D[i - 1, j], D[i, j - 1]])
        if k == 0:
            i, j = i - 1, j - 1
        elif k == 1:
            i -= 1
        else:
            j -= 1
    path.reverse()
    return D[n, m] / len(path), path, C


def _downsample_frames(c, max_frames=160):
    if len(c) <= max_frames:
        return c, 1
    step = int(np.ceil(len(c) / max_frames))
    return c[::step], step


def model_match(attempt: np.ndarray, reference: np.ndarray, units: list[str]) -> dict | None:
    """Compare the attempt with a model recording; score overall and per syllable."""
    ca, dba = mfcc(attempt)
    cr, dbr = mfcc(reference)
    sa, sr_ = voiced_span(dba), voiced_span(dbr)
    if not sa or not sr_:
        return None
    A = _cmvn(ca[sa[0]:sa[1]])
    R = _cmvn(cr[sr_[0]:sr_[1]])
    if len(A) < 4 or len(R) < 4:
        return None
    A, _ = _downsample_frames(A)
    R, _ = _downsample_frames(R)
    d_fwd, path, C = _dtw(R, A)
    d_rev, _, _ = _dtw(R[::-1], A)
    sim = d_rev / (d_fwd + d_rev + 1e-9)          # 0.5 = chance
    overall = float(np.clip((sim - 0.5) / 0.2, 0, 1) * 100)

    # per-syllable: split the model recording into len(units) parts at energy dips
    seg = _split_reference(dbr[sr_[0]:sr_[1]], len(units), len(R))
    per = []
    for k, (s, e) in enumerate(seg):
        pts = [(i, j) for i, j in path if s <= i < e]
        if not pts:
            per.append({"unit": units[k], "score": None, "status": "unknown"})
            continue
        local = float(np.mean([C[i, j] for i, j in pts]))
        # attempt frames used by this syllable vs expected share: very short = rushed/dropped
        span = len({j for _, j in pts}) / max(len(A), 1)
        share = (e - s) / max(len(R), 1)
        rel = d_rev / (local + d_rev + 1e-9)
        sc = float(np.clip((rel - 0.5) / 0.2, 0, 1) * 100)
        if span < 0.3 * share:
            sc *= 0.6
        per.append({"unit": units[k], "score": round(sc), "status": "ok" if sc >= 65 else "unclear" if sc >= 40 else "changed"})
    return {"score": round(overall), "forward_cost": round(float(d_fwd), 3), "reversed_cost": round(float(d_rev), 3),
            "per_syllable": per}


def _split_reference(db: np.ndarray, n_units: int, n_frames_ds: int):
    """Boundaries (in downsampled frame indices) splitting the reference into syllables."""
    L = len(db)
    if n_units <= 1:
        return [(0, n_frames_ds)]
    sm = np.convolve(db, np.ones(5) / 5, mode="same")
    cuts = []
    for k in range(1, n_units):
        centre = int(L * k / n_units)
        lo, hi = max(1, centre - L // (2 * n_units)), min(L - 1, centre + L // (2 * n_units))
        cuts.append(lo + int(np.argmin(sm[lo:hi])) if hi > lo else centre)
    edges = [0] + sorted(cuts) + [L]
    scale = n_frames_ds / L
    return [(int(edges[i] * scale), max(int(edges[i] * scale) + 1, int(edges[i + 1] * scale))) for i in range(n_units)]


# ---------------------------------------------------------------- combine
def combine(beats: dict | None, match: dict | None, ai_syllables: list | None, units: list[str]) -> dict:
    """One 'sound score' + a per-syllable verdict from all available opinions."""
    parts = {}
    if beats and beats.get("score") is not None:
        parts["syllable_beats"] = beats["score"]
    if match:
        parts["model_voice_match"] = match["score"]
    ai_map = {}
    if ai_syllables:
        ok = sum(1 for s in ai_syllables if s.get("status") == "ok")
        parts["ai_listener"] = round(100 * ok / max(len(ai_syllables), 1))
        for k, s in enumerate(ai_syllables):
            ai_map[k] = s
    weights = {"syllable_beats": 0.25, "model_voice_match": 0.35, "ai_listener": 0.4}
    score = None
    if parts:
        tot = sum(weights[k] for k in parts)
        score = round(sum(parts[k] * weights[k] for k in parts) / tot)
    per = []
    for k, u in enumerate(units):
        m = (match or {}).get("per_syllable", [])
        mm = m[k] if k < len(m) else None
        a = ai_map.get(k)
        status = (a or {}).get("status") or (mm or {}).get("status") or "unknown"
        per.append({"unit": u, "status": status, "dtw": (mm or {}).get("score"), "ai": (a or {}).get("status"),
                    "heard": (a or {}).get("heard")})
    return {"score": score, "parts": parts, "per_syllable": per}
