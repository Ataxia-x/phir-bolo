"""First Sarvam AI call: text-to-speech, then speech-to-text on that audio.

Run from the project folder (the key is read from .env or the environment, never printed):
    docker compose run --rm phirbolo python scripts/sarvam_check.py
or without Docker, from backend/:
    python scripts/sarvam_check.py
"""
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
ENV = Path(__file__).resolve().parents[2] / ".env"
if ENV.exists():  # load .env without printing anything
    for line in ENV.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.split(" #")[0].strip())

from app import config  # noqa: E402
from app.services import sarvam  # noqa: E402


async def main():
    if not config.get("SARVAM_API_KEY"):
        sys.exit("SARVAM_API_KEY is not set. Add it to .env first.")
    text = "पानी"  # "water" in Hindi
    audio = await sarvam.speak(text, "hi-IN", pace=0.9)
    out = Path(__file__).with_name("sarvam_test.wav")
    out.write_bytes(audio)
    print(f"1. Text-to-speech OK: saved {len(audio)} bytes of audio to {out}")
    res = await sarvam.transcribe(audio, "hi-IN")
    print(f"2. Speech-to-text OK ({config.get('SARVAM_STT_MODEL')}): heard “{res['transcript']}” (expected “{text}”)")


asyncio.run(main())
