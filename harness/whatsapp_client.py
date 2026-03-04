"""
WhatsApp Business Cloud API Client
All functions return dict. Never raise to caller. Hebrew UTF-8 safe.
"""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
try:
    import requests
except ImportError:
    requests = None

MESSAGE_LOG = Path("state/message-log.json")

def _log_message(entry: dict):
    MESSAGE_LOG.parent.mkdir(exist_ok=True)
    logs = json.loads(MESSAGE_LOG.read_text(encoding="utf-8")) if MESSAGE_LOG.exists() else []
    # Never store more than 500 chars of content
    if "message" in entry:
        entry["message"] = entry["message"][:500]
    logs.append({"timestamp": datetime.now(timezone.utc).isoformat(), **entry})
    MESSAGE_LOG.write_text(json.dumps(logs, indent=2, ensure_ascii=False), encoding="utf-8")

def send_message(phone: str, message: str, lead_id: str) -> dict:
    """Send WhatsApp message. Returns dict, never raises."""
    if requests is None:
        return {"success": False, "error": "requests library not installed"}

    token = os.getenv("WHATSAPP_API_TOKEN", "")
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")

    if not token or not phone_id:
        _log_message({"action": "send_skipped", "lead_id": lead_id, "reason": "no_api_credentials"})
        return {"success": False, "error": "WHATSAPP_API_TOKEN or WHATSAPP_PHONE_NUMBER_ID not set"}

    url = f"https://graph.facebook.com/v19.0/{phone_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": phone.replace("+", "").replace("-", "").replace(" ", ""),
        "type": "text",
        "text": {"body": message}
    }

    for attempt in range(3):
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                message_id = data.get("messages", [{}])[0].get("id", "unknown")
                _log_message({"action": "sent", "lead_id": lead_id, "message_id": message_id, "phone": phone[-4:], "message": message})
                return {"success": True, "message_id": message_id, "timestamp": datetime.now(timezone.utc).isoformat(), "error": None}
            else:
                if attempt < 2:
                    time.sleep(5)
                    continue
                _log_message({"action": "send_failed", "lead_id": lead_id, "status_code": resp.status_code})
                return {"success": False, "error": f"API returned {resp.status_code}: {resp.text[:200]}"}
        except Exception as e:
            if attempt < 2:
                time.sleep(5)
                continue
            _log_message({"action": "send_failed", "lead_id": lead_id, "error": str(e)[:200]})
            return {"success": False, "error": str(e)[:200]}

    return {"success": False, "error": "max_retries_exceeded"}

def receive_webhook(payload: dict) -> dict:
    """Parse incoming WhatsApp webhook. Returns structured dict."""
    try:
        entry = payload.get("entry", [{}])[0]
        changes = entry.get("changes", [{}])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])

        if not messages:
            return {"type": "status_update", "data": payload}

        msg = messages[0]
        return {
            "lead_id": None,  # orchestrator maps phone → lead_id
            "message": msg.get("text", {}).get("body", ""),
            "phone": msg.get("from", ""),
            "timestamp": msg.get("timestamp", ""),
            "message_id": msg.get("id", "")
        }
    except Exception as e:
        return {"error": str(e), "raw": str(payload)[:200]}

def get_send_status(message_id: str) -> str:
    """Check message delivery status from local log."""
    if not MESSAGE_LOG.exists():
        return "unknown"
    logs = json.loads(MESSAGE_LOG.read_text(encoding="utf-8"))
    for entry in reversed(logs):
        if entry.get("message_id") == message_id:
            return entry.get("status", "sent")
    return "unknown"

def is_api_available() -> bool:
    """Health check — returns False if WhatsApp API unreachable. Max 2 seconds."""
    if requests is None:
        return False
    try:
        resp = requests.get("https://graph.facebook.com/", timeout=2)
        return resp.status_code < 500
    except Exception:
        return False
