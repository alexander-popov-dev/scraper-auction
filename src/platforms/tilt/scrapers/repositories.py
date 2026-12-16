from src.platforms.base.stream.repository import BaseStreamRepository
from src.platforms.tilt.scrapers.models import SellerModel, StreamModel, EventModel, ErrorModel


class SellerRepository(BaseStreamRepository[SellerModel]):
    model = SellerModel


class StreamRepository(BaseStreamRepository[StreamModel]):
    model = StreamModel


class EventRepository(BaseStreamRepository[EventModel]):
    model = EventModel


class ErrorRepository(BaseStreamRepository[ErrorModel]):
    model = ErrorModel
