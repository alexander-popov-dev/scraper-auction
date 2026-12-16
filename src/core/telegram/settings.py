from functools import cache

from pydantic import SecretStr

from src.settings import BaseProjectSettings


class TelegramSettings(BaseProjectSettings):

    telegram_base_url: str = "https://api.telegram.org"
    telegram_bot_token: SecretStr
    telegram_chat_id: SecretStr
    telegram_thread_id: SecretStr


@cache
def get_telegram_settings() -> TelegramSettings:
    """Return the process-wide settings singleton (the env is read once)."""
    return TelegramSettings()
