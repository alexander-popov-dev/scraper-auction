from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.core.helpers import utc_now


class StreamSchema(BaseModel):
    """A single Tilt room (live or ended).

    Prices are absent here: this is the room itself, not its products.
    """
    model_config = ConfigDict(str_strip_whitespace=True)

    id: str
    url: str
    title: str
    status: str
    started_at: datetime
    image_url: str | None = None
    ended_at: datetime | None = None
    description: str | None = None
    viewers: int = Field(ge=0)


class SellerSchema(BaseModel):
    """The seller hosting a room, flattened from the GraphQL payload.

    ``category`` is a comma-joined list of category names; empty values
    are normalised to ``None``.
    """
    model_config = ConfigDict(str_strip_whitespace=True)

    id: str
    username: str
    country: str
    currency: str
    image_url: str | None = None
    category: str | None = None
    description: str | None = None
    rate: float | None = None
    reviews_count: int | None = None

    @field_validator("description", "category", mode="before")
    @classmethod
    def empty_category_to_none(cls, value: str | None) -> str | None:
        """Treat an empty/blank category as missing."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class EventSchema(BaseModel):
    """A sold product inside a room.

    Attributes:
        id: Auction/sale event the product belongs to.
        product_id: Catalog identifier of the product.
        winner_id: User who won the auction (or bought the item).
        type: Sale kind, e.g. ``AUCTION``.
        start_price/sold_price: Prices in the room currency, already
            converted from minor units (cents).
        bids_count: Number of bids placed.
    """
    model_config = ConfigDict(str_strip_whitespace=True)

    id: str
    product_id: str
    winner_id: str | None = None
    winner_name: str | None = None
    type: str
    title: str
    currency: str
    brand: str | None = None
    size: str | None = None
    image_url: str | None = None
    start_price: Decimal = Field(ge=0)
    sold_price: Decimal = Field(ge=0)
    sold_at: datetime
    bids_count: int | None = Field(default=None, ge=0)
    description: str | None = None
    category: str | None = None

    @field_validator("description", "category", mode="before")
    @classmethod
    def empty_str_to_none(cls, value: str | None) -> str | None:
        """Treat an empty/blank description or category as missing."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class RunErrorSchema(BaseModel):
    """A single room (or item inside a room) that failed to parse.

    Attributes:
        stream_id: Room the failure belongs to; ``None`` when the id
            itself could not be read.
        stage: Which step broke — ``seller``, ``stream`` or ``event``.
        error: Formatted exception chain (from ``format_failure``).
        raw_data: Raw payload of the failed unit, kept for debugging
            and re-parsing; lives only in logs, never in the dataset.
    """
    stream_id: str | None = None
    stage: Literal["seller", "stream", "event", "db"]
    error: str
    raw_data: dict


class ParseResult[T: BaseModel](BaseModel):
    """Outcome of one parse run: what parsed and what did not.

    Attributes:
        items: Successfully parsed units.
        errors: Units that failed, each carrying its raw payload.
    """
    items: list[T]
    errors: list[RunErrorSchema]


class LiveStreamSchema(BaseModel):
    """A live room together with its seller."""

    stream: StreamSchema
    seller: SellerSchema


class StreamEventsSchema(BaseModel):
    """A room together with its seller and the products sold in it."""

    stream: StreamSchema
    seller: SellerSchema
    events: list[EventSchema]


class LiveStreamOutputSchema(BaseModel):
    """Flat ``live_stream`` record produced for downstream consumers.

    All nested objects are flattened into prefixed fields (``stream_*``,
    ``seller_*``) so a row can be written to a table or a file without
    further nesting; ``record_type`` tells consumers which shape it is.
    """

    record_type: Literal["live_stream"] = "live_stream"
    scraped_at: datetime = Field(default_factory=utc_now)

    stream_id: str
    stream_url: str
    stream_title: str
    stream_status: str
    stream_viewers: int
    stream_started_at: datetime
    stream_ended_at: datetime | None = None
    stream_description: str | None = None
    stream_image_url: str | None = None

    seller_id: str
    seller_username: str
    seller_country: str
    seller_currency: str
    seller_category: str | None = None
    seller_rate: float | None = None
    seller_reviews_count: int | None = None
    seller_description: str | None = None
    seller_image_url: str | None = None

    @classmethod
    def to_flat_dict(
            cls,
            stream: StreamSchema,
            seller: SellerSchema,
            scraped_at: datetime | None = None,
    ) -> dict:
        """Build the flat record; ``scraped_at`` defaults to the current time."""
        obj = cls(
            scraped_at=scraped_at or utc_now(),
            stream_id=stream.id,
            stream_url=stream.url,
            stream_title=stream.title,
            stream_description=stream.description,
            stream_status=stream.status,
            stream_image_url=stream.image_url,
            stream_viewers=stream.viewers,
            stream_started_at=stream.started_at,
            stream_ended_at=stream.ended_at,
            seller_id=seller.id,
            seller_username=seller.username,
            seller_description=seller.description,
            seller_country=seller.country,
            seller_currency=seller.currency,
            seller_category=seller.category,
            seller_rate=seller.rate,
            seller_reviews_count=seller.reviews_count,
            seller_image_url=seller.image_url,
        )
        return obj.model_dump(mode="json")


class SoldItemOutputSchema(BaseModel):
    """Flat ``sold_item`` record: one product sold inside a room.

    Same flattening convention as :class:`LiveStreamOutputSchema`;
    seller fields are optional because not every sale carries them.
    """

    record_type: Literal["sold_item"] = "sold_item"
    scraped_at: datetime = Field(default_factory=utc_now)

    event_id: str
    product_id: str
    winner_id: str | None = None
    sale_type: str
    product_title: str
    currency: str
    start_price: float
    sold_price: float
    bids_count: int | None = None
    description: str | None = None
    category: str | None = None
    product_image_url: str | None = None

    stream_id: str
    stream_title: str
    stream_status: str
    stream_url: str
    stream_started_at: datetime
    stream_ended_at: datetime | None = None
    seller_id: str | None = None
    seller_username: str | None = None

    @classmethod
    def to_flat_dict(
            cls,
            event: EventSchema,
            stream: StreamSchema,
            seller: SellerSchema | None = None,
            scraped_at: datetime | None = None,
    ) -> dict:
        """Build the flat record; ``scraped_at`` defaults to the current time."""
        obj = cls(
            event_id=event.id,
            product_id=event.product_id,
            winner_id=event.winner_id,
            sale_type=event.type,
            product_title=event.title,
            product_image_url=event.image_url,
            currency=event.currency,
            start_price=float(event.start_price),
            sold_price=float(event.sold_price),
            bids_count=event.bids_count,
            description=event.description,
            category=event.category,
            stream_id=stream.id,
            stream_title=stream.title,
            stream_status=stream.status,
            stream_url=stream.url,
            stream_started_at=stream.started_at,
            stream_ended_at=stream.ended_at,
            seller_id=seller.id if seller else None,
            seller_username=seller.username if seller else None,
            scraped_at=scraped_at or utc_now(),
        )
        return obj.model_dump(mode="json")
