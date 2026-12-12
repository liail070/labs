"""JSON storage for per-user bot preferences."""

import json
from pathlib import Path
from threading import Lock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SETTINGS_FILE = PROJECT_ROOT / "data" / "user_settings.json"
_LOCK = Lock()
DEFAULTS = {"country": "", "results_per_page": 5}


def get_settings(user_id: int) -> dict:
    """Load settings for a user, returning defaults for a new user."""
    with _LOCK:
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        saved = data.get(str(user_id), {})
        if not isinstance(saved, dict):
            saved = {}
        return {**DEFAULTS, **saved}


def update_setting(user_id: int, key: str, value) -> dict:
    """Update one supported setting and persist it to disk."""
    if key not in DEFAULTS:
        raise ValueError("Неизвестная настройка")
    with _LOCK:
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        saved = data.get(str(user_id), {})
        if not isinstance(saved, dict):
            saved = {}
        current = {**DEFAULTS, **saved}
        current[key] = value
        data[str(user_id)] = current
        SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return current
