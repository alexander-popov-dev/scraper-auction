from src.database.postgres.base_model import Base
from src.database.postgres.base_repository import BaseRepository


class BaseStreamRepository[T: Base](BaseRepository[T]):
    """Base repository for Tilt stream tables (seller/stream/event/error)."""

    pass