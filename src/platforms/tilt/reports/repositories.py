from src.platforms.base.reports.repository import StreamReportRepository
from src.platforms.tilt.scrapers.models import StreamModel, EventModel


class TiltReportRepository(StreamReportRepository[StreamModel]):
    """Daily aggregates of Tilt's streams and sold items."""

    model = StreamModel
    event_model = EventModel
    platform_name = "tilt"