"""Application container: assembles every provider into one dishka container."""

from dishka import make_async_container

from src.core.di import ClientProvider, TelegramProvider, BaseSettingsProvider
from src.database.postgres.di import PostgresProvider
from src.database.redis.di import RedisBrokerDBProvider, RedisAuthDBProvider
from src.platforms.tilt.auth.di import TiltAuthProvider
from src.platforms.tilt.di import TiltProvider
from src.platforms.tilt.stream.di import TiltStreamProvider


def get_container():
    """Build a fresh async container.

    Order matters only for readability: settings first (everything may
    depend on them), then infrastructure (Redis, clients, notifications),
    then platform providers that wire services on top of them.
    """
    providers = [
        BaseSettingsProvider(),
        PostgresProvider(),
        RedisBrokerDBProvider(),
        RedisAuthDBProvider(),
        ClientProvider(),
        TelegramProvider(),
        TiltAuthProvider(),
        TiltStreamProvider(),
        TiltProvider()
    ]
    return make_async_container(*providers)