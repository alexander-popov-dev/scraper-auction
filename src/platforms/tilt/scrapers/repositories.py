from collections.abc import Sequence
from typing import Mapping, Any

from sqlalchemy import select

from src.database.postgres.base.repository import BaseRepository
from src.platforms.base.stream.repository import BaseStreamRepository
from src.platforms.tilt.scrapers.models import SellerModel, StreamModel, EventModel, ErrorModel


class SellerRepository(BaseRepository[SellerModel]):
    """Sellers: identity fields follow the platform, optional ones are never blanked."""

    model = SellerModel
    overwrite_columns = ("username", "country", "currency")
    keep_columns = ("image_url", "category", "description", "rate", "reviews_count")


class StreamRepository(BaseStreamRepository[StreamModel]):
    """Rooms: the latest state wins, the viewers peak only grows.

        Rows from a live run carry ``finalize_attempts`` (reset to zero); rows
        from a final fetch leave it out.
        """
    model = StreamModel
    overwrite_columns = (
        "url", "title", "status", "started_at", "ended_at", "viewers", "seller_id", "finalize_attempts",
    )
    keep_columns = ("image_url", "description")
    greatest_columns = ("viewers_peak",)


class EventRepository(BaseRepository[EventModel]):
    """Sold products: written once, never touched again.

    Keeping the first observation also pins the price of every unit as it
    was when first seen, so a later flash sale cannot rewrite it.
    """

    model = EventModel
    insert_only = True


class ErrorRepository(BaseRepository[ErrorModel]):
    """Failures, one row per ``fingerprint``; a repeat bumps ``occurrences`` and ``updated_at``."""

    model = ErrorModel
    conflict_columns = ("fingerprint",)
    increment_columns = ("occurrences",)

    async def add_many(self, rows: Sequence[Mapping[str, Any]]) -> int:
        """Store the failures and return how many fingerprints are new."""
        if not rows:
            return 0
        fingerprints = {row["fingerprint"] for row in rows}
        stmt = select(ErrorModel.fingerprint).where(ErrorModel.fingerprint.in_(fingerprints))
        known = set((await self.session.execute(stmt)).scalars().all())
        await self.upsert_many(rows)
        return len(fingerprints - known)

