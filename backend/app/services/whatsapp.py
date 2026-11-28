"""
WhatsApp reminders and reports.

Two ways, so it always works:

1. Automatic (needs keys): WhatsApp Business Cloud API from Meta.
   The server itself sends the 5 pm reminder and the weekly report.
   Docs: https://developers.facebook.com/docs/whatsapp/cloud-api/messages
   Note: WhatsApp only lets a business start a chat with a pre-approved
   *template* message. Free text is allowed only within 24 hours after the
   family last messaged your number. So for reminders set
   WHATSAPP_REMINDER_TEMPLATE to an approved template name (Meta gives you
   "hello_world" to test with).

2. One-tap (no keys): the app opens WhatsApp with the message already
   written ("click-to-chat", https://wa.me/<number>?text=...). The family
   just presses Send. This is built into the web page.
"""
import re

import httpx

from .. import config, db


class WhatsAppError(Exception):
    pass


def configured() -> bool:
    return bool(config.get("WHATSAPP_TOKEN") and config.get("WHATSAPP_PHONE_NUMBER_ID"))


def clean_number(n: str) -> str:
    digits = re.sub(r"\D", "", n or "")
    if len(digits) == 10:  # Indian mobile without country code
        digits = "91" + digits
    return digits


async def _post(body: dict) -> dict:
    if not configured():
        raise WhatsAppError("key not set")
    url = (f"https://graph.facebook.com/{config.get('WHATSAPP_API_VERSION')}/"
           f"{config.get('WHATSAPP_PHONE_NUMBER_ID')}/messages")
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(url, json=body, headers={"Authorization": f"Bearer {config.get('WHATSAPP_TOKEN')}"})
    if r.status_code >= 300:
        raise WhatsAppError(f"WhatsApp {r.status_code}: {r.text[:200]}")
    return r.json()


async def send_text(to: str, text: str) -> dict:
    return await _post({"messaging_product": "whatsapp", "to": clean_number(to), "type": "text",
                        "text": {"preview_url": False, "body": text[:4000]}})


async def send_template(to: str, name: str, lang: str = "en", params: list[str] | None = None) -> dict:
    tpl = {"name": name, "language": {"code": lang}}
    if params:
        tpl["components"] = [{"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}]
    return await _post({"messaging_product": "whatsapp", "to": clean_number(to), "type": "template", "template": tpl})


async def send(to: str, text: str, kind: str, template: str = "") -> dict:
    """Send and log. Uses a template when one is configured (needed for reminders)."""
    try:
        if template:
            params = [] if template == "hello_world" else [text[:900]]
            res = await send_template(to, template, config.get("WHATSAPP_TEMPLATE_LANG"), params)
        else:
            res = await send_text(to, text)
        status, detail = "sent", str(res.get("messages", [{}])[0].get("id", ""))
    except Exception as e:
        status, detail = "failed", str(e)[:300]
    with db.conn() as c:
        c.execute("INSERT INTO wa_log (created_at, to_number, kind, status, detail) VALUES (?,?,?,?,?)",
                  (db.now(), clean_number(to), kind, status, detail))
    return {"status": status, "detail": detail}


def report_text(rep: dict, stats: dict, name: str) -> str:
    """Plain-text weekly report that reads well on WhatsApp (uses *bold*)."""
    lines = [f"*Phir Bolo · weekly practice report for {name}*", "", rep.get("headline", ""), "",
             rep.get("summary_patient_language", ""), "",
             f"Sessions: {stats.get('sessions_done')} on {stats.get('days_practised')} days · "
             f"{stats.get('minutes_practised')} min",
             f"Improving: {', '.join(rep.get('words_improving') or []) or '-'}",
             f"Still hard: {', '.join(rep.get('words_hard') or []) or '-'}", "",
             "*For the therapist*", rep.get("summary_therapist", ""), "", "*Plan for next week*"]
    for p in rep.get("plan") or []:
        lines.append(f"• {p.get('goal')} ({p.get('frequency')}): {p.get('exercise')} [{', '.join(p.get('words') or [])}]")
    lines += ["", rep.get("encouragement", ""), "",
              "_This app supports therapy prescribed by your speech therapist. It does not diagnose or replace therapy._"]
    return "\n".join(l for l in lines if l is not None)
