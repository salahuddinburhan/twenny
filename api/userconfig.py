"""The player's own settings file and data folder (installed game), shared by developers' runs.

One settings loader for everyone. Setting names are the same as in `.env.example`.
Order of precedence when the app starts:
  1. real environment variables (and the developer's `.env`, which `twenty.settings` loads into the environment)
  2. `settings.json` in the player's data folder (written by the first-run pop-up)

Data folder (outside the install folder, kept when the game is updated):
  Windows  %APPDATA%\\Twenny
  macOS    ~/Library/Application Support/Twenny
  Linux    ~/.config/twenny
`TWENNY_DATA_DIR` overrides it (tests, portable copies).

The file holds the player's OpenAI key and email app password, so:
- it is created with owner-only permissions (0600; on Windows %APPDATA% is already per-user),
- it is never logged and never sent back to the browser (only a masked hint),
- nothing outside this module writes it.
"""
from __future__ import annotations

import json
import logging
import os
import secrets
import sys
import threading
from pathlib import Path

APP_NAME = "Twenny"
log = logging.getLogger("uvicorn.error")

# Keys the settings file may hold. Anything else in the file is ignored.
FILE_KEYS = (
    "OPENAI_API_KEY",
    "OPENAI_MODEL",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USER",
    "SMTP_PASSWORD",
    "SMTP_FROM",
    "JWT_SECRET",
)
DEFAULT_MODEL = "gpt-6-luna"  # the model measured in submission/cost_report.md

_lock = threading.Lock()
# Keys that came from the real environment / .env when the app started (these win over the file).
_from_env: set[str] = set()


def data_dir() -> Path:
    override = os.environ.get("TWENNY_DATA_DIR", "").strip()
    if override:
        path = Path(override).expanduser()
    elif sys.platform == "win32":
        path = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        path = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / APP_NAME.lower()
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def settings_path() -> Path:
    return data_dir() / "settings.json"


def read_file() -> dict[str, str]:
    path = settings_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        log.warning("The settings file could not be read; starting with empty settings.")
        return {}
    return {k: str(v) for k, v in raw.items() if k in FILE_KEYS and v is not None}


def write_file(values: dict[str, str]) -> None:
    """Replace the settings file atomically, owner-only permissions."""
    clean = {k: v for k, v in values.items() if k in FILE_KEYS and v not in (None, "")}
    path = settings_path()
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(clean, f, indent=2)
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def bootstrap() -> None:
    """Call once at start-up, before settings are read.

    Remembers which keys the real environment set, fills the rest from settings.json, and
    makes sure an installed game has its own random JWT secret.
    """
    with _lock:
        _from_env.clear()
        _from_env.update(k for k in FILE_KEYS if os.environ.get(k, "").strip())
        stored = read_file()
        if "JWT_SECRET" not in _from_env and not stored.get("JWT_SECRET"):
            stored["JWT_SECRET"] = secrets.token_urlsafe(48)
            write_file(stored)
        for key, value in stored.items():
            if key not in _from_env:
                os.environ[key] = value
        if not os.environ.get("OPENAI_MODEL", "").strip():
            os.environ["OPENAI_MODEL"] = DEFAULT_MODEL  # the engine needs a model name


def save(updates: dict[str, str | None]) -> None:
    """Merge `updates` into settings.json and apply them to this process.

    A value of "" or None removes the key. Values saved here also replace what the environment
    set for the rest of this run (the player asked for the change), but on the next start a
    developer's real environment / .env still wins.
    """
    with _lock:
        stored = read_file()
        for key, value in updates.items():
            if key not in FILE_KEYS:
                continue
            if value in (None, ""):
                stored.pop(key, None)
                os.environ.pop(key, None)
            else:
                stored[key] = str(value)
                os.environ[key] = str(value)
        write_file(stored)
        os.environ.setdefault("OPENAI_MODEL", DEFAULT_MODEL)
    refresh_caches()


def source_of(key: str) -> str:
    """'env' when a developer's environment set it at start-up, 'file' when settings.json did, else 'none'."""
    if key in _from_env:
        return "env"
    return "file" if read_file().get(key) else "none"


def refresh_caches() -> None:
    """Make new settings take effect without a restart."""
    from api.config import get_settings

    get_settings.cache_clear()
    try:
        import twenty.llm

        twenty.llm.get_llm.cache_clear()  # the engine caches its ChatOpenAI client
    except Exception:  # pragma: no cover
        pass


def mask(secret: str | None) -> str | None:
    if not secret:
        return None
    return "•" * 8 + secret[-4:]
