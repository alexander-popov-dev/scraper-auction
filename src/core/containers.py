"""Base providers shared by every entrypoint container."""

from dishka import Provider

from src.core.di import CurlCffiClientProvider, BaseSettingsProvider
from src.core.telegram.di import TelegramClientProvider, TelegramProvider
from src.database.redis.di import RedisAuthDBProvider


def get_base_providers() -> list[type[Provider]]:
    """Return the provider classes common to all entrypoints.

    Order matters only for readability: settings first (everything may
    depend on them), then infrastructure (Redis, clients, notifications).
    Entrypoint-specific providers are added by ``get_container``.
    """
    return [
        BaseSettingsProvider,
        CurlCffiClientProvider,
        TelegramClientProvider,
        TelegramProvider,
    ]
