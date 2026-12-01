from typing import AsyncIterable

from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from src.database.redis.settings import RedisSettings, get_redis_settings


class BaseRedisProvider(Provider):
    @provide(scope=Scope.APP)
    def get_settings(self) -> RedisSettings:
        return get_redis_settings()


class RedisBrokerDBProvider(BaseRedisProvider):
    component = "broker"

    @provide(scope=Scope.APP)
    async def get_broker_db(self, settings: RedisSettings) -> AsyncIterable[Redis]:
        client = Redis.from_url(url=settings.broker_url, decode_responses=True)
        yield client
        await client.aclose()


class RedisAuthDBProvider(BaseRedisProvider):
    component = "auth"

    @provide(scope=Scope.APP)
    async def get_auth_db(self, settings: RedisSettings) -> AsyncIterable[Redis]:
        client = Redis.from_url(url=settings.auth_url, decode_responses=True)
        yield client
        await client.aclose()

