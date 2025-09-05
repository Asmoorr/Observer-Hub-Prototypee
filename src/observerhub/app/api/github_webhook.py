# src/observerhub/app/api/github_webhook.py
import json, hmac, hashlib
from typing import Tuple
from ...config import OBSERVERHUB_WEBHOOK_SECRET
from ..services.github_service import normalize_issue_event
from ..services.notify_service import notify_issue_created

def _validate_signature(raw_body: bytes, headers: dict) -> bool:
    # same as before
    sig_header = headers.get("X-Hub-Signature-256") or headers.get("x-hub-signature-256")
    if not sig_header:
        return False
    try:
        sig_hex = sig_header.split("sha256=")[1]
    except Exception:
        return False
    mac = hmac.new(OBSERVERHUB_WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256)
    return hmac.compare_digest(mac.hexdigest(), sig_hex)

async def handle_github_webhook(raw_body: bytes, headers: dict) -> Tuple[bool, str]:
    if not _validate_signature(raw_body, headers):
        return False, "invalid signature"
    try:
        payload = json.loads(raw_body.decode())
    except Exception as e:
        return False, f"invalid json: {e}"

    event = payload.get("action")
    if event != "opened" or "issue" not in payload:
        return False, "not an 'issues opened' event"

    dto = normalize_issue_event(payload)
    # Await to notify (for prototype we do it synchronously on request)
    await notify_issue_created(dto)
    return True, "processed"
