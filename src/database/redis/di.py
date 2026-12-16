"""Providers that expose one Redis connection per logical database."""

from typing import AsyncIterable

from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from src.database.redis.settings import RedisSettings, get_redis_settings


class BaseRedisProvider(Provider):
    """Common provider exposing the shared Redis settings."""

    @provide(scope=Scope.APP)
    def get_settings(self) -> RedisSettings:
        """Build the cached Redis settings singleton."""
        return get_redis_settings()


class RedisBrokerDBProvider(BaseRedisProvider):
    """Expose the Redis instance used by the future message broker."""

    component = "broker"

    @provide(scope=Scope.APP)
    async def get_broker_db(self, settings: RedisSettings) -> AsyncIterable[Redis]:
        """Open the broker connection and close it when the app shuts down."""
        client = Redis.from_url(url=settings.broker_url.get_secret_value(), decode_responses=True)
        yield client
        await client.aclose()


class RedisAuthDBProvider(BaseRedisProvider):
    """Expose the Redis instance that stores tokens and storage state."""

    component = "auth"

    @provide(scope=Scope.APP)
    async def get_auth_db(self, settings: RedisSettings) -> AsyncIterable[Redis]:
        """Open the auth connection and close it when the app shuts down."""
        client = Redis.from_url(url=settings.auth_url.get_secret_value(), decode_responses=True)
        yield client
        await client.aclose()

