from abc import ABC
from typing import Any

from redis.asyncio import Redis
from redis.typing import KeyT, EncodableT, ExpiryT

from src.core.logging.mixin import LoggedMixin


class BaseRepository(LoggedMixin, ABC):

    def __init__(self, client: Redis):
        self._client = client

    async def get(self, name: KeyT) -> Any | None:
        return await self._client.get(name=name)

    async def save(self, name: KeyT, value: EncodableT, ex: ExpiryT | str | None = None) -> None:
        await self._client.set(name=name, value=value, ex=ex)

    async def delete(self, *names: KeyT) -> None:
        await self._client.delete(*names)
