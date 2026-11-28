"""Run with:  cd backend && python -m pytest -q   (or: python tests/test_phonetics.py)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.analysis.phonetics import compare, word_to_phonemes, first_sound_cue
from app.content import WORDS, STOP_WORDS

V = WORDS["hi"]


def test_scripts():
    assert word_to_phonemes("पानी", "hi") == ["p", "aa", "n", "ii"]
    assert word_to_phonemes("ಮನೆ", "kn") == ["m", "a", "n", "e"]
    assert first_sound_cue("पानी", "hi") == "पा"


def test_error_types():
    assert compare("पानी", "पानी", "hi", V)["error_type"] == "correct"
    assert "vowel_length" in compare("पानी", "पनी", "hi", V)["patterns"]
    assert "aspiration" in compare("खाना", "काना", "hi", V)["patterns"]
    assert compare("पानी", "चाय", "hi", V)["error_type"] == "semantic"
    assert compare("पानी", "खाना", "hi", V, previous_target="खाना")["error_type"] == "perseveration"
    assert compare("पानी", "पा पा पानी", "hi", V)["error_type"] == "stutter"
    assert compare("पानी", "", "hi", V)["error_type"] == "no_response"
    assert compare("पानी", "paani", "hi", V)["phoneme_accuracy"] == 1.0  # Roman vs native
    assert compare("पानी", "बस", "hi", V, stop_words=STOP_WORDS)["stop_detected"]


if __name__ == "__main__":
    test_scripts(); test_error_types(); print("all tests passed")


def test_new_features():
    from app.analysis.exercises import normalise_digits
    from app.analysis.fatigue import tiredness, mood_from_text
    nums = "एक दो तीन चार पाँच".split()
    assert normalise_digits("1 2 ३ 4 5", nums) == "एक दो तीन चार पाँच"
    assert mood_from_text("आज थोड़ा थक गया हूँ") == "tired"
    assert mood_from_text("बढ़िया") == "good"
    a = lambda l, r, t, s: {"acoustic": {"speech_detected": True, "loudness_dbfs": l, "speech_rate_sps": r,
                                         "response_latency_s": t}, "scores": {"overall": s}, "outcome": "close"}
    res = tiredness([a(-20, 3, 1, 90), a(-20, 3, 1, 88), a(-28, 2, 3.5, 60), a(-29, 1.9, 4, 55)], "tired")
    assert res["suggest_stop"]


if __name__ == "__main__":
    test_new_features(); print("new feature tests passed")
