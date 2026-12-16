from loguru import logger

from src.core.logging.errors import log_failure, format_failure
from src.core.telegram.manager import TelegramManager
from src.platforms.tilt.scrapers.schemas import SoldItemOutputSchema, \
    LiveStreamOutputSchema
from src.platforms.tilt.scrapers.service import TiltStreamCoreService


class TiltStreamActorService:
    """Expose Tilt stream data as flat dicts for the Apify actor.

    Wraps ``TiltStreamCoreService`` and converts parse results into
    flat records; failures are logged, sent to Telegram and re-raised so
    Apify sees the run as FAILED (an empty result must never mask a
    broken scrape). No database access here — actor output goes to Apify
    dataset storage.
    """

    PLATFORM = "Tilt"

    def __init__(
            self,
            tilt_core_stream_service: TiltStreamCoreService,
            notificator: TelegramManager
    ) -> None:
        self._tilt_core_stream_service = tilt_core_stream_service
        self._notificator = notificator

    async def get_live_streams(self) -> list[dict]:
        """Return every room that is currently ACTIVE."""
        try:
            parsed_streams = await self._tilt_core_stream_service.get_live_streams()
            result = [
                LiveStreamOutputSchema.to_flat_dict(
                    stream=stream.stream,
                    seller=stream.seller,
                )
                for stream in parsed_streams.items
            ]
            logger.info("Live stream count: %d", len(result))
            return result

        except Exception as e:
            msg = "Retrieving live streams failed with exception"
            log_failure(logger, msg, e)
            await self._notificator.send_error(platform=self.PLATFORM, message=format_failure(msg, e, limit=3500))
            raise

    async def get_stream_events(self, stream_ids: list[str]) -> list[dict]:
        """Return the sold products of the given rooms.

        Args:
            stream_ids: Room id (or list of ids) passed to the GraphQL query.
        """
        try:
            parsed_events = await self._tilt_core_stream_service.get_stream_events(stream_ids=stream_ids)
            result = [
                SoldItemOutputSchema.to_flat_dict(
                    stream=stream.stream,
                    seller=stream.seller,
                    event=product,
                )
                for stream in parsed_events.items for product in stream.events
            ]

            return result

        except Exception as e:
            msg = "Retrieving scrapers products failed with exception"
            log_failure(logger, msg, e)
            await self._notificator.send_error(platform=self.PLATFORM, message=format_failure(msg, e, limit=3500))
            raise