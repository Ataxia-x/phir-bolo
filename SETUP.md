# Phir Bolo: quick setup (5 steps)

## 1. Install Docker Desktop
Download it from https://www.docker.com/products/docker-desktop/, install it, and **open it**.
Wait until it says *Engine running*.

## 2. Unzip and open a terminal in the folder
```bash
cd ~/Downloads/phir-bolo        # wherever you unzipped it
```

## 3. Add the API keys (optional: the app runs without them in demo mode)
```bash
cp .env.example .env            # Windows: copy .env.example .env
```
Open `.env` in any text editor and paste your keys after the `=` signs:

```ini
SARVAM_API_KEY=paste-your-sarvam-key-here      # speech recognition + Indian voices
GEMINI_API_KEY=paste-your-gemini-key-here      # analysis, therapy plan, reports
```

| Key | Get it from | What it switches on |
|---|---|---|
| `SARVAM_API_KEY` | https://dashboard.sarvam.ai → API Keys | Real speech-to-text in 11 Indian languages (verbatim, so errors are kept), natural voices for prompts, model voice for sound-level scoring |
| `GEMINI_API_KEY` | https://aistudio.google.com/apikey → Create API key | Gemini listens to every attempt (second opinion and per-syllable check), meaning hints for picture naming, the weekly report and plan |

Optional extras in the same `.env` file:
- `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` and `WHATSAPP_REMINDER_TEMPLATE` turn on **automatic** WhatsApp reminders and reports (Meta WhatsApp Cloud API).
- Without them, the **Send on WhatsApp** button still works: it opens WhatsApp with the report already written, and you just press Send.

> **Other way to add keys:** start the app, then go to **Settings → AI services**, paste the keys and press **Save**.
> They are stored only on your computer, in `data/settings.json`.
> Never commit `.env` to GitHub. It is already listed in `.gitignore`.

## 4. Start the app
```bash
docker compose up --build
```
The first time takes 1–3 minutes. It's ready when you see `Uvicorn running on http://0.0.0.0:8000`.

## 5. Open http://localhost:8000 in Chrome or Edge
Allow the microphone when the browser asks. The app opens in **English**. To change the language, tap the **language pill** in the top right corner (or go to Settings → Language). Tap **Family** (top right) to see the speech analysis.

**To stop:** press `Ctrl + C`, or run `docker compose down`.
Your data stays in the `data/` folder.

---

### No Docker? Run it with Python 3.10+
```bash
cd phir-bolo/backend
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export SARVAM_API_KEY=...  GEMINI_API_KEY=...          # Windows: set SARVAM_API_KEY=...
uvicorn app.main:app --port 8000
```

### Try it on a phone or share a live link
Browsers only allow the microphone on `https://` (or on `localhost`).
Keep the app running, then in a second terminal run:
```bash
npx localtunnel --port 8000          # or: cloudflared tunnel --url http://localhost:8000
```
Open the `https://…` link it prints, on any phone.

### Common problems
| Problem | Fix |
|---|---|
| "Cannot connect to the Docker daemon" | Open Docker Desktop first |
| Port 8000 busy | In `docker-compose.yml`, change `"8000:8000"` to `"8080:8000"` and open http://localhost:8080 |
| Mic does nothing | Click the 🔒 icon in the address bar → allow the microphone. Use Chrome or Edge. |
| "Gemini failed …" | Check the key. You can also set `GEMINI_MODEL=gemini-3-flash-preview` (or a newer model). The app also tries backup models automatically in `.env` |
| Sarvam error | Set `SARVAM_STT_MODEL=saaras:v4` (or `saarika:v2.5`) in `.env` |
| Changed `.env` but nothing happens | Restart: `Ctrl + C`, then `docker compose up` |

---

## Check that your Sarvam key works (one command)
```bash
docker compose run --rm phirbolo python scripts/sarvam_check.py
```
It turns the word "पानी" into speech with Sarvam, saves it as `backend/scripts/sarvam_test.wav`, then sends that audio back to Sarvam's speech-to-text and prints what it heard. The key is read from `.env` and is never printed.

## Host it on Render (free public link for judges)
1. Push this folder to GitHub (`.env` is ignored, so your keys stay on your computer).
2. Go to https://dashboard.render.com → **New** → **Blueprint** → pick the repo. Render reads `render.yaml`.
3. When it asks, paste `SARVAM_API_KEY` and `GEMINI_API_KEY`. Press **Apply**.
4. After 3–5 minutes you get a link like `https://phir-bolo.onrender.com`. It uses HTTPS, so the microphone works on phones.

Good to know about the free plan: the app sleeps after 15 minutes without visitors, so the first visit takes about a minute to wake up. Open it once just before judging. Practice data resets when the app restarts. On the hosted link the key fields in Settings are locked (`LOCK_SETTINGS=true`), so visitors cannot change your keys.
