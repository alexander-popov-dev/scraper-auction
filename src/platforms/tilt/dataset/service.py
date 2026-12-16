from loguru import logger

from src.core.logging.errors import log_failure, format_failure
from src.core.telegram.manager import TelegramManager
from src.platforms.tilt.scrapers.repositories import SellerRepository, StreamRepository, EventRepository, \
    ErrorRepository
from src.platforms.tilt.scrapers.service import TiltStreamCoreService


class TiltStreamDatasetService:
    """Persist Tilt stream data in Postgres for later analysis.

    Wraps ``TiltStreamCoreService``: saves parsed rooms/products through
    the repositories, records parse failures in ``tilt_error`` and sends
    a single Telegram digest per run. Token renewal stays in
    ``BaseAuthService``.
    """

    PLATFORM = "Tilt"

    def __init__(
            self,
            seller_repo: SellerRepository,
            stream_repo: StreamRepository,
            event_repo: EventRepository,
            error_repo: ErrorRepository,
            tilt_stream_core_service: TiltStreamCoreService,
            notificator: TelegramManager
    ) -> None:
        self._seller_repo = seller_repo
        self._stream_repo = stream_repo
        self._event_repo = event_repo
        self._error_repo = error_repo
        self._tilt_stream_core_service = tilt_stream_core_service
        self._notificator = notificator

    async def get_live_and_ended_streams(self) -> None:
        """Fetch live and ended rooms with their sales in one run."""
        try:
            parsed_streams = await self._tilt_stream_core_service.get_live_streams_with_events()
            print(parsed_streams)

        except Exception as e:
            msg = "Retrieving live streams failed with exception"
            log_failure(logger=logger, message=msg, exc=e)
            await self._notificator.send_error(platform=self.PLATFORM, message=format_failure(msg, e, limit=3500))



    async def _get_stream_events(self, stream_ids: list[str]) -> None:
        """Fetch the sold products of the given rooms.

        Args:
            stream_ids: Room id (or list of ids) passed to the GraphQL query.
        """
        parsed_events = await self._tilt_stream_core_service.get_stream_events(stream_ids=stream_ids)
