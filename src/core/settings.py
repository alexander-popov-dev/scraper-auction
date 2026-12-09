from functools import cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseProjectSettings(BaseSettings):
    """Root settings class shared by the whole project.

    Values are resolved from the environment (``.env`` first, then
    ``.env.local``), so every subclass (Redis, PostgreSQL, per-platform
    settings) inherits the common debug/log/Telegram/browser options
    instead of redeclaring them. Unknown variables are ignored.
    """

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Debug
    debug: bool = Field(alias="DEBUG")
    debug_path: Path = Field(alias="DEBUG_PATH")
    # Logs
    log_level: str = Field(alias="LOG_LEVEL")
    log_json: bool = Field(alias="LOG_JSON")

    # Telegram
    telegram_base_url: str = "https://api.telegram.org"
    telegram_bot_token: SecretStr
    telegram_chat_id: SecretStr
    telegram_thread_id: SecretStr

    # Web driver
    chrome_profile_path: str
    @property
    def screenshot_path(self) -> Path:
        """Directory where login-failure screenshots are written."""
        return self.debug_path / "screenshots"


@cache
def get_settings() -> BaseProjectSettings:
    """Return the process-wide settings singleton (the env is read once)."""
    return BaseProjectSettings()
