"""
Sarvam AI client: speech-to-text (STT) and text-to-speech (TTS).

Docs: https://docs.sarvam.ai/api-reference/speech-to-text/transcribe
      https://docs.sarvam.ai/api-reference/text-to-speech/convert

Both calls authenticate with the header `api-subscription-key`.
"""
import base64

import httpx

from .. import config

BASE = "https://api.sarvam.ai"


class SarvamError(Exception):
    pass


async def transcribe(wav: bytes, lang_code: str) -> dict:
    key = config.get("SARVAM_API_KEY")
    if not key:
        raise SarvamError("key not set")
    form = {"language_code": lang_code, "with_timestamps": "true"}
    model, mode = config.get("SARVAM_STT_MODEL"), config.get("SARVAM_STT_MODE")
    if model:
        form["model"] = model
    if mode and model.startswith("saaras"):
        form["mode"] = mode
    async with httpx.AsyncClient(timeout=40) as client:
        for attempt in range(2):
            r = await client.post(f"{BASE}/speech-to-text", headers={"api-subscription-key": key},
                                  data=form, files={"file": ("attempt.wav", wav, "audio/wav")})
            if r.status_code in (400, 422) and attempt == 0:
                # Older/newer models may reject an option: retry with the basics.
                form = {"language_code": lang_code}
                continue
            break
    if r.status_code != 200:
        raise SarvamError(f"Sarvam STT {r.status_code}: {r.text[:200]}")
    j = r.json()
    return {"transcript": j.get("transcript", ""), "language_code": j.get("language_code"),
            "language_probability": j.get("language_probability"), "timestamps": j.get("timestamps"),
            "source": "sarvam"}


async def speak(text: str, lang_code: str, pace: float = 0.8) -> bytes:
    """Returns WAV bytes of `text` spoken slowly in `lang_code`."""
    key = config.get("SARVAM_API_KEY")
    if not key:
        raise SarvamError("key not set")
    body = {"text": text, "language_code": lang_code, "target_language_code": lang_code, "pace": pace,
            "speech_sample_rate": 22050}
    if config.get("SARVAM_TTS_MODEL"):
        body["model"] = config.get("SARVAM_TTS_MODEL")
    if config.get("SARVAM_TTS_SPEAKER"):
        body["speaker"] = config.get("SARVAM_TTS_SPEAKER")
    async with httpx.AsyncClient(timeout=40) as client:
        r = await client.post(f"{BASE}/text-to-speech", json=body,
                              headers={"api-subscription-key": key, "Content-Type": "application/json"})
        if r.status_code in (400, 422):  # older API used `inputs` + `target_language_code`
            body2 = {k: v for k, v in body.items() if k not in ("text", "language_code")}
            body2["inputs"] = [text]
            r = await client.post(f"{BASE}/text-to-speech", json=body2,
                                  headers={"api-subscription-key": key, "Content-Type": "application/json"})
    if r.status_code != 200:
        raise SarvamError(f"Sarvam TTS {r.status_code}: {r.text[:200]}")
    audios = r.json().get("audios") or []
    if not audios:
        raise SarvamError("Sarvam TTS returned no audio")
    return base64.b64decode(audios[0])
