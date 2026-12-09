from functools import cache

from pydantic import Field

from src.core.settings import BaseProjectSettings


class RedisSettings(BaseProjectSettings):
    """Redis connection settings.

    A single Redis instance hosts several logical databases (indexes 0–15).
    Each application role is pinned to a fixed index so keyspaces between
    cache, bots FSM and future roles never collide.
    """

    redis_host: str = Field(alias="REDIS_HOST")
    redis_pass: str = Field(alias="REDIS_PASS")
    redis_port: str = Field(alias="REDIS_PORT")
    redis_db_broker: int = Field(alias="REDIS_DB_BROKER")
    redis_db_auth: int = Field(alias="REDIS_DB_AUTH")


    def _url(self, db: int) -> str:
        """Build a Redis URL for the given logical database index.

        Private helper. Callers should use the semantic properties below
        so the DB index is never chosen ad-hoc at the call site.
        """
        return f"redis://:{self.redis_pass}@{self.redis_host}:{self.redis_port}/{db}"

    @property
    def broker_url(self) -> str:
        """URL of the broker database (used for healthcheck pings)."""
        return self._url(db=self.redis_db_broker)

    @property
    def auth_url(self) -> str:
        """URL of the auth database (tokens and storage state)."""
        return self._url(db=self.redis_db_auth)


# noinspection PyArgumentList
@cache
def get_redis_settings() -> RedisSettings:
    """Return the singleton RedisSettings instance."""
    return RedisSettings()  # pyright: ignore[reportCallIssue]
