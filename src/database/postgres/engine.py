from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.database.postgres.settings import DatabaseSettings


class DatabaseEngine:
    """Async SQLAlchemy engine and session factory built from settings."""

    def __init__(self, settings: DatabaseSettings) -> None:
        """Create the engine (echo follows ``settings.debug``) and the session factory."""
        self.engine = create_async_engine(url=settings.url, echo=settings.debug)
        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def close(self) -> None:
        """Dispose the engine's connection pool."""
        await self.engine.dispose()
