from typing import AsyncIterator

from dishka import Provider, provide, Scope
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging.mixin import LoggedMixin
from src.database.postgres.engine import DatabaseEngine
from src.database.postgres.settings import DatabaseSettings, get_database_settings


class PostgresProvider(LoggedMixin, Provider):
    """Expose database settings, the engine and a per-request session."""

    @provide(scope=Scope.APP)
    async def get_settings(self) -> DatabaseSettings:
        """Build the cached database settings singleton."""
        return get_database_settings()

    @provide(scope=Scope.APP)
    async def get_database(self, settings: DatabaseSettings) -> AsyncIterator[DatabaseEngine]:
        """Open the engine for the app and dispose it when the app closes."""
        db = DatabaseEngine(settings=settings)
        try:
            yield db
        finally:
            await db.close()

    @provide(scope=Scope.REQUEST)
    async def get_session(self, db: DatabaseEngine) -> AsyncIterator[AsyncSession]:
        """Yield one session per request: commit on success, roll back on error."""
        async with db.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
