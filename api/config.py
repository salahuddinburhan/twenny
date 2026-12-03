from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

import twenty.settings  # noqa: F401  (loads the developer's .env into the environment, as the engine always has)
from api import userconfig

ROOT = Path(__file__).resolve().parents[1]
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me"

# environment / .env first, then the player's settings.json (see api/userconfig.py)
userconfig.bootstrap()


class Settings(BaseSettings):
    """One loader for everyone: environment variables (and .env) win, then settings.json.

    With no DATABASE_URL the game uses an embedded SQLite file in the player's data folder,
    which is what the installed game does. Developers may point DATABASE_URL at PostgreSQL.
    """

    # No env_file here: `twenty.settings` already loads the developer's .env into the environment
    # (without overriding real variables), so this reads one source of truth: os.environ.
    model_config = SettingsConfigDict(extra="ignore", env_ignore_empty=True)  # empty lines in .env mean "use the default"

    database_url: str = ""
    checkpoint_db_url: str = ""

    jwt_secret: str = DEV_JWT_SECRET
    frontend_url: str = "http://localhost:3001"
    cookie_secure: bool = False
    # Host names the server answers to (the game only runs on this computer).
    allowed_hosts: str = "localhost,127.0.0.1"

    openai_api_key: str = ""
    openai_model: str = ""

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    timezone: str = "Asia/Kuala_Lumpur"

    @property
    def db_url(self) -> str:
        return self.database_url or f"sqlite:///{(userconfig.data_dir() / 'twenny.db').as_posix()}"

    @property
    def checkpoint_url(self) -> str:
        """Where LangGraph keeps game state. Follows the main database unless set."""
        if self.checkpoint_db_url:
            return self.checkpoint_db_url
        url = self.db_url
        if url.startswith("postgresql"):
            return url.replace("postgresql+psycopg://", "postgresql://")
        return f"sqlite:///{(userconfig.data_dir() / 'twenny-games.db').as_posix()}"

    @property
    def is_sqlite(self) -> bool:
        return self.db_url.startswith("sqlite")

    @property
    def hosts(self) -> list[str]:
        return [h.strip().lower() for h in self.allowed_hosts.split(",") if h.strip()]

    @property
    def key_ready(self) -> bool:
        return bool(self.openai_api_key.strip())

    @property
    def model(self) -> str:
        return self.openai_model.strip() or userconfig.DEFAULT_MODEL

    @property
    def smtp_ready(self) -> bool:
        return bool(self.smtp_user and self.smtp_password)


@lru_cache
def get_settings() -> Settings:
    return Settings()
