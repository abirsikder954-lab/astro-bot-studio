"""
Example only: load exported ASTRO BOT STUDIO JSON in your own bot backend.
Install httpx: pip install httpx
Never put a bot token in this file or commit secrets.
"""
import json
from pathlib import Path

def load_studio_config(path="astro-bot-config.json"):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {
        "welcome": data.get("welcome", ""),
        "buttons": data.get("buttons", []),
        "theme": data.get("theme", "violet"),
        "premium_emoji_id": data.get("premium_emoji_id", ""),
    }

def telegram_inline_keyboard(config):
    """Build standard Telegram URL buttons; no CSS styling is possible."""
    rows = []
    for button in config["buttons"]:
        label = button.get("label", "").strip()
        url = button.get("url", "").strip()
        if label and url.startswith(("https://", "http://")):
            rows.append([{"text": label, "url": url}])
    return {"inline_keyboard": rows}

# In your own bot's /start handler:
# config = load_studio_config()
# await message.answer(config["welcome"], reply_markup=...)
