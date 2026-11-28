# 🗣️ Phir Bolo: "Speak again"

**A voice-first home speech-practice partner for stroke survivors, in 11 Indian languages.**
Built for the *India Runs on Voice (Scaler × Wispr)* hackathon, Healthcare access track.

After a stroke, many people live with **aphasia** (they know what they want to say but can't find or form the word) or **dysarthria** (slurred speech from weak mouth muscles). Recovery depends on daily practice. But therapy visits are short and weeks apart, and at home nobody knows what to practise or whether it's working.

Phir Bolo runs the therapist's plan at home every day:

1. It **says a word slowly**, or shows a picture and asks *"What is this?"*.
2. The patient **answers aloud**.
3. The app **listens and analyses the speech**: which sounds changed, how long the patient took to start, pauses, speaking rate, loudness and pitch.
4. It **encourages** the patient ("Well done!", "Good try, once more"). It **never says "wrong"**.
5. If the patient is stuck, it gives the **first sound** ("paa…"), then the **whole word**.
6. The app **judges every try by itself**. Tries it genuinely cannot judge go to a **For the therapist to check** list, never back to the patient.
7. **Gemini** writes a weekly report, a therapy plan and progress notes for the family and the therapist. The report includes recordings of the first, middle and latest attempt for each word.

> This app supports therapy prescribed by a speech therapist. It does not diagnose or replace therapy.

📌 **Quick start:** see [SETUP.md](SETUP.md), which covers 5 steps and where to paste the Sarvam and Gemini keys.
🩺 **Checked against current speech-therapy practice:** see [CLINICAL_REVIEW.md](CLINICAL_REVIEW.md).

---

## ✨ What's in the prototype

| Area | What it does |
|---|---|
| **Voice-first session** | Spoken prompts, auto-listening, auto-stop after the patient goes quiet (the wait is adjustable: 3, 6 or 10 s), cue ladder (picture → first sound → whole word), at most 3 tries per word, kind stop when the patient says "bas" or "ruko" or taps ✋ |
| **Speech assessment** (the core) | Sound-by-sound comparison of target vs spoken word for 9 Indian scripts plus Roman text, 16 error patterns, 9 word-level error types, acoustic measures, and five scores (Accuracy, Clarity, Fluency, Voice, Overall) |
| **Two listeners, one decision** | Sarvam AI transcribes in *verbatim* mode, so errors are kept, not "cleaned up". Gemini **listens to the same audio** as a second opinion, and the sound itself is scored without any transcript. The app **decides by itself** from these checks; the patient is never asked to judge their own speech. Only tries the app genuinely cannot judge (its checks strongly disagree, or there is too little sound) are listed under **For the therapist to check** and in the weekly report, where the therapist listens and gives the verdict. |
| **Gemini reports** | Weekly summary in the patient's language plus English for the therapist. Also: observations with severity, a *possible profile* (worded as a hypothesis for the therapist to confirm), words improving and words still hard, a next-week plan, caregiver tips, and questions to ask the therapist. **One tap applies the plan's focus words to the next sessions.** |
| **Progress** | Daily score chart, a mini trend line per word, recordings (first, middle, latest), recent attempts, caregiver notes |
| **No-typing setup** | Add a word by **saying it**: Sarvam fills in the text, and the family's own voice becomes the model the patient copies. You can pick a picture or take a photo. Caregiver **voice notes** ("Amma was tired today") are also added by speaking. |
| **11 languages** | Each language has its own native starter words, including a local staple food, a local dish or drink, the everyday word for mother and the usual greeting (for example இட்லி, அம்மா, வணக்கம் in Tamil). English (the default), Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia. Switch any time with the **language pill in the top right corner** or in Settings. This covers the whole UI, the spoken prompts and the starter word lists. |
| **Elderly-friendly UI** | One big **Start practice** button on a calm home screen; other exercises sit behind **More practice**. During practice the microphone sits bottom-centre in the thumb zone, with *Hear again* and *Skip* beside it. Tap targets are 64–132 px, body text is 20 px bold-ish (3 size levels), near-black on warm white. Drawn cut-out pictures and line icons instead of emoji; Figtree + Noto Sans fonts for all 9 Indian scripts. The analysis is hidden from the patient (Family view only) and opens as a short summary with *See details*. A broken streak is never mentioned. |
| **Sound-level scoring (no transcript)** | Recognisers "auto-correct" unclear speech. So the app also judges the **sound itself** in three ways: by counting syllable beats in the audio, by comparing the attempt with a **model voice** (the family's recording, or Sarvam's voice) using MFCC + Dynamic Time Warping, which gives a score per syllable (पा ✓ नी ✗), and with Gemini's per-syllable check. If the checks strongly disagree, the try goes to the therapist's review list. |
| **8 practice modes the patient can pick** | Today's plan, Repeat after me, Name the picture, Say a sentence, **Sing it** (melodic intonation: two-note tune, tap on each syllable), **Loud voice** (hold "aaa": seconds and loudness), **Pa-ta-ka** (speed and evenness of the speech muscles), **Counting** (automatic speech). There is also a **weekly no-hint word check** that shows whether progress carries over to other words. |
| **Hint order** | The therapist chooses *least help first* (picture → meaning hint → first sound → whole word) or *most help first / errorless* (better for severe aphasia). Gemini can write **meaning hints** in the patient's language. |
| **Mood and tiredness** | "How are you feeling today?": tap one of three faces (Good, Okay, Tired) or just say it. A tired day gives a shorter session. During the session the app watches for tiredness (softer voice, slower speech, longer delay before speaking, falling scores) and kindly offers to stop. Mood and energy appear in the report. |
| **WhatsApp** | The **Send on WhatsApp** button sends the weekly report to the family and therapist. With Meta WhatsApp Cloud API keys, the **daily reminder** (only if the patient hasn't practised yet) and the **weekly report** are sent automatically. |
| **Reminder** | At the set time (default 5 pm) it plays a chime and says *"Time for your practice. Shall we start?"*. Saying "haan" starts the session. |
| **Works with no keys** | Demo mode: a simulated recogniser (clearly labelled) or the browser's speech recognition, plus rule-based analysis and reports. The **acoustic analysis is always real.** |
| **Sample data** | 3 weeks of labelled *Sample* practice in English and Hindi (6 words improving), so the reports have something to show. You can remove it in Settings. |

---

## 🚀 How to run it (step by step)

You have **two options**. Option A (Docker) is what the judges will use. Option B is handy while you are coding.

### Option A: Docker (one command)

**Step 1. Install Docker Desktop** from https://www.docker.com/products/docker-desktop/ and open it. Wait until it says "Engine running".

**Step 2. Get the code.** If it's on GitHub:
```bash
git clone https://github.com/<your-username>/phir-bolo.git
cd phir-bolo
```
(Or just open a terminal inside this `phir-bolo` folder.)

**Step 3 (optional). Add your API keys.** You can skip this step: the app works without keys.
```bash
cp .env.example .env        # Windows PowerShell: copy .env.example .env
```
Open `.env` in any text editor and paste your keys after the `=` signs (see "Getting API keys" below).

**Step 4. Start the app.**
```bash
docker compose up --build
```
The first run takes 1–3 minutes, because it downloads Python and installs the libraries. You are ready when you see `Uvicorn running on http://0.0.0.0:8000`.

**Step 5. Open http://localhost:8000** in **Chrome or Edge**. Allow the microphone when the browser asks.

To stop the app, press `Ctrl + C` in the terminal, or run `docker compose down`. Your practice data is kept in the `data/` folder.

### Option B: Without Docker (plain Python)

You need **Python 3.10 or newer** (`python3 --version`).
```bash
cd phir-bolo/backend
python3 -m venv .venv                 # creates an isolated Python environment
source .venv/bin/activate             # Windows: .venv\Scripts\activate
pip install -r requirements.txt       # installs FastAPI, numpy, etc.
export SARVAM_API_KEY=...             # optional (Windows: set SARVAM_API_KEY=...)
export GEMINI_API_KEY=...             # optional
uvicorn app.main:app --reload --port 8000
```
Then open http://localhost:8000. `--reload` restarts the server every time you save a Python file.

Run the tests: `python tests/test_phonetics.py`

### Getting API keys (both optional)

| Service | Used for | Where to get it |
|---|---|---|
| **Sarvam AI** | Speech-to-text in 11 Indian languages, natural Indian voices for prompts | https://dashboard.sarvam.ai → API keys |
| **Google Gemini** | Second listener on each recording, weekly report, therapy plan | https://aistudio.google.com/apikey |

You can also paste the keys **inside the app**: go to ⚙️ Settings → 🔑 AI services. They are saved to `data/settings.json` on the server only. The page shows **"key not set"** for any key that is missing.

### Trying it on your phone

Browsers only allow the microphone on `https://` pages, or on `localhost`. To try the app on a phone:
- Run it on your laptop.
- Make a temporary https link with a tunnel, for example `npx localtunnel --port 8000` or `cloudflared tunnel --url http://localhost:8000`.
- Open that link on the phone.

This tunnel is also the simplest way to get the optional **live link** for the submission.

---

## 🎬 Suggested 3-minute demo script

1. **Home.** The app opens in English. Tap the **language pill** (top right) and pick हिन्दी. Point out the one big Start button and the streak. Say "haan" to the reminder, or tap Start.
2. **Practice.** The app says "सुनिए… पानी… अब आप बोलिए". Say "पानी" and you get a star with "बहुत बढ़िया!" Then say "पनी" and you get "अच्छी कोशिश, एक बार और", followed by the first-sound cue.
3. **Turn on Family view** (top right). Show the short analysis summary, then tap **See details**: the sound-by-sound comparison (`aa → a`), the five score rings, the delay before speaking, pauses, the pitch range, and the second listener.
4. Say a *different* word, such as "चाय" when the target is "पानी". The app labels it a **word-finding error**, encourages the patient, and moves to the next hint by itself.
5. Say **"बस"**. The session ends kindly.
6. **Progress → Make report.** Show the Gemini report, then tap *Use these words*.
7. **Words → Add word.** Say "Rahul" and the family voice is saved.
8. **Language pill → தமிழ்.** The whole UI and the spoken prompts switch language.

---

## 🧠 How the speech assessment works

```
 microphone ──► 16 kHz WAV ──┬──► Sarvam STT (verbatim) ──► transcript ──┐
  (browser)                  │                                         ▼
                             ├──► acoustic analysis (numpy) ──► phonetic comparison ──► scores ──► outcome
                             │    latency, pauses, rate,          target vs heard       0-100     clear / close /
                             │    loudness, SNR, pitch            16 error patterns               unsure / none / stop
                             └──► Gemini listens (2nd opinion) ─────────────────────────────┘
```

**1. Phonetic comparison** (`backend/app/analysis/phonetics.py`)
- All nine Brahmic scripts in Unicode share the same layout, so **one table converts Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada and Malayalam** into sound units. For example, `पानी → p aa n ii`. It handles the inherent "a" vowel, virama, nukta, anusvara, Malayalam chillu letters and the Punjabi addak. Roman text like "paani" is also supported.
- A **weighted edit distance** aligns the target with what was heard. Swapping similar sounds costs less than swapping unrelated ones: `aa→a` costs 0.25, `kh→k` 0.35, `b→p` 0.45, and an unrelated swap 1.0.
- Reading the alignment gives **16 patterns therapists use**: vowel length, aspiration, voicing, retroflex↔dental, sibilants, nasals, r/l, stopping, first sound left out, final sound dropped, cluster simplified, extra sound, swapped order (metathesis), and more.
- **Word-level error types**: correct, minor slip, phonemic (sound errors), **semantic** (said another real word from the list, a sign of word-finding difficulty), **perseveration** (repeated the previous word), **partial** (started but did not finish), **stutter** (part-word repetition), neologism (non-word), and no response.
- For phrases, it scores word by word first (like word error rate), then sound by sound.
- Therapists can add **accepted alternative pronunciations** for a word (the pencil button in Family view).

**2. Acoustic analysis** (`backend/app/analysis/acoustic.py`), which works with no internet:
- **Response latency**: how long before the patient started speaking. Long delays mean word-finding effort.
- **Pauses**: how many, the total, and the longest. Also the **speaking rate** and **articulation rate**, in syllables per second.
- **Loudness** (dBFS) and **signal-to-noise ratio**. These trigger "Please speak a little louder" or "Can we turn off the TV?".
- **Pitch range** in semitones. A flat pitch (monotone) is a sign of dysarthria. **Loudness wobble** shows how steady the voice is.

**2b. Sound-level scoring** (`backend/app/analysis/soundscore.py`), which works without a transcript:
- **Syllable beats**: the app finds energy peaks in the 300–3000 Hz band (one per syllable) and compares their number with the target's syllables. A dropped syllable shows up even if the recogniser hides it.
- **Model-voice match**: both recordings are turned into MFCC features (how a sound "looks" in frequency, frame by frame). Dynamic Time Warping then lines them up, even if the patient speaks three times slower. The distance is compared with the model played *backwards* (same sounds, wrong order), so 50 means chance and 100 means very close. The model is split into syllables, so each one gets its own score.
- **Gemini per-syllable judgement**: each written syllable is marked ok, changed or missing.

**3. Scores and outcome.** The measures above combine into Accuracy, Clarity, Fluency, Voice and Overall. The outcome is never "wrong". It is one of:
- **clear**: well done
- **close**: good try, once more
- **needs therapist review**: the patient just hears "good try"; the try is listed for the therapist when the checks strongly disagree or there is too little sound to judge
- **none**: take your time
- **stop**: the session ends kindly

**4. Gemini** (`backend/app/services/gemini.py`)
- `listen()` sends the actual audio, the target and our measurements. It gets back what Gemini heard, an intelligibility score, notes on articulation, voice and fluency, a pattern hint, and a caregiver tip.
- `report()` turns the stored history into the weekly report and plan. It returns structured JSON and is told to use the wording of a hypothesis, not a diagnosis.

---

## 🎨 Design

The redesign follows published 2026 mobile-UI trends and research on apps for older adults:

- **Thumb-zone layout:** the main action sits at the bottom centre; extra options open in bottom sheets (muz.li, *UI design trends 2026*).
- **Senior readability:** body text of at least 20 pt, bold weights, near-black text with high contrast, clear borders on buttons (arXiv 2504.12690, *design guidelines for older adults*; Nielsen Norman Group, *Usability for seniors*).
- **One primary action per screen**, a bento-style stats row, pastel cards for each exercise, and a calm warm-white surface.
- **No emoji:** Lucide line icons (ISC licence) and original drawn cut-out illustrations, so there are no copyright issues. Families can replace any picture with their own photo (Add word → *Or take a photo*).
- **Fonts:** Figtree for Latin text and Noto Sans for Devanagari, Bengali, Tamil, Telugu, Kannada, Malayalam, Gujarati, Gurmukhi and Odia (SIL Open Font License), bundled so the app works offline.

## 📁 Project structure

```
phir-bolo/
├── docker-compose.yml        ← one-command start
├── .env.example              ← copy to .env and add keys (optional)
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py           ← all API routes (FastAPI) + serves the frontend
│   │   ├── config.py         ← keys from env or the Settings screen
│   │   ├── db.py             ← SQLite storage, sample data, progress statistics
│   │   ├── content.py        ← 11 languages, starter words, "bas"/"haan" words
│   │   ├── analysis/
│   │   │   ├── phonetics.py  ← script → sounds, alignment, error patterns, syllables
│   │   │   ├── acoustic.py   ← latency, pauses, rate, loudness, pitch, scores
│   │   │   ├── soundscore.py ← transcript-free scoring: syllable beats, MFCC+DTW model match
│   │   │   ├── exercises.py  ← loud voice, pa-ta-ka, singing, counting
│   │   │   └── fatigue.py    ← mood from speech + tiredness score
│   │   └── services/
│   │       ├── sarvam.py     ← Sarvam speech-to-text + text-to-speech
│   │       ├── gemini.py     ← Gemini second listener, meaning hints, reports
│   │       ├── whatsapp.py   ← WhatsApp Cloud API reminders/reports
│   │       └── mock.py       ← demo mode (no keys)
│   └── tests/test_phonetics.py
├── frontend/                 ← plain HTML/CSS/JS, no build step
│   ├── index.html
│   ├── styles.css
│   ├── i18n.js               ← UI text in 11 languages
│   ├── icons.js              ← Lucide line icons (ISC licence), inline so it works offline
│   ├── illustrations.js      ← drawn cut-out pictures for words, exercises and moods
│   ├── fonts/                ← Figtree + Noto Sans (9 Indian scripts), OFL licence
│   ├── recorder.js           ← mic → 16 kHz WAV, live level, auto-stop
│   └── app.js                ← screens, session engine, reports
└── data/                     ← created at runtime: database + recordings
```

### Main API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/status` | Which keys are set, the languages, the patient profile |
| POST | `/api/session/start` | Picks today's words (focus words first, then the hardest) |
| POST | `/api/attempt` | **Core.** Send a WAV recording; get back the transcript, analysis, scores and outcome |
| POST | `/api/attempt/{id}/verdict` | The caregiver's "That was good" or "Try again" |
| POST | `/api/transcribe` | Speech-to-text for adding words, notes, and "haan" |
| POST | `/api/tts` | Sarvam voice. Returns 204 when there is no key, and the browser speaks instead |
| GET | `/api/progress` | Per-word trends, averages, recordings |
| POST | `/api/report` | Gemini (or demo) weekly report and plan |
| POST | `/api/plan/apply` | Use the report's focus words in the next sessions |
| POST | `/api/mood` | Mood check by tap or by voice |
| POST | `/api/words/{id}/semantic` | Gemini writes a meaning hint for picture naming |
| POST | `/api/whatsapp/send` | Send the report or a reminder on WhatsApp (Cloud API) |

FastAPI also gives you interactive API docs at **http://localhost:8000/docs**.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `docker: command not found` | Install Docker Desktop and open it once |
| Port 8000 already in use | Change `"8000:8000"` to `"8080:8000"` in `docker-compose.yml` and open http://localhost:8080 |
| The mic button does nothing | Allow the microphone (the 🔒 icon in the address bar), and use Chrome or Edge on `localhost` or `https` |
| No voice for prompts | Without a Sarvam key, the browser's own voice speaks. Some systems have no Indian-language voices installed, so add a Sarvam key for natural voices. |
| "Gemini failed…" in a report | Check the key. If the model name has changed, set `GEMINI_MODEL` in `.env` (for example `gemini-3-flash-preview`). The app also tries backup models automatically |
| Sarvam errors | Model names change over time. Set `SARVAM_STT_MODEL` in `.env` (for example `saaras:v4` or `saarika:v2.5`) |

## ⚠️ Honest limitations

- Speech recognisers are trained on typical speech, so aphasic or slurred speech **will** sometimes be misheard. That is why the app uses two listeners, lets the caregiver decide, and gives the therapist real recordings.
- Sound-level comparison is approximate for English, because English spelling is not phonetic.
- UI translations were written for this prototype. They should be reviewed by native speakers before a pilot.
- Pilot targets and clinical wording must be validated with speech-language pathologists.
