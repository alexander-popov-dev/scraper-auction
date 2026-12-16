from functools import cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseProjectSettings(BaseSettings):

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
