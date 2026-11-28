"""
Phonetic comparison of what the patient was ASKED to say (target) with what
the speech recogniser HEARD (transcript).

Why this exists
---------------
Plain "transcript == target?" is useless for speech therapy: a stroke
survivor who says "pani" instead of "paani", or "chai" instead of "paani",
has two completely different problems (a vowel-length slip vs. a word-finding
error). So we:

1. Convert both texts to a common sequence of sound units ("phonemes")
   in Roman letters, for ANY Indian script (Hindi, Bengali, Tamil ...) or
   Roman text. All Brahmic scripts in Unicode share the same layout, so one
   table covers nine scripts.
2. Align the two sequences with a weighted edit distance, where swapping
   similar sounds (p/ph, t/d, aa/a) costs less than swapping unrelated ones.
3. Read the alignment to name the error patterns a speech therapist cares
   about: dropped final sounds, aspiration lost, voicing errors, swapped
   sounds, extra sounds, and word-level errors (a different real word,
   a made-up word, a repeated earlier word, a cut-off word, stuttering).

Everything here runs offline with no API keys.
"""
from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------------------
# 1. Script -> phoneme tokens
# ---------------------------------------------------------------------------

SCRIPT_BASES = {
    0x0900: "deva", 0x0980: "beng", 0x0A00: "guru", 0x0A80: "gujr", 0x0B00: "orya",
    0x0B80: "taml", 0x0C00: "telu", 0x0C80: "knda", 0x0D00: "mlym",
}
DRAVIDIAN = {"taml", "telu", "knda", "mlym"}
# Languages where a word-final inherent "a" is not pronounced (paani, ghar).
SCHWA_DELETING = {"hi", "mr", "pa", "gu", "bn", "en"}

# Offsets inside a 128-code-point script block (same for all nine scripts).
IND_VOWELS = {0x05: "a", 0x06: "aa", 0x07: "i", 0x08: "ii", 0x09: "u", 0x0A: "uu",
              0x0B: "ri", 0x0C: "li", 0x0D: "e", 0x0E: "e", 0x0F: "e", 0x10: "ai",
              0x11: "o", 0x12: "o", 0x13: "o", 0x14: "au", 0x60: "rii"}
MATRAS = {0x3E: "aa", 0x3F: "i", 0x40: "ii", 0x41: "u", 0x42: "uu", 0x43: "ri", 0x44: "rii",
          0x45: "e", 0x46: "e", 0x47: "e", 0x48: "ai", 0x49: "o", 0x4A: "o", 0x4B: "o", 0x4C: "au",
          0x62: "li", 0x63: "lii"}
CONSONANTS = {0x15: "k", 0x16: "kh", 0x17: "g", 0x18: "gh", 0x19: "ng", 0x1A: "ch", 0x1B: "chh",
              0x1C: "j", 0x1D: "jh", 0x1E: "ny", 0x1F: "T", 0x20: "Th", 0x21: "D", 0x22: "Dh",
              0x23: "N", 0x24: "t", 0x25: "th", 0x26: "d", 0x27: "dh", 0x28: "n", 0x29: "n",
              0x2A: "p", 0x2B: "ph", 0x2C: "b", 0x2D: "bh", 0x2E: "m", 0x2F: "y", 0x30: "r",
              0x31: "R", 0x32: "l", 0x33: "L", 0x34: "zh", 0x35: "v", 0x36: "sh", 0x37: "Sh",
              0x38: "s", 0x39: "h",
              # precomposed nukta letters (Devanagari/Bengali/Gurmukhi/Odia)
              0x58: "q", 0x59: "kh", 0x5A: "g", 0x5B: "z", 0x5C: "R", 0x5D: "Rh", 0x5E: "f",
              0x5F: "y", 0x71: "v"}
NUKTA_SHIFT = {"k": "q", "kh": "kh", "g": "g", "j": "z", "D": "R", "Dh": "Rh", "ph": "f", "y": "y"}
# Malayalam "chillu" letters: consonants that never carry a vowel.
CHILLU = {0x0D7A: "N", 0x0D7B: "n", 0x0D7C: "r", 0x0D7D: "l", 0x0D7E: "L", 0x0D7F: "k",
          0x0D54: "m", 0x0D55: "y", 0x0D56: "zh", 0x09CE: "t"}
SIGN_CANDRABINDU, SIGN_ANUSVARA, SIGN_VISARGA = 0x01, 0x02, 0x03
VIRAMA, NUKTA = 0x4D, 0x3C

VOWELS = {"a", "aa", "i", "ii", "u", "uu", "e", "ee", "ai", "o", "oo", "au", "ri", "rii", "li", "lii"}

LATIN_UNITS = [  # longest first; maps romanised spellings to our tokens
    ("chh", "chh"), ("aa", "aa"), ("ee", "ii"), ("ii", "ii"), ("oo", "uu"), ("uu", "uu"),
    ("ai", "ai"), ("au", "au"), ("kh", "kh"), ("gh", "gh"), ("ch", "ch"), ("jh", "jh"),
    ("th", "th"), ("dh", "dh"), ("ph", "ph"), ("bh", "bh"), ("sh", "sh"), ("ck", "k"),
    ("a", "a"), ("e", "e"), ("i", "i"), ("o", "o"), ("u", "u"), ("b", "b"), ("c", "k"),
    ("d", "d"), ("f", "f"), ("g", "g"), ("h", "h"), ("j", "j"), ("k", "k"), ("l", "l"),
    ("m", "m"), ("n", "n"), ("p", "p"), ("q", "k"), ("r", "r"), ("s", "s"), ("t", "t"),
    ("v", "v"), ("w", "v"), ("x", "ks"), ("y", "y"), ("z", "z"),
]


def _script_of(ch: str):
    cp = ord(ch)
    base = cp & ~0x7F
    if base in SCRIPT_BASES:
        return SCRIPT_BASES[base], cp - base
    return None, None


def is_latin(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and all(ord(c) < 0x250 for c in letters)


def split_words(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text or "")
    text = text.replace("‌", "").replace("‍", "")
    return [w for w in re.split(r"[\s\.,!?;:।॥\"'()\-–—…]+", text) if w]


def _latin_word(word: str) -> list[str]:
    word = unicodedata.normalize("NFKD", word.lower())
    word = "".join(c for c in word if "a" <= c <= "z")
    out, i = [], 0
    while i < len(word):
        for src, tok in LATIN_UNITS:
            if word.startswith(src, i):
                out.extend(tok) if tok == "ks" else out.append(tok)
                i += len(src)
                break
        else:
            i += 1
    # collapse double letters (paani/panni both fine) except vowels handled above
    collapsed = []
    for t in out:
        if not collapsed or t != collapsed[-1] or t in VOWELS:
            collapsed.append(t)
    if collapsed and collapsed[-1] == "h" and len(collapsed) > 1:  # "haan" vs "han" etc.
        pass
    return [t if t != "ks" else "k" for t in collapsed]


def _indic_word(word: str, lang: str) -> list[str]:
    """Convert one word in any Brahmic script to phoneme tokens."""
    out: list[str] = []
    pending_consonant = False  # last token is a consonant still waiting for its vowel
    geminate_next = False
    script = None
    chars = list(word)
    for idx, ch in enumerate(chars):
        cp = ord(ch)
        if cp in CHILLU:
            if pending_consonant:
                out.append("a")
            out.append(CHILLU[cp])
            pending_consonant = False
            continue
        sc, off = _script_of(ch)
        if sc is None:
            continue
        script = sc
        dravid = sc in DRAVIDIAN
        if off in CONSONANTS:
            if pending_consonant:
                out.append("a")  # inherent vowel of the previous consonant
            tok = CONSONANTS[off]
            if geminate_next:
                out.append(tok)
                geminate_next = False
            out.append(tok)
            pending_consonant = True
        elif off == NUKTA and out:
            out[-1] = NUKTA_SHIFT.get(out[-1], out[-1])
        elif off in MATRAS:
            v = MATRAS[off]
            if dravid and off in (0x47, 0x4B):
                v = "ee" if off == 0x47 else "oo"
            out.append(v)
            pending_consonant = False
        elif off == VIRAMA:
            pending_consonant = False
        elif off in IND_VOWELS:
            if pending_consonant:
                out.append("a")
            v = IND_VOWELS[off]
            if dravid and off in (0x0F, 0x13):
                v = "ee" if off == 0x0F else "oo"
            out.append(v)
            pending_consonant = False
        elif off in (SIGN_CANDRABINDU, SIGN_ANUSVARA) or (sc == "guru" and off == 0x70):
            if pending_consonant:
                out.append("a")
                pending_consonant = False
            out.append("~" if off == SIGN_CANDRABINDU else "M")
        elif off == SIGN_VISARGA:
            if pending_consonant:
                out.append("a")
                pending_consonant = False
            out.append("h")
        elif sc == "guru" and off == 0x71:  # addak: doubles the next consonant
            if pending_consonant:
                out.append("a")
                pending_consonant = False
            geminate_next = True
        elif off == 0x57 and out and out[-1] in ("e", "o"):  # Tamil/Malayalam au length mark
            out[-1] = "au"
    if pending_consonant:
        # word-final inherent vowel: silent in Hindi-like languages ("ghar"),
        # pronounced in Dravidian/Odia ("mane", "ghara")
        if not (lang in SCHWA_DELETING and len(out) > 1) or script in DRAVIDIAN:
            out.append("a")
    return out


def word_to_phonemes(word: str, lang: str) -> list[str]:
    if is_latin(word):
        return _latin_word(word)
    return _indic_word(word, lang)


def to_phonemes(text: str, lang: str) -> list[list[str]]:
    return [p for p in (word_to_phonemes(w, lang) for w in split_words(text)) if p]


# ---------------------------------------------------------------------------
# 2. Weighted alignment
# ---------------------------------------------------------------------------

def _pairs(*pairs):
    s = set()
    for a, b in pairs:
        s.add((a, b)); s.add((b, a))
    return s


ASPIRATION = _pairs(("k", "kh"), ("g", "gh"), ("ch", "chh"), ("j", "jh"), ("T", "Th"), ("D", "Dh"),
                    ("t", "th"), ("d", "dh"), ("p", "ph"), ("b", "bh"))
VOICING = _pairs(("k", "g"), ("kh", "gh"), ("ch", "j"), ("chh", "jh"), ("T", "D"), ("Th", "Dh"),
                 ("t", "d"), ("th", "dh"), ("p", "b"), ("ph", "bh"), ("s", "z"), ("f", "v"))
RETROFLEX = _pairs(("T", "t"), ("Th", "th"), ("D", "d"), ("Dh", "dh"), ("N", "n"), ("L", "l"),
                   ("Sh", "sh"), ("R", "r"), ("zh", "L"), ("Rh", "r"))
VOWEL_LENGTH = _pairs(("a", "aa"), ("i", "ii"), ("u", "uu"), ("e", "ee"), ("o", "oo"))
SIBILANT = _pairs(("s", "sh"), ("s", "Sh"), ("sh", "Sh"), ("ch", "s"), ("ch", "sh"), ("j", "z"))
NASAL = _pairs(("n", "m"), ("n", "N"), ("n", "ng"), ("n", "ny"), ("M", "n"), ("M", "m"), ("M", "~"))
LIQUID = _pairs(("r", "l"), ("l", "L"), ("r", "R"), ("l", "zh"))
STOPPING = _pairs(("ph", "f"), ("v", "b"), ("s", "t"), ("sh", "ch"), ("z", "j"))

PATTERN_LABELS = {
    "vowel_length": "Vowel length changed (e.g. 'aa' said as 'a')",
    "aspiration": "Breathy sound lost or added (e.g. 'kh' said as 'k')",
    "voicing": "Voiced/unvoiced swap (e.g. 'b' said as 'p')",
    "retroflex": "Tongue position changed (e.g. 'ट' said as 'त')",
    "sibilant": "Hissing sound changed (e.g. 'sh' said as 's')",
    "nasal": "Nasal sound changed or dropped",
    "liquid": "'r' / 'l' sounds confused",
    "stopping": "Continuous sound made abrupt (e.g. 'f' said as 'p')",
    "vowel_change": "Vowel changed to a different vowel",
    "consonant_change": "Consonant replaced by an unrelated one",
    "initial_deleted": "First sound left out",
    "final_deleted": "Last sound dropped",
    "cluster_reduced": "Consonant cluster simplified (e.g. 'dr' said as 'd')",
    "medial_deleted": "A sound in the middle left out",
    "addition": "Extra sound added",
    "metathesis": "Two sounds swapped in order",
}

PATTERN_CATEGORIES = [
    ("vowel_length", VOWEL_LENGTH, 0.25), ("aspiration", ASPIRATION, 0.35),
    ("voicing", VOICING, 0.45), ("retroflex", RETROFLEX, 0.35), ("sibilant", SIBILANT, 0.5),
    ("nasal", NASAL, 0.45), ("liquid", LIQUID, 0.5), ("stopping", STOPPING, 0.5),
]

LOOSE_MAP = {"T": "t", "Th": "th", "D": "d", "Dh": "dh", "N": "n", "L": "l", "R": "r", "Rh": "r",
             "zh": "l", "aa": "a", "ii": "i", "uu": "u", "ee": "e", "oo": "o", "M": "n", "Sh": "sh",
             "q": "k", "f": "ph", "ng": "n", "ny": "n", "~": "", "rii": "ri", "lii": "li"}


def loosen(seq: list[str]) -> list[str]:
    """Romanised text can't show vowel length or retroflex sounds, so when one
    side is Roman we compare on a coarser alphabet to avoid false errors."""
    return [t for t in (LOOSE_MAP.get(x, x) for x in seq) if t]


def sub_cost(a: str, b: str) -> tuple[float, str | None]:
    if a == b:
        return 0.0, None
    for name, pairs, cost in PATTERN_CATEGORIES:
        if (a, b) in pairs:
            return cost, name
    if a in VOWELS and b in VOWELS:
        return 0.6, "vowel_change"
    if (a in VOWELS) != (b in VOWELS):
        return 1.2, "consonant_change"
    return 1.0, "consonant_change"


def indel_cost(t: str) -> float:
    if t == "a":
        return 0.35  # schwa is often swallowed in natural speech
    if t in ("~", "M", "h"):
        return 0.5
    return 1.0


def align(target: list[str], spoken: list[str]):
    """Weighted Levenshtein alignment. Returns (cost, ops)."""
    n, m = len(target), len(spoken)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = D[i - 1][0] + indel_cost(target[i - 1])
    for j in range(1, m + 1):
        D[0][j] = D[0][j - 1] + indel_cost(spoken[j - 1])
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            c, _ = sub_cost(target[i - 1], spoken[j - 1])
            D[i][j] = min(D[i - 1][j - 1] + c,
                          D[i - 1][j] + indel_cost(target[i - 1]),
                          D[i][j - 1] + indel_cost(spoken[j - 1]))
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            c, cat = sub_cost(target[i - 1], spoken[j - 1])
            if abs(D[i][j] - (D[i - 1][j - 1] + c)) < 1e-9:
                ops.append({"op": "match" if c == 0 else "sub", "t": target[i - 1],
                            "s": spoken[j - 1], "cat": cat, "pos": i - 1})
                i, j = i - 1, j - 1
                continue
        if i > 0 and abs(D[i][j] - (D[i - 1][j] + indel_cost(target[i - 1]))) < 1e-9:
            ops.append({"op": "del", "t": target[i - 1], "s": None, "pos": i - 1})
            i -= 1
        else:
            ops.append({"op": "ins", "t": None, "s": spoken[j - 1], "pos": i})
            j -= 1
    ops.reverse()
    return D[n][m], ops


def similarity(target: list[str], spoken: list[str]) -> float:
    if not target:
        return 0.0
    cost, _ = align(target, spoken)
    norm = sum(indel_cost(t) for t in target)
    return max(0.0, 1.0 - cost / max(norm, 1e-6))


# ---------------------------------------------------------------------------
# 3. Reading the alignment like a therapist
# ---------------------------------------------------------------------------

def find_patterns(target: list[str], ops: list[dict]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}

    def add(code, example):
        found.setdefault(code, []).append(example)

    # metathesis: two adjacent substitutions that are each other's mirror
    skip = set()
    for k in range(len(ops) - 1):
        a, b = ops[k], ops[k + 1]
        if a["op"] == b["op"] == "sub" and a["t"] == b["s"] and a["s"] == b["t"]:
            add("metathesis", f"{a['t']}{b['t']} → {a['s']}{b['s']}")
            skip.update({k, k + 1})
    last = len(target) - 1
    for k, op in enumerate(ops):
        if k in skip or op["op"] == "match":
            continue
        if op["op"] == "sub":
            add(op["cat"], f"{op['t']} → {op['s']}")
        elif op["op"] == "del":
            if op["t"] == "a":
                continue  # swallowed schwa is normal
            p = op["pos"]
            neighbours = [target[x] for x in (p - 1, p + 1) if 0 <= x <= last]
            if op["t"] not in VOWELS and any(n not in VOWELS for n in neighbours):
                add("cluster_reduced", f"-{op['t']}")
            elif p == 0:
                add("initial_deleted", f"-{op['t']}")
            elif p == last or (p == last - 1 and target[last] == "a"):
                add("final_deleted", f"-{op['t']}")
            else:
                add("medial_deleted", f"-{op['t']}")
        elif op["op"] == "ins" and op["s"] != "a":
            add("addition", f"+{op['s']}")
    return found


FILLERS = {"um", "umm", "uh", "uhh", "hmm", "mm", "aa", "aaa", "er", "erm", "matlab", "woh", "वो",
           "मतलब", "अ", "आ", "उम", "हम्म"}


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", (text or "").strip().lower())


def compare(target_text: str, transcript: str, lang: str, vocabulary: list[str] | None = None,
            previous_target: str | None = None, stop_words: set | None = None) -> dict:
    """Full comparison of target vs transcript. See module docstring."""
    vocabulary = vocabulary or []
    t_words = split_words(target_text)
    s_words_all = split_words(transcript)
    fillers = [w for w in s_words_all if _norm(w) in FILLERS]
    s_words = [w for w in s_words_all if _norm(w) not in FILLERS]

    norm_tr = _norm(transcript)
    stop = bool(stop_words) and any(
        (sw in s_words_all or sw == norm_tr) if " " not in sw else sw in norm_tr
        for sw in (stop_words or set())) and _norm(target_text) not in (stop_words or set())

    loose = is_latin(target_text) != is_latin(transcript or target_text)

    def ph(word):
        p = word_to_phonemes(word, lang)
        return loosen(p) if loose else p

    t_ph = [ph(w) for w in t_words]
    s_ph = [ph(w) for w in s_words]

    result = {
        "target": target_text, "heard": transcript or "", "comparison_mode": "loose" if loose else "strict",
        "fillers": fillers, "stop_detected": stop, "extra_words": [], "word_results": [],
    }
    if not s_ph:
        result.update(phoneme_accuracy=0.0, word_accuracy=0.0, alignment=[], patterns={},
                      error_type="no_response", first_sound_ok=False,
                      target_phonemes=sum(t_ph, []), spoken_phonemes=[])
        return result

    # --- stutter / part-word repetition: "pa pa paani" ---------------------
    stutter = 0
    for a, b in zip(s_ph, s_ph[1:]):
        if len(a) <= 3 and len(a) < len(b) and b[:len(a)] == a:
            stutter += 1
    for k in range(len(s_words) - 1):
        if _norm(s_words[k]) == _norm(s_words[k + 1]):
            stutter += 1

    if len(t_words) == 1:
        # Single target word: pick the best-matching stretch of the transcript
        # (recognisers sometimes split "paani" into "paa ni").
        candidates = []
        for i in range(len(s_ph)):
            for j in range(i + 1, min(len(s_ph), i + 3) + 1):
                seq = sum(s_ph[i:j], [])
                candidates.append((similarity(t_ph[0], seq), i, j, seq))
        best_sim, bi, bj, best_seq = max(candidates, key=lambda c: c[0])
        heard_word = " ".join(s_words[bi:bj])
        result["extra_words"] = s_words[:bi] + s_words[bj:]
        _, ops = align(t_ph[0], best_seq)
        result["word_results"] = [{"target": t_words[0], "heard": heard_word,
                                   "similarity": round(best_sim, 3), "status": _status(best_sim)}]
        target_flat, spoken_flat, phon_acc = t_ph[0], best_seq, best_sim
    else:
        # Phrase: align words first (like word error rate), then sounds.
        word_ops = _align_words(t_ph, s_ph)
        wr, extra = [], []
        for op in word_ops:
            if op[0] == "ins":
                extra.append(s_words[op[2]])
                continue
            ti, si = op[1], op[2]
            sim = similarity(t_ph[ti], s_ph[si]) if si is not None else 0.0
            wr.append({"target": t_words[ti], "heard": s_words[si] if si is not None else "",
                       "similarity": round(sim, 3), "status": _status(sim) if si is not None else "missing"})
        result["word_results"], result["extra_words"] = wr, extra
        target_flat, spoken_flat = sum(t_ph, []), sum(s_ph, [])
        _, ops = align(target_flat, spoken_flat)
        phon_acc = similarity(target_flat, spoken_flat)

    patterns = find_patterns(target_flat, ops)
    word_acc = sum(1 for w in result["word_results"] if w["status"] == "correct") / max(len(t_words), 1)
    result.update(
        target_phonemes=target_flat, spoken_phonemes=spoken_flat, alignment=ops,
        phoneme_accuracy=round(phon_acc, 3), word_accuracy=round(word_acc, 3),
        patterns={k: {"label": PATTERN_LABELS[k], "examples": v} for k, v in patterns.items()},
        first_sound_ok=bool(ops) and ops[0]["op"] == "match",
        stutter_events=stutter,
    )
    result["error_type"] = _classify(result, t_words, s_words, lang, vocabulary, previous_target, loose)
    return result


def _status(sim: float) -> str:
    return "correct" if sim >= 0.85 else "close" if sim >= 0.5 else "different"


def _align_words(t_ph, s_ph):
    n, m = len(t_ph), len(s_ph)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = i
    for j in range(1, m + 1):
        D[0][j] = j
    sims = [[similarity(t_ph[i], s_ph[j]) for j in range(m)] for i in range(n)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j - 1] + (1 - sims[i - 1][j - 1]), D[i - 1][j] + 1, D[i][j - 1] + 1)
    ops, i, j = [], n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and abs(D[i][j] - (D[i - 1][j - 1] + 1 - sims[i - 1][j - 1])) < 1e-9:
            ops.append(("sub", i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and abs(D[i][j] - (D[i - 1][j] + 1)) < 1e-9:
            ops.append(("del", i - 1, None)); i -= 1
        else:
            ops.append(("ins", None, j - 1)); j -= 1
    return ops[::-1]


ERROR_TYPES = {
    "correct": "Said correctly",
    "minor_slip": "Very close: one small sound slip",
    "phonemic": "Sound-level errors: right word, some sounds changed (typical of slurred speech or phonemic paraphasia)",
    "semantic": "Said a different real word (word-finding difficulty / semantic paraphasia)",
    "perseveration": "Repeated the previous word again (perseveration)",
    "partial": "Started the word but did not finish it",
    "neologism": "Sounds did not match a known word (possible neologism or unclear speech)",
    "stutter": "Repeated the first part of the word (part-word repetition)",
    "no_response": "No words recognised",
}


def _classify(res, t_words, s_words, lang, vocabulary, previous_target, loose) -> str:
    acc = res["phoneme_accuracy"]
    heard = " ".join(w["heard"] for w in res["word_results"] if w["heard"]) or " ".join(s_words)
    heard_ph = sum((word_to_phonemes(w, lang) for w in split_words(heard)), [])
    if loose:
        heard_ph = loosen(heard_ph)
    if acc >= 0.92 and not res["patterns"]:
        return "stutter" if res.get("stutter_events") else "correct"
    # Did they say a different word from the practice list?
    others = [v for v in vocabulary if _norm(v) != _norm(" ".join(t_words))]
    if len(t_words) == 1 and acc < 0.7:
        for v in others:
            v_ph = sum(to_phonemes(v, lang), [])
            if loose:
                v_ph = loosen(v_ph)
            if v_ph and similarity(v_ph, heard_ph) >= 0.85:
                if previous_target and _norm(v) == _norm(previous_target):
                    return "perseveration"
                return "semantic"
    if res.get("stutter_events"):
        return "stutter"
    tgt = res["target_phonemes"]
    if 0 < len(heard_ph) < len(tgt) and similarity(tgt[:len(heard_ph)], heard_ph) >= 0.85:
        return "partial"
    if acc >= 0.8:
        return "minor_slip"
    if acc >= 0.45:
        return "phonemic"
    return "neologism"


def first_sound_cue(word: str, lang: str) -> str:
    """The first syllable (akshara) of a word, used as a cue: "paa..." for "paani"."""
    word = split_words(word)[0] if split_words(word) else word
    if is_latin(word):
        m = re.match(r"[^aeiou]*[aeiou]+", word, re.I)
        return m.group(0) if m else word[:2]
    out = ""
    for k, ch in enumerate(word):
        sc, off = _script_of(ch)
        out += ch
        nxt = word[k + 1] if k + 1 < len(word) else ""
        nsc, noff = _script_of(nxt) if nxt else (None, None)
        if off == VIRAMA or nxt in ("‌", "‍"):
            continue
        if noff is not None and (noff in MATRAS or noff in (VIRAMA, NUKTA, 0x01, 0x02, 0x03)):
            continue
        if sc is not None and len(out) >= 1:
            break
    return out


def syllable_count(phonemes: list[str]) -> int:
    return max(1, sum(1 for p in phonemes if p in VOWELS))


def aksharas(text: str) -> list[str]:
    """Split text into written syllables (aksharas): पानी -> [पा, नी], ভাত -> [ভা, ত].
    Roman text is split at vowel groups: paani -> [paa, ni]."""
    out = []
    for word in split_words(text):
        if is_latin(word):
            parts = re.findall(r"[^aeiouy]*[aeiouy]+(?:[^aeiouy]+$)?", word.lower()) or [word]
            out.extend(parts)
            continue
        cur, prev_off, start = "", None, len(out)
        for ch in word:
            sc, off = _script_of(ch)
            joins = off is not None and (off in MATRAS or off in (VIRAMA, NUKTA, 0x01, 0x02, 0x03, 0x57, 0x70, 0x71)
                                         or ord(ch) in CHILLU)
            if cur and not joins and prev_off != VIRAMA:
                out.append(cur)
                cur = ""
            cur += ch
            prev_off = off
        if cur:
            if prev_off == VIRAMA and len(out) > start:  # final dead consonant joins previous: தண்ணீர்
                out[-1] += cur
            else:
                out.append(cur)
    return out
