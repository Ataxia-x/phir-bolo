"""
SQLite storage (one file: data/phirbolo.db). Recordings are saved as WAV
files in data/audio/. Everything stays on the machine running the app.
"""
import json
import random
import sqlite3
from datetime import datetime, timedelta, date

from . import config
from .content import LANGUAGES, default_words, exercise_items, local_words

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  name TEXT, language TEXT, exercise_mode TEXT, words_per_session INTEGER,
  reminder_time TEXT, patience_s INTEGER, consent INTEGER DEFAULT 0, therapist_note TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS words (
  id INTEGER PRIMARY KEY AUTOINCREMENT, lang TEXT, text TEXT, emoji TEXT, concept TEXT, kind TEXT,
  photo TEXT, audio_file TEXT, aliases TEXT DEFAULT '[]', active INTEGER DEFAULT 1, focus INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT, ended_at TEXT, lang TEXT,
  words_done INTEGER DEFAULT 0, stopped_early INTEGER DEFAULT 0, sample INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id INTEGER, word_id INTEGER, attempt_no INTEGER,
  created_at TEXT, mode TEXT, cue_level INTEGER, transcript TEXT, stt_source TEXT,
  analysis TEXT, scores TEXT, outcome TEXT, caregiver_verdict TEXT, audio_file TEXT, sample INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS notes (
  id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, text TEXT, audio_file TEXT, sample INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS wa_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, to_number TEXT, kind TEXT, status TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, lang TEXT, days INTEGER, data TEXT
);
"""


def conn():
    c = sqlite3.connect(config.DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def init():
    with conn() as c:
        c.executescript(SCHEMA)
        if not c.execute("SELECT 1 FROM profile").fetchone():
            c.execute("INSERT INTO profile VALUES (1, ?, 'en', 'both', 5, '17:00', 6, 0, '')", ("Amma",))
            for lang in LANGUAGES:
                for w in default_words(lang):
                    c.execute("INSERT INTO words (lang, text, emoji, concept, kind) VALUES (?,?,?,?,?)",
                              (lang, w["text"], w["emoji"], w["concept"], w["kind"]))
            _seed_sample(c, "en")
            _seed_sample(c, "hi")
        _migrate(c)


# New columns added after the first version. ALTER TABLE fails harmlessly if a column exists.
MIGRATIONS = [
    "ALTER TABLE sessions ADD COLUMN mood TEXT",
    "ALTER TABLE sessions ADD COLUMN fatigue_max INTEGER DEFAULT 0",
    "ALTER TABLE sessions ADD COLUMN exercise TEXT DEFAULT 'plan'",
    "ALTER TABLE profile ADD COLUMN caregiver_phone TEXT DEFAULT ''",
    "ALTER TABLE profile ADD COLUMN therapist_phone TEXT DEFAULT ''",
    "ALTER TABLE profile ADD COLUMN wa_reminders INTEGER DEFAULT 0",
    "ALTER TABLE profile ADD COLUMN wa_weekly INTEGER DEFAULT 0",
    "ALTER TABLE profile ADD COLUMN wa_report_day INTEGER DEFAULT 6",
    "ALTER TABLE profile ADD COLUMN loud_target_s INTEGER DEFAULT 6",
    "ALTER TABLE profile ADD COLUMN cue_order TEXT DEFAULT 'increasing'",
    "ALTER TABLE words ADD COLUMN semantic_cue TEXT DEFAULT ''",
]


def _migrate(c):
    for sql in MIGRATIONS:
        try:
            c.execute(sql)
        except sqlite3.OperationalError:
            pass
    for lang in LANGUAGES:  # add the new exercise items to old databases
        for item in exercise_items(lang):
            if not c.execute("SELECT 1 FROM words WHERE lang=? AND kind=?", (lang, item["kind"])).fetchone():
                c.execute("INSERT INTO words (lang, text, emoji, concept, kind) VALUES (?,?,?,?,?)",
                          (lang, item["text"], item["emoji"], item["concept"], item["kind"]))
    for lang in LANGUAGES:  # add the language-specific native words to old databases
        for item in local_words(lang):
            if not c.execute("SELECT 1 FROM words WHERE lang=? AND concept=?", (lang, item["concept"])).fetchone():
                c.execute("INSERT INTO words (lang, text, emoji, concept, kind) VALUES (?,?,?,?,?)",
                          (lang, item["text"], item["emoji"], item["concept"], item["kind"]))
    if not c.execute("SELECT 1 FROM sessions WHERE sample=1 AND mood IS NOT NULL").fetchone():
        rnd = random.Random(3)
        for (sid,) in c.execute("SELECT id FROM sessions WHERE sample=1").fetchall():
            c.execute("UPDATE sessions SET mood=?, fatigue_max=? WHERE id=?",
                      (rnd.choice(["good", "good", "ok", "tired"]), rnd.choice([10, 20, 30, 45, 70]), sid))


def _seed_sample(c, lang="en"):
    """3 weeks of SAMPLE practice, showing improvement on 6 words (per the brief)."""
    rnd = random.Random(7 if lang == "hi" else 11)
    words = c.execute("SELECT id, text FROM words WHERE lang=? AND kind='word'", (lang,)).fetchall()
    improving = {w["id"] for w in words[:6]}
    start = date.today() - timedelta(days=21)
    patterns_pool = [["aspiration"], ["vowel_length"], ["final_deleted"], ["voicing"], ["cluster_reduced"], []]
    for d in range(21):
        if rnd.random() < 0.25:  # some missed days (never mentioned to the patient)
            continue
        day = start + timedelta(days=d)
        t0 = datetime.combine(day, datetime.min.time()) + timedelta(hours=17, minutes=rnd.randint(0, 40))
        cur = c.execute("INSERT INTO sessions (started_at, ended_at, lang, words_done, sample) VALUES (?,?,?,?,1)",
                        (t0.isoformat(), (t0 + timedelta(minutes=9)).isoformat(), lang, 5))
        sid = cur.lastrowid
        for k, w in enumerate(rnd.sample(list(words), 5)):
            progress = d / 20
            base = 45 + (40 * progress if w["id"] in improving else 8 * progress)
            acc = max(10, min(100, base + rnd.gauss(0, 9)))
            lat = max(0.4, 4.5 - 3.0 * progress * (w["id"] in improving) + rnd.gauss(0, 0.6))
            rate = max(0.6, 1.2 + 1.3 * progress * (w["id"] in improving) + rnd.gauss(0, 0.2))
            pats = rnd.choice(patterns_pool) if acc < 85 else []
            etype = "correct" if acc >= 90 else "minor_slip" if acc >= 80 else rnd.choice(
                ["phonemic", "phonemic", "partial", "semantic"]) if acc >= 45 else "neologism"
            fluency = max(0, min(100, 100 - (lat - 1.5) * 8 - (3 - rate) * 12 + rnd.gauss(0, 5)))
            voice = max(0, min(100, 60 + 30 * progress + rnd.gauss(0, 6)))
            clarity = max(0, min(100, acc + rnd.gauss(0, 5)))
            scores = {"accuracy": round(acc), "clarity": round(clarity), "fluency": round(fluency),
                      "voice": round(voice), "overall": round(0.45 * acc + 0.2 * clarity + 0.2 * fluency + 0.15 * voice)}
            analysis = {"error_type": etype, "patterns": {p: {"examples": []} for p in pats},
                        "phoneme_accuracy": acc / 100, "acoustic": {"speech_detected": True, "response_latency_s": round(lat, 2),
                        "speech_rate_sps": round(rate, 2), "pause_count": rnd.randint(0, 2)}}
            outcome = "clear" if acc >= 80 else "close"
            if d >= 16 and k == 1 and acc < 85:  # a few recent tries the app could not judge
                analysis["needs_review"] = "conflict"
            c.execute("""INSERT INTO attempts (session_id, word_id, attempt_no, created_at, mode, cue_level, transcript,
                         stt_source, analysis, scores, outcome, caregiver_verdict, sample)
                         VALUES (?,?,?,?,?,?,?,?,?,?,?,?,1)""",
                      (sid, w["id"], 1, (t0 + timedelta(minutes=k * 2)).isoformat(), "repeat", 0, w["text"], "sample",
                       json.dumps(analysis), json.dumps(scores), outcome,
                       "good" if outcome == "unsure" and rnd.random() < 0.5 else None))
    if lang == "en":
        c.execute("INSERT INTO notes (created_at, text, sample) VALUES (?,?,1)",
                  ((datetime.now() - timedelta(days=3)).isoformat(), "Amma was tired today, stopped after 3 words."))


def clear_sample():
    with conn() as c:
        c.execute("DELETE FROM attempts WHERE sample=1")
        c.execute("DELETE FROM sessions WHERE sample=1")
        c.execute("DELETE FROM notes WHERE sample=1")


def profile() -> dict:
    with conn() as c:
        return dict(c.execute("SELECT * FROM profile WHERE id=1").fetchone())


def update_profile(data: dict):
    allowed = {"name", "language", "exercise_mode", "words_per_session", "reminder_time", "patience_s",
               "consent", "therapist_note", "caregiver_phone", "therapist_phone", "wa_reminders", "wa_weekly",
               "wa_report_day", "loud_target_s", "cue_order"}
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return
    with conn() as c:
        c.execute(f"UPDATE profile SET {', '.join(f'{k}=?' for k in fields)} WHERE id=1", list(fields.values()))


def words(lang: str, active_only=False) -> list[dict]:
    q = "SELECT * FROM words WHERE lang=?" + (" AND active=1" if active_only else "") + " ORDER BY id"
    with conn() as c:
        rows = [dict(r) for r in c.execute(q, (lang,))]
    for r in rows:
        r["aliases"] = json.loads(r.get("aliases") or "[]")
        r["has_audio"] = bool(r.pop("audio_file", None))
    return rows


def word(word_id: int) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT * FROM words WHERE id=?", (word_id,)).fetchone()
    return dict(r) if r else None


def streak(lang: str) -> int:
    with conn() as c:
        days = {r[0][:10] for r in c.execute("SELECT started_at FROM sessions WHERE lang=? AND words_done>0", (lang,))}
    d, n = date.today(), 0
    if d.isoformat() not in days:
        d -= timedelta(days=1)
    while d.isoformat() in days:
        n += 1
        d -= timedelta(days=1)
    return n


def needs_review(lang: str, limit: int = 20) -> list[dict]:
    """Attempts flagged as genuinely unsure by the app and not yet judged by a person."""
    with conn() as c:
        rows = c.execute("""SELECT a.id, a.created_at, a.transcript, a.analysis, a.audio_file IS NOT NULL AS has_audio,
                            w.text, w.concept, w.kind, w.photo FROM attempts a JOIN words w ON w.id=a.word_id
                            WHERE w.lang=? AND a.caregiver_verdict IS NULL
                              AND json_extract(a.analysis, '$.needs_review') IS NOT NULL
                            ORDER BY a.created_at DESC LIMIT ?""", (lang, limit)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        an = json.loads(d.pop("analysis") or "{}")
        d["reason"] = an.get("needs_review")
        d["ai_heard"] = (an.get("ai_listener") or {}).get("heard_as")
        out.append(d)
    return out


def report_payload(lang: str, days: int = 7) -> dict:
    since = (datetime.now() - timedelta(days=days)).isoformat()
    with conn() as c:
        sessions = [dict(r) for r in c.execute("SELECT * FROM sessions WHERE lang=? AND started_at>=?", (lang, since))]
        rows = [dict(r) for r in c.execute(
            """SELECT a.*, w.text AS word_text, w.kind AS word_kind FROM attempts a JOIN words w ON w.id=a.word_id
               WHERE w.lang=? ORDER BY a.created_at""", (lang,))]
        notes = [dict(r) for r in c.execute("SELECT created_at, text FROM notes WHERE created_at>=? ORDER BY created_at", (since,))]
    period = [r for r in rows if r["created_at"] >= since]
    per_word: dict[int, list] = {}
    for r in rows:  # full history gives a fairer "first vs latest"
        r["scores"] = json.loads(r["scores"] or "{}")
        r["analysis"] = json.loads(r["analysis"] or "{}")
        per_word.setdefault(r["word_id"], []).append(r)

    def avg(vals):
        vals = [v for v in vals if v is not None]
        return round(sum(vals) / len(vals), 1) if vals else None

    word_stats, pattern_totals, etype_totals = [], {}, {}
    for wid, att in per_word.items():
        sc = [a["scores"].get("overall") for a in att]
        first, latest = avg(sc[:3]), avg(sc[-3:])
        pats = {}
        for a in att:
            for p in (a["analysis"].get("patterns") or {}):
                pats[p] = pats.get(p, 0) + 1
        succ = sum(1 for a in att if a["outcome"] == "clear" or a["caregiver_verdict"] == "good")
        with_audio = [a for a in att if a.get("audio_file")]
        rec = []
        if with_audio:
            picks = {0, len(with_audio) // 2, len(with_audio) - 1}
            rec = [{"attempt_id": with_audio[i]["id"], "when": with_audio[i]["created_at"][:10]} for i in sorted(picks)]
        word_stats.append({
            "word_id": wid, "text": att[0]["word_text"], "kind": att[0]["word_kind"], "attempts": len(att),
            "first_score": first, "latest_score": latest, "trend": round((latest or 0) - (first or 0), 1),
            "success_rate": round(succ / len(att), 2),
            "avg_latency_s": avg([(a["analysis"].get("acoustic") or {}).get("response_latency_s") for a in att[-5:]]),
            "avg_rate_sps": avg([(a["analysis"].get("acoustic") or {}).get("speech_rate_sps") for a in att[-5:]]),
            "common_patterns": sorted(pats, key=lambda k: -pats[k])[:3],
            "history": [{"date": a["created_at"][:10], "score": a["scores"].get("overall")} for a in att][-30:],
            "recordings": rec,
        })
    for a in period:
        for p in (a["analysis"].get("patterns") or {}):
            pattern_totals[p] = pattern_totals.get(p, 0) + 1
        et = a["analysis"].get("error_type")
        if et:
            etype_totals[et] = etype_totals.get(et, 0) + 1

    daily = {}
    for a in rows:
        daily.setdefault(a["created_at"][:10], []).append(a["scores"].get("overall"))
    minutes = 0
    for s in sessions:
        try:
            minutes += (datetime.fromisoformat(s["ended_at"]) - datetime.fromisoformat(s["started_at"])).seconds / 60
        except Exception:
            pass
    return {
        "language": LANGUAGES[lang]["name"], "period_days": days,
        "sessions_done": len([s for s in sessions if s["words_done"]]),
        "days_practised": len({s["started_at"][:10] for s in sessions if s["words_done"]}),
        "minutes_practised": round(minutes), "attempts": len(period), "streak_days": streak(lang),
        "averages": {
            "accuracy": avg([a["scores"].get("accuracy") for a in period]),
            "clarity": avg([a["scores"].get("clarity") for a in period]),
            "fluency": avg([a["scores"].get("fluency") for a in period]),
            "voice": avg([a["scores"].get("voice") for a in period]),
            "latency": avg([(a["analysis"].get("acoustic") or {}).get("response_latency_s") for a in period]),
            "rate": avg([(a["analysis"].get("acoustic") or {}).get("speech_rate_sps") for a in period]),
        },
        "caregiver_confirmations": sum(1 for a in period if a["caregiver_verdict"]),
        # tries the app could not judge; the therapist should listen and decide
        "needs_therapist_review": [{"word": a["word_text"], "heard": a.get("transcript"), "reason": a["analysis"].get("needs_review"),
                                    "attempt_id": a["id"], "date": a["created_at"][:10]}
                                   for a in period if a["analysis"].get("needs_review") and not a["caregiver_verdict"]][-15:],
        "pattern_totals": pattern_totals, "error_type_totals": etype_totals,
        "words": sorted(word_stats, key=lambda w: -w["attempts"]),
        "daily_scores": [{"date": d, "score": avg(v)} for d, v in sorted(daily.items())][-30:],
        "caregiver_notes": notes, "therapist_note": profile().get("therapist_note", ""),
        "mood_checkins": {m: sum(1 for x in sessions if x.get("mood") == m) for m in ("good", "ok", "tired")},
        "sessions_with_tiredness": sum(1 for x in sessions if (x.get("fatigue_max") or 0) >= 60),
        "stopped_early": sum(1 for x in sessions if x.get("stopped_early")),
        "exercise_results": _exercise_results(rows),
        "weekly_checks": _probe_results(rows),
        "includes_sample_data": any(r["sample"] for r in rows),
    }


def _exercise_results(rows: list[dict]) -> dict:
    """Trends for the non-word exercises (loud voice, pa-ta-ka, singing, counting)."""
    out = {}
    for kind, key in (("loud", "max_phonation_s"), ("ddk", "rate_sps"), ("sing", "pitch_range_semitones"),
                      ("count", "word_accuracy")):
        vals = [((r["analysis"].get("exercise") or {}).get(key), r["created_at"][:10]) for r in rows
                if (r["analysis"].get("exercise") or {}).get("kind") == kind]
        vals = [(v, d) for v, d in vals if v is not None]
        if vals:
            out[kind] = {"measure": key, "first": vals[0][0], "latest": vals[-1][0], "best": max(v for v, _ in vals),
                         "tries": len(vals)}
    return out


def _probe_results(rows: list[dict]) -> list[dict]:
    """'Weekly word check': all words once, no hints, no feedback. Shows whether gains
    carry over to words that were not practised that week (generalisation)."""
    by_session: dict = {}
    for r in rows:
        if r.get("mode") == "probe":
            by_session.setdefault(r["session_id"], []).append(r)
    out = []
    for sid, att in sorted(by_session.items()):
        ok = sum(1 for a in att if a["outcome"] == "clear" or a["caregiver_verdict"] == "good")
        out.append({"date": att[0]["created_at"][:10], "words": len(att), "clear": ok,
                    "percent": round(100 * ok / max(len(att), 1))})
    return out
