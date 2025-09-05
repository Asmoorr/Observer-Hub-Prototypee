# src/observerhub/services/notify_service.py
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path
import os
from ..adapters.telegram_adapter import send_message
from ...config import DEFAULT_CHAT_ID

BASE_DIR = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = BASE_DIR / "app/templates"
env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=select_autoescape(["html","xml"]))

async def notify_issue_created(dto: dict):
    tpl = env.get_template("issue_opened.md.jinja")
    text = tpl.render(
        repo_full_name=dto.get("repo_full_name"),
        issue_number=dto.get("issue_number"),
        issue_title=dto.get("issue_title"),
        issue_url=dto.get("issue_url"),
        author_login=dto.get("author_login"),
        sender_login=dto.get("sender_login")
    )
    chat_id = int(os.environ.get("OBSERVERHUB_DEFAULT_CHAT_ID", DEFAULT_CHAT_ID))
    # call adapter (async)
    await send_message(chat_id, text)
