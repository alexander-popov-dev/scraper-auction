from abc import ABC
from typing import Any

from pydantic import BaseModel
from redis.asyncio import Redis
from redis.typing import KeyT, EncodableT, ExpiryT

from src.core.logging.mixin import LoggedMixin


class BaseRedisRepository(LoggedMixin, ABC):
    """Thin async wrapper around a Redis client.

    Stores plain values and Pydantic models (serialised as JSON) under
    string keys; subclasses add their own key prefix and semantics.
    """

    def __init__(self, client: Redis):
        self._client = client

    async def get(self, name: KeyT) -> str | bytes | None:
        """Return the raw value stored under ``name``, if any."""
        return await self._client.get(name=name)

    async def save(self, name: KeyT, value: EncodableT, ex: ExpiryT | str | None = None) -> None:
        """Store ``value``, optionally expiring it after ``ex`` seconds."""
        await self._client.set(name=name, value=value, ex=ex)

    async def delete(self, *names: KeyT) -> None:
        """Delete every key in ``names`` (missing keys are ignored)."""
        await self._client.delete(*names)

    async def get_model[T: BaseModel](self, name: KeyT, schema: type[T]) -> T | None:
        """Deserialise the JSON stored under ``name`` into ``schema``."""
        raw = await self.get(name)
        return schema.model_validate_json(raw) if raw else None

    async def save_model(self, name: KeyT, model: BaseModel, ex: ExpiryT | None = None) -> None:
        """Serialise ``model`` as JSON and store it under ``name``."""
        await self.save(name, model.model_dump_json(), ex=ex)