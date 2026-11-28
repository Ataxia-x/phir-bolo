"""
Configuration.

Keys can come from two places (the second wins):
  1. environment variables (e.g. from the .env file used by docker compose)
  2. the Settings screen in the app, saved to data/settings.json

If a key is missing, the app still runs in DEMO MODE and shows "key not set".
"""
import json
import os
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parents[2] / "data"))
AUDIO_DIR = DATA_DIR / "audio"
DB_PATH = DATA_DIR / "phirbolo.db"
SETTINGS_FILE = DATA_DIR / "settings.json"
DATA_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

DEFAULTS = {
    "SARVAM_API_KEY": "",
    "GEMINI_API_KEY": "",
    # Model names change over time; override them here without touching code.
    "SARVAM_STT_MODEL": "saaras:v4",
    "SARVAM_STT_MODE": "verbatim",  # keep the patient's words exactly as spoken
    "SARVAM_TTS_MODEL": "",          # empty = Sarvam's default voice model
    "SARVAM_TTS_SPEAKER": "",
    "GEMINI_MODEL": "gemini-3-flash-preview",
    "GEMINI_LISTEN": "true",         # also let Gemini listen to each attempt
    # WhatsApp Business Cloud API (Meta) for automatic reminders/reports. Optional.
    "WHATSAPP_TOKEN": "",
    "WHATSAPP_PHONE_NUMBER_ID": "",
    "WHATSAPP_API_VERSION": "v21.0",
    "WHATSAPP_REMINDER_TEMPLATE": "",  # approved template name, e.g. "hello_world" for testing
    "WHATSAPP_TEMPLATE_LANG": "en",
}


def _file_settings() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text())
    except Exception:
        return {}


def get(name: str) -> str:
    val = _file_settings().get(name)
    if val:
        return str(val)
    return os.getenv(name, DEFAULTS.get(name, "")) or DEFAULTS.get(name, "")


def save(updates: dict) -> None:
    current = _file_settings()
    for k, v in updates.items():
        if k in DEFAULTS:
            if v is None or v == "":
                current.pop(k, None)
            else:
                current[k] = str(v).strip()
    SETTINGS_FILE.write_text(json.dumps(current, indent=2))


def status() -> dict:
    return {
        "sarvam": bool(get("SARVAM_API_KEY")),
        "gemini": bool(get("GEMINI_API_KEY")),
        "sarvam_stt_model": get("SARVAM_STT_MODEL"),
        "gemini_model": get("GEMINI_MODEL"),
        "gemini_listen": get("GEMINI_LISTEN").lower() == "true",
        "whatsapp": bool(get("WHATSAPP_TOKEN") and get("WHATSAPP_PHONE_NUMBER_ID")),
        "whatsapp_template": get("WHATSAPP_REMINDER_TEMPLATE"),
        "locked": os.environ.get("LOCK_SETTINGS", "").lower() == "true",
    }
