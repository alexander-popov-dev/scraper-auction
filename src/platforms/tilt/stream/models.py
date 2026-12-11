from datetime import datetime

from sqlalchemy import String, Float, Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.postgres.base import Base


class SellerModel(Base):
    __tablename__ = "tilt_seller"

    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String)
    image_url: Mapped[str] = mapped_column(String)
    country: Mapped[str] = mapped_column(String)
    currency: Mapped[str] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(String)
    rate: Mapped[float| int | None] = mapped_column(Float)
    reviews_count: Mapped[int | None] = mapped_column(Integer)

    streams: Mapped[list["StreamModel"]] = relationship(
        back_populates="seller",
        cascade="all, delete, delete-orphan",
        passive_deletes=True
    )
    products: Mapped[list["ProductModel"]] = relationship(
        back_populates="seller",
        cascade="all, delete, delete-orphan",
        passive_deletes=True
    )

class StreamModel(Base):
    __tablename__ = "tilt_stream"

    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    url: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    image_url: Mapped[str] = mapped_column(String)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    description: Mapped[str | None] = mapped_column(String)
    seller_id: Mapped[str] = mapped_column(
        String,
        ForeignKey("tilt_seller.id", ondelete="CASCADE"),
        index=True
    )

    seller: Mapped["SellerModel"] = relationship(back_populates="streams")
    products: Mapped[list["ProductModel"]] = relationship(
        back_populates="stream",
        cascade="all, delete, delete-orphan",
        passive_deletes=True
    )

class ProductModel(Base):
    __tablename__ = "tilt_product"

    event_id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    product_id: Mapped[str] = mapped_column(String)
    winner_id: Mapped[str | None] = mapped_column(String)
    type: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    image_url: Mapped[str] = mapped_column(String)
    currency: Mapped[str] = mapped_column(String)
    start_price: Mapped[float| int] = mapped_column(Float)
    sold_price: Mapped[float| int] = mapped_column(Float)
    bids_count: Mapped[ int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(String)
    category: Mapped[str | None] = mapped_column(String)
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

    seller: Mapped["SellerModel"] = relationship(back_populates="products")
    stream: Mapped["StreamModel"] = relationship(back_populates="products")
