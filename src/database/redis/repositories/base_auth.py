from src.database.redis.repositories.base import BaseRepository
from src.platforms.exceptions import PlatformPrefixException


class BaseAuthRepository(BaseRepository):
    __prefix__: str

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        prefix = getattr(cls, "__prefix__", None)
        if not prefix or not isinstance(prefix, str):
            raise PlatformPrefixException(
                f"{cls.__name__} must define a non-empty '__prefix__' class attribute"
            )

    def _key(self, suffix: str) -> str:
        return f"{self.__prefix__}:{suffix}"

    async def get_access_token(self) -> str | None:
        return await self.get(name=self._key("access_token"))

    async def save_access_token(self, access_token: str, expires_in: int | None = None) -> None:
        await self.save(name=self._key("access_token"), value=access_token, ex=expires_in)

    async def get_refresh_token(self) -> str | None:
        return await self.get(name=self._key("refresh_token"))

    async def save_refresh_token(self, refresh_token: str, expires_in: int | None = None) -> None:
        await self.save(name=self._key("refresh_token"), value=refresh_token, ex=expires_in)
