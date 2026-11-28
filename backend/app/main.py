"""
Phir Bolo API server (FastAPI). Also serves the web app from ../frontend.

Run locally:  uvicorn app.main:app --reload   (from the backend/ folder)
"""
import os
import re
import asyncio
import json
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel

from . import config, db
from .analysis import acoustic, exercises, fatigue, phonetics, soundscore
from .content import LANGUAGES, STOP_WORDS, YES_WORDS
from .services import gemini, mock, sarvam, whatsapp

app = FastAPI(title="Phir Bolo")
app.add_middleware(GZipMiddleware, minimum_size=1000)
FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
db.init()


# ---------------------------------------------------------------- basics
@app.get("/api/status")
def status():
    return {"keys": config.status(), "languages": LANGUAGES, "profile": db.profile()}


class ProfileIn(BaseModel):
    name: str | None = None
    language: str | None = None
    exercise_mode: str | None = None
    words_per_session: int | None = None
    reminder_time: str | None = None
    patience_s: int | None = None
    consent: int | None = None
    therapist_note: str | None = None
    caregiver_phone: str | None = None
    therapist_phone: str | None = None
    wa_reminders: int | None = None
    wa_weekly: int | None = None
    wa_report_day: int | None = None
    loud_target_s: int | None = None
    cue_order: str | None = None


@app.put("/api/profile")
def put_profile(p: ProfileIn):
    data = {k: v for k, v in p.model_dump().items() if v is not None}
    if "language" in data and data["language"] not in LANGUAGES:
        raise HTTPException(400, "unknown language")
    db.update_profile(data)
    return db.profile()


class SettingsIn(BaseModel):
    SARVAM_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str | None = None
    SARVAM_STT_MODEL: str | None = None
    GEMINI_LISTEN: str | None = None
    WHATSAPP_TOKEN: str | None = None
    WHATSAPP_PHONE_NUMBER_ID: str | None = None
    WHATSAPP_REMINDER_TEMPLATE: str | None = None


@app.put("/api/settings")
def put_settings(s: SettingsIn):
    # On a public deployment (LOCK_SETTINGS=true) visitors cannot replace or clear the keys.
    if os.environ.get("LOCK_SETTINGS", "").lower() == "true":
        raise HTTPException(403, "Keys are locked on this hosted demo. Change them in the host's environment settings.")
    config.save({k: v for k, v in s.model_dump().items() if v is not None})
    return config.status()


@app.post("/api/sample/clear")
def clear_sample():
    db.clear_sample()
    return {"ok": True}


# ---------------------------------------------------------------- words
@app.get("/api/words")
def get_words(lang: str):
    return db.words(lang)


@app.post("/api/words")
async def add_word(lang: str = Form(...), text: str = Form(...), emoji: str = Form("⭐"),
                   kind: str = Form("word"), photo: str = Form(""), concept: str = Form("custom"),
                   audio: UploadFile | None = File(None)):
    # concept = the picture chosen in the app (an illustration key such as "tea"), or "custom"
    concept = concept if re.fullmatch(r"[a-z_]{1,20}", concept or "") else "custom"
    audio_file = await _save_audio(audio) if audio else None
    with db.conn() as c:
        cur = c.execute("INSERT INTO words (lang, text, emoji, concept, kind, photo, audio_file) VALUES (?,?,?,?,?,?,?)",
                        (lang, text.strip(), emoji, concept, kind, photo or None, audio_file))
    return {"id": cur.lastrowid}


class WordPatch(BaseModel):
    text: str | None = None
    emoji: str | None = None
    active: int | None = None
    focus: int | None = None
    aliases: list[str] | None = None
    semantic_cue: str | None = None


@app.put("/api/words/{word_id}")
def patch_word(word_id: int, p: WordPatch):
    data = {k: v for k, v in p.model_dump().items() if v is not None}
    if "aliases" in data:
        data["aliases"] = json.dumps(data["aliases"], ensure_ascii=False)
    if data:
        with db.conn() as c:
            c.execute(f"UPDATE words SET {', '.join(f'{k}=?' for k in data)} WHERE id=?", [*data.values(), word_id])
    return {"ok": True}


@app.post("/api/words/{word_id}/semantic")
async def semantic_cue(word_id: int):
    """Semantic Feature Analysis-style hint ("you drink it when thirsty"), written by Gemini
    in the patient's language. The therapist can edit it. Without a key: 'key not set'."""
    w = db.word(word_id)
    if not w:
        raise HTTPException(404)
    if not config.get("GEMINI_API_KEY"):
        return {"semantic_cue": "", "note": "Gemini key not set - type or dictate a hint instead"}
    try:
        cue = await gemini.semantic_cue(w["text"], LANGUAGES[w["lang"]]["name"])
    except Exception as e:
        return {"semantic_cue": "", "note": str(e)[:150]}
    with db.conn() as c:
        c.execute("UPDATE words SET semantic_cue=? WHERE id=?", (cue, word_id))
    return {"semantic_cue": cue}


@app.post("/api/words/{word_id}/audio")
async def word_audio_upload(word_id: int, audio: UploadFile = File(...)):
    name = await _save_audio(audio)
    with db.conn() as c:
        c.execute("UPDATE words SET audio_file=? WHERE id=?", (name, word_id))
    return {"ok": True}


@app.get("/api/words/{word_id}/audio")
def word_audio(word_id: int):
    w = db.word(word_id)
    if not w or not w.get("audio_file"):
        raise HTTPException(404)
    return FileResponse(config.AUDIO_DIR / w["audio_file"], media_type="audio/wav")


# ---------------------------------------------------------------- voice services
class TTSIn(BaseModel):
    text: str
    lang: str
    pace: float = 0.8


@app.post("/api/tts")
async def tts(t: TTSIn):
    """Sarvam voice if a key is set; otherwise 204 and the browser speaks instead."""
    if not config.get("SARVAM_API_KEY"):
        return Response(status_code=204)
    try:
        wav = await sarvam.speak(t.text, LANGUAGES[t.lang]["code"], t.pace)
        return Response(wav, media_type="audio/wav")
    except Exception as e:
        return Response(status_code=204, headers={"X-TTS-Error": str(e)[:150]})


@app.post("/api/transcribe")
async def transcribe(audio: UploadFile = File(...), lang: str = Form(...), browser_transcript: str = Form("")):
    """Generic speech-to-text: used to add words and notes by voice, and for 'haan'/'bas'."""
    wav = await audio.read()
    stt = await _stt(wav, lang, browser_transcript, target=None)
    words = {w.lower() for w in phonetics.split_words(stt["transcript"])}
    stt["is_yes"] = bool(words & YES_WORDS)
    stt["is_stop"] = bool(words & STOP_WORDS)
    return stt


async def _stt(wav: bytes, lang: str, browser_transcript: str, target: str | None, vocab=None, attempt_no=1):
    if config.get("SARVAM_API_KEY"):
        try:
            return await sarvam.transcribe(wav, LANGUAGES[lang]["code"])
        except Exception as e:
            err = str(e)
    else:
        err = "Sarvam key not set"
    if browser_transcript.strip():
        return {"transcript": browser_transcript.strip(), "source": "browser", "note": err}
    if target is None:
        return {"transcript": "", "source": "none", "note": err + " - type the text instead"}
    sim = mock.simulate_transcript(target, lang, vocab or [], attempt_no)
    sim["note"] = err or sim["note"]
    return sim


# ---------------------------------------------------------------- sessions
EXERCISE_MODES = ("plan", "repeat", "naming", "phrase", "sing", "loud", "ddk", "count", "probe")
TRIALS = {"loud": 3, "ddk": 3, "count": 2}  # same item, a few trials


class StartIn(BaseModel):
    mode: str = "plan"   # "plan" = the therapist's plan; or a mode the patient picked
    mood: str | None = None


@app.post("/api/session/start")
def start_session(body: StartIn | None = None):
    body = body or StartIn()
    p = db.profile()
    lang = p["language"]
    mode = body.mode if body.mode in EXERCISE_MODES else "plan"
    ws = db.words(lang, active_only=True)
    payload = db.report_payload(lang, days=30)
    score = {w["word_id"]: (w["latest_score"] or 50) for w in payload["words"]}
    n = max(1, int(p["words_per_session"]))
    if body.mood == "tired":
        n = min(n, 3)  # shorter, gentler session on a tired day
    if mode in TRIALS:
        item = next((w for w in ws if w["kind"] == mode), None) or next(
            (w for w in db.words(lang) if w["kind"] == mode), None)
        chosen = [dict(item) for _ in range(TRIALS[mode])] if item else []
    elif mode == "probe":
        # weekly check: every word once, no hints, no right/wrong feedback (treated + untreated words)
        chosen = [w for w in ws if w["kind"] == "word"]
        for w in chosen:
            w["exercise"] = "naming"
    else:
        plan_mode = p["exercise_mode"] if mode == "plan" else mode
        kinds = {"phrase": ("phrase",), "sing": ("phrase",)}.get(plan_mode, ("word", "phrase") if plan_mode == "both" else ("word",))
        pool = [w for w in ws if w["kind"] in kinds] or [w for w in ws if w["kind"] == "word"]
        # therapist focus words first, then lowest recent scores; phrases after words
        pool.sort(key=lambda w: (-w["focus"], w["kind"] == "phrase", score.get(w["id"], 40)))
        chosen = pool[:n]
        for w in chosen:
            if plan_mode in ("repeat", "naming", "sing"):
                w["exercise"] = plan_mode
            elif w["kind"] == "phrase" or plan_mode == "phrase":
                w["exercise"] = "phrase"
            else:  # "both": alternate repeat-after-me and picture naming
                w["exercise"] = "naming" if w["id"] % 2 else "repeat"
    for w in chosen:
        w.setdefault("exercise", w["kind"])
        w["cue"] = phonetics.first_sound_cue(w["text"], lang)
        w["units"] = phonetics.aksharas(w["text"])
    with db.conn() as c:
        last = c.execute("SELECT MAX(started_at) FROM sessions WHERE words_done>0").fetchone()[0]
        sid = c.execute("INSERT INTO sessions (started_at, lang, mood, exercise) VALUES (?,?,?,?)",
                        (db.now(), lang, body.mood, mode)).lastrowid
    from datetime import datetime, timedelta
    welcome_back = bool(last) and datetime.fromisoformat(last) < datetime.now() - timedelta(days=2)
    return {"session_id": sid, "words": chosen, "streak": db.streak(lang), "welcome_back": welcome_back,
            "patience_s": p["patience_s"], "mode": mode, "loud_target_s": p.get("loud_target_s") or 6,
            "cue_order": p.get("cue_order") or "increasing"}


@app.post("/api/mood")
async def mood_check(lang: str = Form(...), mood: str = Form(""), audio: UploadFile | None = File(None),
                     browser_transcript: str = Form("")):
    """'How are you feeling?' - answered by tapping a face or by speaking."""
    text = ""
    if not mood and audio:
        stt = await _stt(await audio.read(), lang, browser_transcript, target=None)
        text = stt.get("transcript", "")
        mood = fatigue.mood_from_text(text) or ""
        if not text:
            return {"mood": None, "heard": "", "note": stt.get("note")}
    return {"mood": mood or "ok", "heard": text}


class EndIn(BaseModel):
    words_done: int
    stopped_early: bool = False
    stop_reason: str | None = None


@app.post("/api/session/{sid}/end")
def end_session(sid: int, e: EndIn):
    with db.conn() as c:
        c.execute("UPDATE sessions SET ended_at=?, words_done=?, stopped_early=? WHERE id=?",
                  (db.now(), e.words_done, int(e.stopped_early), sid))
    p = db.profile()
    return {"streak": db.streak(p["language"])}


# ---------------------------------------------------------------- the core: one attempt
@app.post("/api/attempt")
async def attempt(audio: UploadFile = File(...), word_id: int = Form(...), session_id: int = Form(0),
                  attempt_no: int = Form(1), mode: str = Form("repeat"), cue_level: int = Form(0),
                  browser_transcript: str = Form(""), previous_word_id: int = Form(0)):
    w = db.word(word_id)
    if not w:
        raise HTTPException(404, "word not found")
    lang, kind = w["lang"], w["kind"]
    exercise_kind = kind if kind in ("loud", "ddk", "count") else ("sing" if mode == "sing" else None)
    wav = await audio.read()
    try:
        x, sr = acoustic.read_wav(wav)
    except Exception:
        raise HTTPException(400, "Please send 16-bit WAV audio")
    x16 = soundscore.resample(x, sr)

    vocab = [v["text"] for v in db.words(lang, active_only=True) if v["kind"] in ("word", "phrase")]
    target_ph = sum(phonetics.to_phonemes(w["text"], lang), [])
    units = phonetics.aksharas(w["text"])
    ac = acoustic.analyze(x, sr, syllables=phonetics.syllable_count(target_ph))

    # Speech-to-text, the Gemini "second listener" and the model voice run at the same time.
    listen_on = bool(config.get("GEMINI_API_KEY")) and config.get("GEMINI_LISTEN").lower() == "true" \
        and ac.get("speech_detected") and kind != "loud"
    tasks = [_stt(wav, lang, browser_transcript, w["text"], vocab, attempt_no)]
    if listen_on:
        tasks.append(_safe(gemini.listen(wav, w["text"], LANGUAGES[lang]["name"], {"heard": "", "acoustic": ac},
                                         units, exercise=mode)))
    needs_ref = kind in ("word", "phrase", "count") and ac.get("speech_detected")
    tasks.append(_reference_audio(w) if needs_ref else _none())
    results = await asyncio.gather(*tasks)
    stt, ref = results[0], results[-1]
    ai = results[1] if listen_on else None
    transcript = stt.get("transcript", "") if ac.get("speech_detected") or stt.get("source") == "sarvam" else ""
    if kind == "count":
        transcript = exercises.normalise_digits(transcript, w["text"].split())

    prev = db.word(previous_word_id) if previous_word_id else None
    aliases = json.loads(w.get("aliases") or "[]")
    best = None
    for tgt in [w["text"], *aliases]:  # therapist-approved alternative pronunciations
        r = phonetics.compare(tgt, transcript, lang, vocab, prev["text"] if prev else None, STOP_WORDS)
        if best is None or r.get("phoneme_accuracy", 0) > best.get("phoneme_accuracy", 0):
            best = r
    analysis = best
    analysis["target"] = w["text"]
    analysis["acoustic"] = ac
    analysis["stt"] = {k: v for k, v in stt.items() if k != "timestamps"}
    if not ai or ai.get("source") != "gemini":
        err = (ai or {}).get("error")
        ai = mock.listen(analysis, LANGUAGES[lang]["name"])
        if err:
            ai["note"] = "Gemini failed, rule-based listener used: " + err
    analysis["ai_listener"] = ai

    # ---- sound-level scoring straight from the audio (no transcript needed)
    nuclei = soundscore.syllable_nuclei(x16) if ac.get("speech_detected") else []
    beats = soundscore.beats_score(nuclei, phonetics.syllable_count(target_ph)) if kind in ("word", "phrase", "count") else None
    match = None
    if ref is not None:
        try:
            match = soundscore.model_match(x16, ref["audio"], units)
            if match:
                match["reference"] = ref["source"]
        except Exception as e:  # never let an experimental score break a session
            match = None
            analysis["sound_note"] = str(e)[:120]
    ai_syll = ai.get("syllables") if ai.get("source") == "gemini" and isinstance(ai.get("syllables"), list) else None
    analysis["sound"] = soundscore.combine(beats, match, ai_syll, units) if kind in ("word", "phrase", "count") else None
    if analysis["sound"]:
        analysis["sound"]["beats"], analysis["sound"]["model_match"] = beats, match

    sc = acoustic.scores(analysis, ac, "phrase" if kind in ("phrase", "count") else "word",
                         ai if ai.get("source") == "gemini" else None, (analysis.get("sound") or {}).get("score"))
    outcome, hint = _outcome(analysis, ac, stt, ai, kind)

    # ---- extra exercises have their own measures and outcome
    if exercise_kind:
        p = db.profile()
        ex = exercises.score(exercise_kind, ac, analysis, soundscore.rhythm(nuclei), float(p.get("loud_target_s") or 6))
        analysis["exercise"] = ex
        if outcome not in ("stop", "none") and ex.get("outcome"):
            outcome = ex["outcome"]
        sc["overall"] = ex.get("score", sc["overall"])
    analysis["scores"] = sc
    analysis["outcome"] = outcome

    audio_name = await _save_bytes(wav)
    with db.conn() as c:
        aid = c.execute("""INSERT INTO attempts (session_id, word_id, attempt_no, created_at, mode, cue_level, transcript,
                           stt_source, analysis, scores, outcome, audio_file) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (session_id, word_id, attempt_no, db.now(), mode, cue_level, transcript, stt.get("source"),
                         json.dumps(analysis, ensure_ascii=False), json.dumps(sc), outcome, audio_name)).lastrowid
    tired = _session_tiredness(session_id)
    analysis["error_label"] = phonetics.ERROR_TYPES.get(analysis.get("error_type"), "")
    return {"attempt_id": aid, "outcome": outcome, "hint": hint, "scores": sc, "analysis": analysis, "tiredness": tired}


def _session_tiredness(session_id: int) -> dict:
    if not session_id:
        return {"score": 0, "signals": [], "suggest_stop": False}
    with db.conn() as c:
        s = c.execute("SELECT started_at, mood FROM sessions WHERE id=?", (session_id,)).fetchone()
        rows = c.execute("SELECT analysis, scores, outcome FROM attempts WHERE session_id=? ORDER BY id", (session_id,)).fetchall()
    from datetime import datetime
    att = []
    for r in rows:
        a = json.loads(r["analysis"] or "{}")
        att.append({"acoustic": a.get("acoustic"), "scores": json.loads(r["scores"] or "{}"), "outcome": r["outcome"]})
    minutes = (datetime.now() - datetime.fromisoformat(s["started_at"])).seconds / 60 if s else 0
    res = fatigue.tiredness(att, s["mood"] if s else None, minutes)
    with db.conn() as c:
        c.execute("UPDATE sessions SET fatigue_max=MAX(COALESCE(fatigue_max,0), ?) WHERE id=?", (res["score"], session_id))
    return res


async def _none():
    return None


async def _reference_audio(w: dict):
    """Model voice for this word: the family's own recording, else Sarvam's voice (cached)."""
    try:
        if w.get("audio_file") and (config.AUDIO_DIR / w["audio_file"]).exists():
            x, sr = acoustic.read_wav((config.AUDIO_DIR / w["audio_file"]).read_bytes())
            return {"audio": soundscore.resample(x, sr), "source": "family voice"}
        if config.get("SARVAM_API_KEY"):
            import hashlib
            f = config.AUDIO_DIR / f"tts_{hashlib.md5((w['lang'] + w['text']).encode()).hexdigest()}.wav"
            if not f.exists():
                f.write_bytes(await sarvam.speak(w["text"], LANGUAGES[w["lang"]]["code"], 0.85))
            x, sr = acoustic.read_wav(f.read_bytes())
            return {"audio": soundscore.resample(x, sr), "source": "Sarvam voice"}
    except Exception:
        return None
    return None


def _outcome(a, ac, stt, ai, kind):
    """clear / close / none / stop. Never 'wrong', and never asks the patient to judge.

    The app decides by itself from up to four independent checks:
      text  - the recogniser's words compared sound-by-sound with the target
      ai    - Gemini listening to the same audio ("did they say the target?")
      sound - transcript-free sound score (syllable beats + per-syllable model match)
      voice - MFCC/DTW match against the family's or Sarvam's model voice
    Each check votes; a try is "clear" when the evidence for it outweighs the evidence against.
    Family members can still correct a decision afterwards in Family view (recorded for the therapist).
    """
    if a.get("stop_detected"):
        return "stop", None
    if not ac.get("speech_detected"):
        q = ac.get("quality")
        return "none", ("noisy" if q == "noise_only" else "louder" if q == "silent" and ac.get("peak_db", -99) > -60 else None)
    hint = {"too_soft": "louder", "noisy": "noisy", "too_loud": "softer"}.get(ac.get("quality"))
    if kind in ("loud", "ddk"):
        return "close", hint  # decided by the exercise scorer
    acc = a.get("phoneme_accuracy", 0)
    if kind in ("phrase", "count"):
        acc = 0.5 * acc + 0.5 * a.get("word_accuracy", 0)
    ai_yes = ai.get("said_target") if ai and ai.get("source") == "gemini" else None
    sound = (a.get("sound") or {}).get("score")
    voice_match = ((a.get("sound") or {}).get("parts") or {}).get("model_voice_match")
    low_conf = (stt.get("language_probability") or 1) < 0.4
    heard = bool(a.get("heard"))

    pro = con = 0.0
    if heard:  # the transcript is the strongest single signal
        if acc >= 0.8:
            pro += 2 if not low_conf else 1
        elif acc < 0.5:
            con += 2
        else:
            con += 1
    if ai_yes is True:
        pro += 1.5
    elif ai_yes is False:
        con += 1.5
    if sound is not None:
        pro += 1 if sound >= 60 else 0
        con += 1 if sound < 35 else 0
    if voice_match is not None:
        pro += 1 if voice_match >= 45 else 0
        con += 1 if voice_match < 30 else 0
    a["decision"] = {"for": pro, "against": con}
    # Genuinely unsure: the checks strongly disagree, or there is almost nothing to judge from.
    # The patient just hears "good try"; the try is flagged for the therapist to listen to and decide.
    if (pro >= 1.5 and con >= 1.5) or (pro + con < 1):
        a["needs_review"] = "conflict" if pro + con >= 1 else "unclear"
    # clear needs real support: at least 2 points and more for than against
    if pro >= 2 and pro > con:
        return "clear", hint
    return "close", hint  # encourage, then the next hint on the ladder


class VerdictIn(BaseModel):
    verdict: str  # good | retry


@app.get("/api/review")
def review_list(lang: str):
    """Tries the app could not judge by itself, waiting for the therapist's verdict."""
    return db.needs_review(lang)


@app.post("/api/attempt/{aid}/verdict")
def verdict(aid: int, v: VerdictIn):
    with db.conn() as c:
        c.execute("UPDATE attempts SET caregiver_verdict=? WHERE id=?", (v.verdict, aid))
    return {"ok": True}


@app.get("/api/attempt/{aid}/audio")
def attempt_audio(aid: int):
    with db.conn() as c:
        r = c.execute("SELECT audio_file FROM attempts WHERE id=?", (aid,)).fetchone()
    if not r or not r[0]:
        raise HTTPException(404)
    return FileResponse(config.AUDIO_DIR / r[0], media_type="audio/wav")


@app.get("/api/attempts")
def recent_attempts(lang: str, limit: int = 30):
    with db.conn() as c:
        rows = c.execute("""SELECT a.id, a.created_at, a.transcript, a.outcome, a.caregiver_verdict, a.scores, a.analysis,
                            a.audio_file IS NOT NULL AS has_audio, a.sample, w.text, w.emoji, w.concept, w.kind, w.photo FROM attempts a
                            JOIN words w ON w.id=a.word_id WHERE w.lang=? ORDER BY a.created_at DESC LIMIT ?""",
                         (lang, limit)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["scores"] = json.loads(d["scores"] or "{}")
        an = json.loads(d.pop("analysis") or "{}")
        d["error_type"] = an.get("error_type")
        d["error_label"] = phonetics.ERROR_TYPES.get(an.get("error_type"), "")
        d["patterns"] = list((an.get("patterns") or {}).keys())
        out.append(d)
    return out


# ---------------------------------------------------------------- progress & reports
@app.get("/api/progress")
def progress(lang: str, days: int = 21):
    return db.report_payload(lang, days)


class ReportIn(BaseModel):
    lang: str
    days: int = 7


@app.post("/api/report")
async def make_report(r: ReportIn):
    rep, payload = await _build_report(r.lang, r.days)
    with db.conn() as c:
        c.execute("INSERT INTO reports (created_at, lang, days, data) VALUES (?,?,?,?)",
                  (db.now(), r.lang, r.days, json.dumps(rep, ensure_ascii=False)))
    return {"report": rep, "stats": payload}


@app.post("/api/plan/apply")
def apply_plan(body: dict):
    """Mark the report's 'next week focus words' as focus words for sessions."""
    lang, focus = body.get("lang"), set(body.get("words") or [])
    with db.conn() as c:
        c.execute("UPDATE words SET focus=0 WHERE lang=?", (lang,))
        for t in focus:
            c.execute("UPDATE words SET focus=1 WHERE lang=? AND text=?", (lang, t))
    return {"ok": True, "count": len(focus)}


# ---------------------------------------------------------------- WhatsApp
REMINDER_TEXT = {  # same wording as the in-app reminder, in the patient's language
    "hi": "🔔 फिर बोलो: अभ्यास का समय हो गया। ऐप खोलकर 'हाँ' कहें।",
    "bn": "🔔 আবার বলো: অনুশীলনের সময় হয়েছে। অ্যাপ খুলে 'হ্যাঁ' বলুন।",
    "ta": "🔔 மீண்டும் பேசு: பயிற்சி நேரம். செயலியைத் திறந்து 'ஆமாம்' சொல்லுங்கள்.",
    "te": "🔔 మళ్ళీ మాట్లాడు: సాధన సమయం. యాప్ తెరిచి 'అవును' చెప్పండి.",
    "kn": "🔔 ಮತ್ತೆ ಮಾತಾಡು: ಅಭ್ಯಾಸದ ಸಮಯ. ಆ್ಯಪ್ ತೆರೆದು 'ಹೌದು' ಹೇಳಿ.",
    "ml": "🔔 വീണ്ടും പറയൂ: പരിശീലന സമയം. ആപ്പ് തുറന്ന് 'അതെ' പറയൂ.",
    "mr": "🔔 पुन्हा बोला: सरावाची वेळ झाली. ॲप उघडून 'हो' म्हणा.",
    "gu": "🔔 ફરી બોલો: અભ્યાસનો સમય થયો. એપ ખોલીને 'હા' કહો.",
    "pa": "🔔 ਫਿਰ ਬੋਲੋ: ਅਭਿਆਸ ਦਾ ਸਮਾਂ ਹੋ ਗਿਆ। ਐਪ ਖੋਲ੍ਹ ਕੇ 'ਹਾਂ' ਕਹੋ।",
    "or": "🔔 ପୁଣି କୁହ: ଅଭ୍ୟାସ ସମୟ ହେଲା। ଆପ୍ ଖୋଲି 'ହଁ' କୁହନ୍ତୁ।",
    "en": "🔔 Phir Bolo: time for your practice. Open the app and say 'yes'.",
}


async def _build_report(lang: str, days: int = 7):
    payload = db.report_payload(lang, days)
    slim = {**payload, "words": [{k: v for k, v in w.items() if k not in ("history", "recordings")} for w in payload["words"]]}
    note = None
    if config.get("GEMINI_API_KEY"):
        try:
            rep = await gemini.report(slim, LANGUAGES[lang]["name"])
        except Exception as e:
            rep, note = mock.report(payload, lang), f"Gemini failed, showing demo report: {str(e)[:120]}"
    else:
        rep, note = mock.report(payload, lang), "Gemini key not set - showing demo report"
    rep["note"] = note
    return rep, payload


@app.get("/api/whatsapp/status")
def wa_status():
    with db.conn() as c:
        log = [dict(r) for r in c.execute("SELECT * FROM wa_log ORDER BY id DESC LIMIT 10")]
    return {"configured": whatsapp.configured(), "template": config.get("WHATSAPP_REMINDER_TEMPLATE"), "log": log}


class WaSendIn(BaseModel):
    kind: str = "report"  # report | reminder | test
    to: str = "both"      # caregiver | therapist | both


@app.post("/api/whatsapp/send")
async def wa_send(b: WaSendIn):
    p = db.profile()
    if not whatsapp.configured():
        return {"status": "key not set", "detail": "Add WHATSAPP_TOKEN and WHATSAPP_PHONE_NUMBER_ID, or use the one-tap WhatsApp button."}
    targets = [n for k, n in (("caregiver", p.get("caregiver_phone")), ("therapist", p.get("therapist_phone")))
               if n and (b.to in (k, "both"))]
    if not targets:
        return {"status": "failed", "detail": "Add a caregiver or therapist WhatsApp number in Settings"}
    out = []
    for n in targets:
        if b.kind == "report":
            rep, stats = await _build_report(p["language"])
            out.append(await whatsapp.send(n, whatsapp.report_text(rep, stats, p["name"]), "report"))
        else:
            out.append(await whatsapp.send(n, REMINDER_TEXT[p["language"]], b.kind,
                                           config.get("WHATSAPP_REMINDER_TEMPLATE")))
    return {"status": "sent" if all(o["status"] == "sent" for o in out) else "failed", "results": out}


async def _scheduler():
    """Every minute: daily reminder at the set time, weekly report on the chosen day (2 hours later)."""
    from datetime import datetime
    sent = set()
    while True:
        try:
            p = db.profile()
            now = datetime.now()
            hhmm, today = now.strftime("%H:%M"), now.date().isoformat()
            if whatsapp.configured():
                if p.get("wa_reminders") and p.get("caregiver_phone") and hhmm == p["reminder_time"] and ("r", today) not in sent:
                    sent.add(("r", today))
                    with db.conn() as c:  # skip if they already practised today
                        done = c.execute("SELECT 1 FROM sessions WHERE words_done>0 AND started_at LIKE ?", (today + "%",)).fetchone()
                    if not done:
                        await whatsapp.send(p["caregiver_phone"], REMINDER_TEXT[p["language"]], "reminder",
                                            config.get("WHATSAPP_REMINDER_TEMPLATE"))
                h, m = map(int, p["reminder_time"].split(":"))
                report_time = f"{(h + 2) % 24:02d}:{m:02d}"
                if p.get("wa_weekly") and now.weekday() == int(p.get("wa_report_day") or 6) and hhmm == report_time \
                        and ("w", today) not in sent:
                    sent.add(("w", today))
                    rep, stats = await _build_report(p["language"])
                    text = whatsapp.report_text(rep, stats, p["name"])
                    for n in {p.get("caregiver_phone"), p.get("therapist_phone")} - {None, ""}:
                        await whatsapp.send(n, text, "weekly_report")
        except Exception as e:  # keep the loop alive
            print("scheduler:", e)
        await asyncio.sleep(60 - datetime.now().second)


@app.on_event("startup")
async def _start_scheduler():
    asyncio.create_task(_scheduler())


# ---------------------------------------------------------------- caregiver notes
@app.get("/api/notes")
def get_notes():
    with db.conn() as c:
        return [dict(r) for r in c.execute("SELECT id, created_at, text, sample FROM notes ORDER BY created_at DESC LIMIT 50")]


@app.post("/api/notes")
async def add_note(text: str = Form(""), audio: UploadFile | None = File(None)):
    name = await _save_audio(audio) if audio else None
    with db.conn() as c:
        c.execute("INSERT INTO notes (created_at, text, audio_file) VALUES (?,?,?)", (db.now(), text, name))
    return {"ok": True}


# ---------------------------------------------------------------- helpers
async def _safe(coro):
    try:
        return await coro
    except Exception as e:
        return {"source": "error", "error": str(e)[:200]}


async def _save_audio(f: UploadFile) -> str:
    return await _save_bytes(await f.read())


async def _save_bytes(b: bytes) -> str:
    name = f"{uuid.uuid4().hex}.wav"
    (config.AUDIO_DIR / name).write_bytes(b)
    return name


@app.exception_handler(500)
async def err(_, exc):
    return JSONResponse({"detail": str(exc)}, status_code=500)


class CachedStatic(StaticFiles):
    """Fonts are cached for a year; app files are revalidated (fast 304s) so updates show up at once."""
    async def get_response(self, path, scope):
        resp = await super().get_response(path, scope)
        resp.headers["Cache-Control"] = "public, max-age=31536000, immutable" if path.startswith("fonts/") else "no-cache"
        return resp


app.mount("/", CachedStatic(directory=FRONTEND, html=True), name="web")
