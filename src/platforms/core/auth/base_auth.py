import json

from redis.asyncio.lock import Lock

from src.database.redis.repositories.base import BaseRedisRepository
from src.platforms.core.auth.schemas import RefreshTokenSchema, AccessTokenSchema
from src.platforms.exceptions import PlatformPrefixException


class BaseAuthRepository(BaseRedisRepository):
    """Platform-agnostic storage for tokens and browser storage state.

    Keys are namespaced by the subclass' ``__prefix__`` (e.g. ``tilt``),
    so several platforms can share one Redis database without collisions.
    """

    __prefix__: str

    def __init_subclass__(cls, **kwargs) -> None:
        """Reject subclasses that forget to declare ``__prefix__``."""
        super().__init_subclass__(**kwargs)
        prefix = getattr(cls, "__prefix__", None)
        if not prefix or not isinstance(prefix, str):
            raise PlatformPrefixException(
                f"{cls.__name__} must define a non-empty '__prefix__' class attribute"
            )

    def _key(self, suffix: str) -> str:
        """Build a namespaced key, e.g. ``tilt:access_token``."""
        return f"{self.__prefix__}:{suffix}"

    # ---Get---
    async def get_access_token(self) -> AccessTokenSchema | None:
        """Return the stored access token, or ``None`` if absent/expired."""
        return await self.get_model(name=self._key("access_token"), schema=AccessTokenSchema)

    async def get_refresh_token(self) -> RefreshTokenSchema | None:
        """Return the stored refresh token, or ``None`` if there is none."""
        return await self.get_model(name=self._key("refresh_token"), schema=RefreshTokenSchema)

    async def get_storage_state(self) -> dict | None:
        """Return the saved browser storage state (cookies, local storage)."""
        raw = await self.get(name=self._key("storage_state"))
        return json.loads(raw) if raw else None

    # ---Save---
    async def save_access_token(self, access_token: AccessTokenSchema, ttl: int | None = None) -> None:
        """Persist the access token, expiring it after ``ttl`` seconds."""
        await self.save_model(name=self._key("access_token"), model=access_token, ex=ttl)

    async def save_refresh_token(self, refresh_token: RefreshTokenSchema, ttl: int | None = None) -> None:
        """Persist the refresh token (no TTL by default: it lives forever)."""
        await self.save_model(name=self._key("refresh_token"), model=refresh_token, ex=ttl)

    async def save_storage_state(self, storage_state: dict) -> None:
        """Persist the browser storage state as a JSON document."""
        await self.save(name=self._key("storage_state"), value=json.dumps(storage_state))

    # ---Delete---
    async def delete_refresh_token(self) -> None:
        """Drop the refresh token, forcing a fresh login on next renewal."""
        await self.delete(self._key("refresh_token"))

    # ---Lock---
    def renew_lock(self, timeout: float = 300) -> Lock:
        """Return the lock that serialises token renewal across workers.

        Args:
            timeout: Both the lock lifetime and the maximum wait for it,
                so a crashed holder cannot block renewal forever.
        """
        return self._client.lock(self._key("renew_lock"), timeout=timeout, blocking_timeout=timeout)
