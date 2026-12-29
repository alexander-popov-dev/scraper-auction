from collections.abc import Collection
from datetime import timedelta

from pydantic import BaseModel
from sqlalchemy import and_, not_, or_, update, select

from src.core.helpers import utc_now
from src.database.postgres.base.model import Base
from src.database.postgres.base.repository import BaseRepository
from src.platforms.base.stream.mixin import StreamFinalizationMixin


class FinalizePolicy(BaseModel):
    """When a room that left the live list is fetched again, and when we give up.

    Attributes:
        active_status: Status string of a running room.
        lost_status: Terminal status given to rooms that were given up on.
        passes: Fetches after the end that make a room final.
        delay: Minimum pause between two such fetches.
        max_attempts: Fetches after which a room is abandoned.
        limit: Maximum rooms picked per run.
    """

    active_status: str
    lost_status: str
    passes: int = 2
    delay: timedelta = timedelta(minutes=10)
    max_attempts: int = 30
    limit: int = 200


class BaseStreamRepository[T: Base](BaseRepository[T]):
    """Repository of a stream table that needs a "fetch the final sales" step.

    Bulk writes come from ``BaseRepository.upsert_many``; this class adds
    the bookkeeping of ended rooms. The model must use
    ``StreamFinalizationMixin`` and have ``id``, ``status`` and ``created_at``.
    """

    def _finalization_model(self) -> type[StreamFinalizationMixin]:
        if not issubclass(self.model, StreamFinalizationMixin):
            raise TypeError(f"{self.model.__name__} must use StreamFinalizationMixin")
        return self.model

    async def get_ids_to_finalize(
            self,
            live_ids: Collection[str],
            policy: FinalizePolicy
    ) -> list[str]:
        """Return the rooms whose final data still has to be fetched.

                A room qualifies in one of two ways:

                * the DB says it is active but it is missing from ``live_ids``
                  (it has probably just ended): fetch it right away;
                * it already ended, but fewer than ``passes`` fetches were made and
                  the row was last written more than ``delay`` ago (by the previous
                  fetch): sales can be booked late, so fetch it once more.

                A room is never declared ended because it vanished from the list;
                its status changes only to what the platform reports.

                Args:
                    live_ids: Ids of every room seen live in this run, including
                        those that failed to parse.
                    active_status: Status string of a running room.
                    lost_status: Terminal status given to rooms that gave up.
                    passes: Fetches after the end that make a room final.
                    delay: Minimum pause between two such fetches.
                    max_attempts: Fetches after which a room is abandoned.
                    limit: Maximum ids returned per run.
                """
        model = self._finalization_model()
        cutoff = utc_now() - policy.delay

        # NOT IN with a NULL in the list is never true: a room without a readable id must not get in
        known_live = [room_id for room_id in live_ids if room_id is not None]
        vanished = and_(model.status == policy.active_status, not_(model.id.in_(known_live)))
        needs_recheck = and_(
            model.status.not_in([policy.active_status, policy.lost_status]),
            model.finalize_attempts < policy.passes,
            model.finalize_attempted_at <= cutoff,
        )

        statement = (
            select(model.id)
            .where(model.finalize_attempts < policy.max_attempts, or_(vanished, needs_recheck))
            .order_by(model.created_at)
            .limit(policy.limit)
        )

        return list((await self.session.execute(statement)).scalars().all())

    async def record_finalize_attempts(self, ids: Collection[str]) -> None:
        """Count one more final fetch for each of the rooms."""
        if not ids:
            return

        model = self._finalization_model()
        statement = (
            update(model)
            .where(model.id.in_(list(ids)))
            .values(finalize_attempts=model.finalize_attempts + 1, finalize_attempted_at=utc_now())
        )
        await self.session.execute(statement)

    async def mark_lost(self, policy: FinalizePolicy) -> int:
        """Abandon rooms that stayed active in the DB through every attempt.

                Returns:
                    How many rooms were given up on.
                """
        model = self._finalization_model()
        statement = (
            update(model)
            .where(model.status == policy.active_status, model.finalize_attempts >= policy.max_attempts)
            .values(status=policy.lost_status, updated_at=utc_now())
        )

        result = await self.session.execute(statement)

        return result.rowcount or 0