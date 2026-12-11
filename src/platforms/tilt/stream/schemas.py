from datetime import datetime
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
    image_url: str
    started_at: datetime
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
    image_url: str
    country: str
    currency: str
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
    type: str
    title: str
    image_url: str
    currency: str
    start_price: float = Field(ge=0)
    sold_price: float = Field(ge=0)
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
    stream_image_url: str
    stream_viewers: int
    stream_started_at: datetime
    stream_ended_at: datetime | None = None
    stream_description: str | None = None

    seller_id: str
    seller_username: str
    seller_country: str
    seller_currency: str
    seller_category: str | None = None
    seller_rate: float | None = None
    seller_reviews_count: int | None = None
    seller_description: str | None = None
    seller_image_url: str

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
    product_image_url: str
    currency: str
    start_price: float
    sold_price: float
    bids_count: int | None = None
    description: str | None = None
    category: str | None = None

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
            product: EventSchema,
            stream: StreamSchema,
            seller: SellerSchema | None = None,
            scraped_at: datetime | None = None,
    ) -> dict:
        """Build the flat record; ``scraped_at`` defaults to the current time."""
        obj = cls(
            scraped_at=scraped_at or utc_now(),
            event_id=product.id,
            product_id=product.product_id,
            winner_id=product.winner_id,
            sale_type=product.type,
            product_title=product.title,
            product_image_url=product.image_url,
            currency=product.currency,
            start_price=product.start_price,
            sold_price=product.sold_price,
            bids_count=product.bids_count,
            description=product.description,
            category=product.category,
            stream_id=stream.id,
            stream_title=stream.title,
            stream_status=stream.status,
            stream_url=stream.url,
            stream_started_at=stream.started_at,
            stream_ended_at=stream.ended_at,
            seller_id=seller.id if seller else None,
            seller_username=seller.username if seller else None,
        )
        return obj.model_dump(mode="json")
