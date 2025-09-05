# tests/simulate_webhook_post.py
import os
import json
import hmac
import hashlib
import requests

# Убедись, что OBSERVERHUB_WEBHOOK_SECRET совпадает с тем, что в твоём приложении
SECRET = os.environ.get("OBSERVERHUB_WEBHOOK_SECRET", "supersecret")
URL = os.environ.get("OBSERVERHUB_URL", "http://127.0.0.1:8000/webhook/github")

payload = {
    "action": "opened",
    "issue": {
        "number": 42,
        "title": "Prototype: can't build",
        "body": "Steps to reproduce...",
        "html_url": "https://github.com/org/repo/issues/42",
        "user": {"login": "alice"}
    },
    "repository": {"full_name": "org/repo"},
    "sender": {"login": "alice"}
}

raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

# Compute HMAC-SHA256 signature like GitHub: header value = "sha256=<hex>"
mac = hmac.new(SECRET.encode("utf-8"), raw, hashlib.sha256).hexdigest()
signature = "sha256=" + mac

headers = {
    "Content-Type": "application/json",
    "X-Hub-Signature-256": signature
}

resp = requests.post(URL, data=raw, headers=headers)
print("Status:", resp.status_code)
print("Body:", resp.text)
