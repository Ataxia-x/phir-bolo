"""
Gemini client: turns raw measurements into human insight.

Two jobs:
  1. listen()  - Gemini hears the actual audio of one attempt (it accepts WAV
                 input) plus our measurements, and acts as a "second listener":
                 what did it hear, how intelligible was it, what pattern?
                 A recogniser alone "cleans up" unclear speech; a second,
                 independent opinion makes the judgement fairer.
  2. report()  - weekly summary, diagnosis-style observations (NOT a
                 diagnosis), therapy plan and progress, from the stored data.

Docs: https://ai.google.dev/api/generate-content
"""
import base64
import json
import re

import httpx

from .. import config

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
FALLBACK_MODELS = ["gemini-3-flash-preview", "gemini-flash-latest", "gemini-2.5-flash", "gemini-flash-lite-latest"]

SAFETY_NOTE = ("You support a speech therapist; you do not diagnose. Use cautious wording such as "
               "'pattern consistent with' and recommend the therapist confirms.")


class GeminiError(Exception):
    pass


async def _generate(parts: list, temperature: float = 0.3) -> dict:
    key = config.get("GEMINI_API_KEY")
    if not key:
        raise GeminiError("key not set")
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"}}
    # Try the chosen model first, then newer/stable fallbacks: Google retires models for new keys
    # (404) and busy models return 503, so one bad model should not break the app.
    models = [config.get("GEMINI_MODEL")] + [m for m in FALLBACK_MODELS if m != config.get("GEMINI_MODEL")]
    r, errors = None, []
    async with httpx.AsyncClient(timeout=90) as client:
        for model in models:
            r = await client.post(URL.format(model=model), json=body, headers={"x-goog-api-key": key})
            if r.status_code == 200:
                break
            errors.append(f"{model}: {r.status_code}")
            if r.status_code not in (404, 429, 500, 503):
                break  # bad key or bad request: other models will fail the same way
    if r is None or r.status_code != 200:
        raise GeminiError(f"Gemini failed ({', '.join(errors)}): {r.text[:200] if r is not None else ''}")
    try:
        # skip "thought" parts that newer thinking models can return
        text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"] if not p.get("thought"))
    except (KeyError, IndexError) as e:
        raise GeminiError(f"Unexpected Gemini response: {e}")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip()).strip()
    return json.loads(text)


async def listen(wav: bytes, target: str, language: str, analysis: dict, units: list[str] | None = None,
                 exercise: str = "repeat") -> dict:
    prompt = f"""You are an expert speech-language pathologist listening to ONE practice attempt by a
stroke survivor (possible aphasia and/or dysarthria). Language: {language}.
Exercise: {exercise}. The patient was asked to say: "{target}".
Written syllables of the target, in order: {json.dumps(units or [], ensure_ascii=False)}
The speech recogniser heard: "{analysis.get('heard', '')}".
Our automatic measurements (JSON): {json.dumps(_slim(analysis), ensure_ascii=False)}

Listen to the audio carefully. Judge the SOUND, not just the words. {SAFETY_NOTE}
Return ONLY JSON with these keys:
{{
 "heard_as": "what you hear, written in the language's own script, exactly as pronounced (keep errors)",
 "said_target": true/false (was the intended word recognisable to a family listener?),
 "intelligibility": 0-100,
 "articulation": "one short sentence in {language} on consonant/vowel precision",
 "voice_quality": "one short sentence in {language} (breathy, hoarse, strained, soft, monotone, normal...)",
 "fluency": "one short sentence in {language} (hesitations, pauses, groping, repetition)",
 "syllables": [{{"unit": "each written syllable above, in order", "status": "ok|changed|missing", "heard": "what you heard for it"}}],
 "likely_pattern": "one of: none, dysarthria-like, apraxia-like, aphasia word-finding, phonemic paraphasia, unclear",
 "caregiver_tip": "one practical tip for the family, max 20 words, in {language}",
 "encouragement": "a warm 3-6 word praise for the patient in {language}"
}}"""
    parts = [{"text": prompt}, {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(wav).decode()}}]
    out = await _generate(parts, temperature=0.2)
    out["source"] = "gemini"
    return out


async def report(payload: dict, language: str) -> dict:
    prompt = f"""You are a senior speech-language pathologist writing a weekly home-practice report for
a stroke survivor's family and their speech therapist. Patient language: {language}.
Data from the app (JSON; scores 0-100, rates in syllables/second, times in seconds).
It includes mood check-ins, tiredness during sessions, and extra exercises
(loud = held 'aaa' in seconds, ddk = pa-ta-ka beats per second, sing = pitch range, count = numbers right),
and weekly_checks = no-hint naming of all words (treated + untreated, a generalisation probe),
and needs_therapist_review = tries the app could NOT judge by itself (its listeners disagreed or there was too
little sound); mention how many there are and ask the therapist to listen to them, without guessing a verdict:
{json.dumps(payload, ensure_ascii=False)[:60000]}

Write a kind, honest, specific report based ONLY on this data. Never say the patient is "wrong".
{SAFETY_NOTE}
Return ONLY JSON with keys:
{{
 "headline": "one warm sentence in {language}",
 "summary_patient_language": "3-4 simple sentences for the family in {language}",
 "summary_therapist": "4-6 sentences in English for the therapist with numbers and trends",
 "observations": [{{"area": "articulation|word-finding|fluency|voice|breath-support|consistency|mood-and-tiredness", "finding": "English, specific, cite numbers", "severity": "mild|moderate|marked"}}],
 "possible_profile": "English: which clinical picture the error pattern is consistent with (e.g. dysarthria-like, apraxia-like, anomic aphasia-like) and why - phrased as a hypothesis for the therapist to confirm",
 "words_improving": ["..."],
 "words_hard": ["..."],
 "plan": [{{"goal": "in {language}", "exercise": "in {language}: what to practise and how (cueing, pacing, loudness...)", "words": ["targets in {language} script"], "frequency": "e.g. 10 min daily"}}],
 "mood_and_energy": "in {language}: what mood check-ins and tiredness signals suggest, and the best session length/time of day",
 "next_week_focus_words": ["up to 6 words from the list"],
 "caregiver_tips": ["3 short tips in {language}"],
 "questions_for_therapist": ["2-3 questions in {language} the family could ask the therapist"],
 "encouragement": "one line for the patient in {language}"
}}"""
    out = await _generate([{"text": prompt}], temperature=0.4)
    out["source"] = "gemini"
    return out


def _slim(a: dict) -> dict:
    keep = ("phoneme_accuracy", "word_accuracy", "error_type", "patterns", "first_sound_ok", "fillers",
            "stutter_events", "acoustic", "scores")
    out = {k: a[k] for k in keep if k in a}
    if "acoustic" in out:
        out["acoustic"] = {k: v for k, v in out["acoustic"].items() if k != "envelope"}
    return out


async def semantic_cue(word: str, language: str) -> str:
    prompt = f"""You help a speech therapist doing Semantic Feature Analysis with a stroke survivor.
Write ONE very short, simple hint in {language} (max 10 words) describing the word "{word}" by its
use, place or category, WITHOUT saying the word itself or its first sound. Example for "water" in
English: "You drink it when you are thirsty." Return JSON: {{"hint": "..."}}"""
    out = await _generate([{"text": prompt}], temperature=0.3)
    return str(out.get("hint", "")).strip()
