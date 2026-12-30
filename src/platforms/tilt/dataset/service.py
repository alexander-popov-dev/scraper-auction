from contextlib import suppress
from dataclasses import field

from loguru import logger
from pydantic import BaseModel
from redis.asyncio import Redis
from redis.exceptions import LockError
from sqlalchemy.exc import SQLAlchemyError

from src.core.logging.errors import log_failure, format_failure
from src.core.logging.mixin import LoggedMixin
from src.core.telegram.manager import TelegramManager
from src.platforms.base.stream.repository import FinalizePolicy
from src.platforms.tilt.dataset.writer import WriteResult, TiltDatasetWriter

from src.platforms.tilt.scrapers.service import TiltStreamCoreService
from src.platforms.tilt.settings import TiltSettings


class RunSummary(BaseModel):
    """What one dataset run did, for the log line and the Telegram digest."""

    written: WriteResult = field(default_factory=WriteResult)
    finalized: int = 0
    lost: int = 0


class TiltStreamDatasetService(LoggedMixin):
    """Persist Tilt stream data in Postgres for later analysis.

    Wraps ``TiltStreamCoreService``: saves parsed rooms/products through
    the repositories, records parse failures in ``tilt_error`` and sends
    a single Telegram digest per run. Token renewal stays in
    ``BaseAuthService``.
    """

    def __init__(
            self,
            redis_client: Redis,
            tilt_stream_core_service: TiltStreamCoreService,
            tilt_writer: TiltDatasetWriter,
            settings: TiltSettings,
            notificator: TelegramManager
    ) -> None:
        self._redis_client = redis_client
        self._tilt_stream_core_service = tilt_stream_core_service
        self._tilt_writer = tilt_writer
        self._settings = settings
        self._notificator = notificator
        self._finalize_policy = FinalizePolicy(
            active_status="ACTIVE",
            lost_status="LOST",
            passes=self._settings.finalize_passes,  # fetches after the end before a room is final
            delay=self._settings.finalize_delay,  # pause between those fetches
            max_attempts=self._settings.finalize_max_attempts,  # give up on a room after this many fetches
            limit=self._settings.finalize_limit,  # rooms per run
        )

    async def collect_live_and_completed_streams(self) -> None:
        """Fetch live and ended rooms with their sales in one run."""

        lock = self._redis_client.lock(name=self._settings.lock_key, timeout=self._settings.lock_ttl)

        if not await lock.acquire(blocking=False):
            self.logger.info("Previous dataset run is still active, skipping this one")
            return

        summary = RunSummary()

        try:
            live = await self._tilt_stream_core_service.get_live_streams_events()
            summary.written.merge(other=await self._tilt_writer.save(items=live.items, live=True))
            summary.written.merge(other=await self._tilt_writer.save_errors(errors=live.errors))
            await self._tilt_writer.commit()

            # Rooms that failed to parse are still live: count them in, or they
            # would look like ended rooms.
            live_ids = {item.stream.id for item in live.items}
            live_ids |= {error.stream_id for error in live.errors}
            await self._finalize(live_ids=live_ids, summary=summary)

            self.logger.info(
                f"Dataset run done: streams={summary.written.streams} new_events={summary.written.events_new} "
                f"finalize_fetched={summary.finalized} lost={summary.lost} new_errors={summary.written.new_errors}"
            )
            await self._send_digest(summary.written)

        except Exception as e:
            msg = "Dataset run failed with exception"
            log_failure(logger=logger, message=msg, exc=e)
            await self._notificator.send_error(
                platform=self._settings.platform,
                message=format_failure(message=msg, exc=e, limit=3500)
            )
        finally:
            with suppress(LockError):
                await lock.release()

    async def _finalize(self, live_ids: set[str], summary: RunSummary) -> None:
        """Re-fetch the rooms that left the live list and save their final state."""
        ids = await self._tilt_writer.ids_to_finalize(live_ids=live_ids, policy=self._finalize_policy)
        for start in range(0, len(ids), self._settings.finalize_batch):
            chunk = ids[start:start + self._settings.finalize_batch]
            parsed = await self._tilt_stream_core_service.get_completed_stream_events(stream_ids=chunk)
            summary.written.merge(await self._tilt_writer.save(parsed.items, live=False))
            summary.written.merge(await self._tilt_writer.save_errors(parsed.errors))
            await self._tilt_writer.record_finalize_attempts(chunk)
            await self._tilt_writer.commit()
            summary.finalized += len(chunk)

        summary.lost = await self._tilt_writer.mark_lost(policy=self._finalize_policy)
        await self._tilt_writer.commit()

    async def _send_digest(self, written: WriteResult) -> None:
        """Tell Telegram only about failures never seen before."""
        if not written.new_errors:
            return
        lines = "\n".join(written.error_samples[:TiltDatasetWriter.SAMPLE_LIMIT])
        message = f"{written.new_errors} new kind(s) of failure in the dataset run:\n{lines}"
        await self._notificator.send_error(platform=self._settings.platform, message=message)