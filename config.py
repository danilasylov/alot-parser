import os
import json
from pathlib import Path
from datetime import datetime, timezone

PARSER_DIR = Path(__file__).parent.resolve()
SESSION_PROFILE_DIR = PARSER_DIR / "session_profile"
SESSION_META_FILE = PARSER_DIR / "session.json"
COOKIES_FILE = PARSER_DIR / "cookies.json"
SEEN_IDS_FILE = PARSER_DIR / "seen_ids.json"
LAST_ID_FILE = PARSER_DIR / "last_id.json"

ALOT_BASE_URL = "https://alot.pro"
PROJECTS_URL = "https://alot.pro/projects/"

TARGET_CATEGORIES = ["Программирование", "ИИ / Автоматизация", "Автоматизация"]
CATEGORY_KEYWORDS = [
    "программирован", "python", "javascript", "бот", "парсер", "скрипт",
    "автоматизац", "ии", "ai", "нейро", "искусственный интеллект",
    "chatgpt", "claude", "openai", "разработка", "веб", "web",
    "backend", "frontend", "api", "телеграм", "telegram",
]

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

CLAUDE_MODEL = "claude-sonnet-4-6"

NETWORK_IDLE_TIMEOUT = 15_000
SCROLL_PAUSE = 1.5
PAGE_LOAD_TIMEOUT = 30_000


def load_last_id() -> int:
    if not LAST_ID_FILE.exists():
        return 0
    try:
        data = json.loads(LAST_ID_FILE.read_text(encoding="utf-8"))
        return int(data.get("last_id", 0))
    except Exception:
        return 0


def save_last_id(last_id: int) -> None:
    LAST_ID_FILE.write_text(
        json.dumps({"last_id": last_id, "updated": datetime.now(timezone.utc).isoformat()}, indent=2),
        encoding="utf-8",
    )
