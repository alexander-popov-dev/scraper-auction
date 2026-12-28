from datetime import datetime
from decimal import Decimal

from sqlalchemy import String, Float, Integer, DateTime, ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.postgres.base.model import Base
from src.platforms.base.stream.mixin import StreamFinalizationMixin


class SellerModel(Base):
    """A Tilt seller (host of rooms), row of ``tilt_seller``."""

    __tablename__ = "tilt_seller"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    username: Mapped[str] = mapped_column(String)
    country: Mapped[str] = mapped_column(String)
    currency: Mapped[str] = mapped_column(String)
    image_url: Mapped[str | None] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(String)
    rate: Mapped[float| int | None] = mapped_column(Float)
    reviews_count: Mapped[int | None] = mapped_column(Integer)

    streams: Mapped[list["StreamModel"]] = relationship(
        back_populates="seller",
        cascade="all, delete, delete-orphan",
        passive_deletes=True
    )
    events: Mapped[list["EventModel"]] = relationship(
        back_populates="seller",
        cascade="all, delete, delete-orphan",
        passive_deletes=True
    )

class StreamModel(StreamFinalizationMixin, Base):
    """A Tilt room (live or ended), row of ``tilt_stream``.

    ``viewers_peak`` only grows: upserts keep the maximum of the stored
    peak and the newly scraped viewer count.
    """

    __tablename__ = "tilt_stream"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    url: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    image_url: Mapped[str | None] = mapped_column(String)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    description: Mapped[str | None] = mapped_column(String)
    viewers: Mapped[int] = mapped_column(Integer)
    viewers_peak: Mapped[int] = mapped_column(Integer)
    seller_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("tilt_seller.id", ondelete="CASCADE"),
        index=True
    )

    seller: Mapped["SellerModel"] = relationship(back_populates="streams")
    events: Mapped[list["EventModel"]] = relationship(
        back_populates="stream",
        cascade="all, delete, delete-orphan",
        passive_deletes=True
    )

class EventModel(Base):
    """A product sold inside a room, row of ``tilt_event``."""

    __tablename__ = "tilt_event"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    product_id: Mapped[str] = mapped_column(String)
    winner_id: Mapped[str | None] = mapped_column(String)
    type: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    currency: Mapped[str] = mapped_column(String)
    start_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    sold_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    sold_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    image_url: Mapped[str | None] = mapped_column(String)
    bids_count: Mapped[ int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    brand: Mapped[str | None] = mapped_column(String)
    size: Mapped[str | None] = mapped_column(String)
    seller_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("tilt_seller.id", ondelete="CASCADE"),
        index=True
    )
    stream_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("tilt_stream.id", ondelete="CASCADE"),
        index=True
    )

    seller: Mapped["SellerModel"] = relationship(back_populates="events")
    stream: Mapped["StreamModel"] = relationship(back_populates="events")


class ErrorModel(Base):
    """A parse failure recorded for one run, row of ``tilt_error``.

    ``raw_data`` keeps the raw payload for debugging and re-parsing; it
    never reaches the dataset tables.
    """

    __tablename__ = "tilt_error"

    fingerprint: Mapped[str] = mapped_column(String, unique=True)
    stream_id: Mapped[str | None] = mapped_column(String)
    stage: Mapped[str] = mapped_column(String)
    error: Mapped[str] = mapped_column(String)
    raw_data: Mapped[dict] = mapped_column(JSONB)
    occurrences: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
