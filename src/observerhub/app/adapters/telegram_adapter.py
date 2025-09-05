# src/observerhub/adapters/telegram_adapter.py
import os
import asyncio
import logging
from typing import Any, Optional
from telegram import Bot
from telegram.error import TelegramError
from src.observerhub.config import TELEGRAM_BOT_TOKEN
import re
import time
import json
import tempfile

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Config via env
TOKEN = TELEGRAM_BOT_TOKEN
DEFAULT_LOG = os.environ.get("OBSERVERHUB_TEST_LOG",
                            os.path.join(tempfile.gettempdir(), "observerhub_messages.log"))

# Create Bot instance (async)
if not TOKEN:
    BOT = None
    logger.warning("TELEGRAM TOKEN not set — adapter will log messages to file.")
else:
    BOT = Bot(token=TOKEN)

# Simple utility: escape text for MarkdownV2
# We'll escape characters known to break MarkdownV2.
_MDV2_SPECIAL = r'_*[]()~`>#+-=|{}.!'

def escape_markdown_v2(text: str) -> str:
    # Escape each special char with backslash
    return re.sub(r'([\\' + re.escape(_MDV2_SPECIAL) + r'])', r'\\\1', text)

async def _send_via_api(chat_id: int, text: str, parse_mode: str = "MarkdownV2",
                        disable_web_page_preview: bool = True, **kwargs: Any) -> Any:
    """Low-level send with simple retry/backoff. Returns Bot API response or raises."""
    # If no BOT configured, fallback to logging
    if BOT is None:
        entry = {"chat_id": chat_id, "text": text, "ts": time.time()}
        # Append to file for local dev
        with open(DEFAULT_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        logger.info("Logged message to %s (no BOT configured)", DEFAULT_LOG)
        return entry

    max_attempts = 5
    backoff = 1.0
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            # BOT is synchronous when not using asyncio context? In ptb v20 Bot has async methods.
            # Use await BOT.send_message(...)
            return await BOT.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_web_page_preview,
                **kwargs,
            )
        except TelegramError as e:
            last_exc = e
            logger.warning("Telegram send failed (attempt %s/%s): %s", attempt, max_attempts, e)
            # If rate-limited, TelegramError may contain a message with 'Too Many Requests: retry after X'
            # Try to parse retry-after
            retry_after = None
            try:
                msg = str(e)
                m = re.search(r"retry after (\d+)", msg)
                if m:
                    retry_after = int(m.group(1))
            except Exception:
                retry_after = None

            if retry_after:
                await asyncio.sleep(retry_after + 0.5)
            else:
                await asyncio.sleep(backoff)
                backoff *= 2
    # exhausted
    logger.error("Failed to send message after %s attempts: %s", max_attempts, last_exc)
    raise last_exc

async def send_message(chat_id: int, text: str, mention_tg_id: Optional[int] = None):
    """
    High-level send: escape text, optionally prepend mention, and call _send_via_api.
    """
    if mention_tg_id:
        # Format mention that works even if user has no username: tg://user?id=...
        mention = f"[\\u200b](tg://user?id={mention_tg_id}) "  # zero-width char to cause a click? Alternatively use [name](tg://user?id=id)
        # Better: user display name may be inserted in template; for simplicity just keep mention prefix
    else:
        mention = ""

    # Escape for MarkdownV2
    safe_text = escape_markdown_v2(text)
    full_text = mention + safe_text
    return await _send_via_api(chat_id=chat_id, text=full_text)
