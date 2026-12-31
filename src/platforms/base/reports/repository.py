from datetime import date, datetime, time, timedelta
from typing import ClassVar
from zoneinfo import ZoneInfo

from sqlalchemy import Float, Text, and_, cast, distinct, extract, func, literal, select
from sqlalchemy.sql.elements import ColumnElement

from src.database.postgres.base.model import Base
from src.database.postgres.base.repository import BaseRepository
from src.platforms.tilt.reports.schemas import MIN_N, MIN_STREAMS, DailyReport, MIN_SELLERS, CategoryRow

class StreamReportRepository[S: Base](BaseRepository[S]):
    """Read-only aggregates over a platform's streams and sold items.

    Anchored at the stream model (``model``); ``event_model`` is the table of
    sold items. Queries are built with SQLAlchemy Core from the models, so a
    renamed column breaks at import time, and a new platform only declares its
    two models.

    The event model needs ``id, stream_id, seller_id, type, title, category,
    currency, start_price, sold_price, bids_count, sold_at``; the stream model
    needs ``id, seller_id, status, started_at, viewers_peak``.
    """

    event_model: ClassVar[type[Base]]
    platform_name: ClassVar[str]
    status_active: ClassVar[str] = "ACTIVE"
    status_lost: ClassVar[str] = "LOST"
    auction_type: ClassVar[str] = "AUCTION"

    def __init__(self, session) -> None:
        super().__init__(session)
        for column in ("sold_at", "sold_price", "start_price", "bids_count", "category", "currency", "type", "title"):
            if not hasattr(self.event_model, column):
                raise TypeError(f"{self.event_model.__name__} has no column {column!r}")

    # -- building blocks ------------------------------------------------------------

    def _category_expr(self) -> ColumnElement:
        """First category name of the item; blank or missing becomes ``Other``."""
        E = self.event_model
        return func.coalesce(func.nullif(func.trim(func.split_part(E.category, ",", 1)), ""), "Other")

    @staticmethod
    def _median(expr: ColumnElement, q: float = 0.5):
        return func.percentile_cont(q).within_group(cast(expr, Float))

    def _sold(self, currency: str, start: datetime, end: datetime) -> list[ColumnElement]:
        """Conditions selecting the items sold in ``[start, end)`` in one currency."""
        E = self.event_model
        return [E.currency == currency, E.sold_price > 0, E.sold_at >= start, E.sold_at < end]

    async def _kpi(self, currency: str, start: datetime, end: datetime) -> tuple[int, float, float | None]:
        E = self.event_model
        stmt = select(func.count(), func.coalesce(func.sum(E.sold_price), 0), self._median(E.sold_price)).where(
            *self._sold(currency, start, end))
        items, revenue, median = (await self.session.execute(stmt)).one()
        return items, float(revenue), median

    # -- the report ------------------------------------------------------------------

    async def fetch_daily(
            self, *, day: date, tz: str, currency: str, min_n: int = MIN_N, min_streams: int = MIN_STREAMS,
    ) -> DailyReport:
        """Collect the figures of one local ``day``.

        Items, revenue, categories, hours and sale types follow ``sold_at``.
        Streams, sellers and records are the streams that *started* that day.

        Args:
            day: The local calendar day to report on.
            tz: IANA time zone that defines the day and the hours.
            currency: Only items sold in this currency are counted.
            min_n: Categories with fewer sales are left out.
            min_streams: With fewer streams the records are hidden.
        """
        E, S = self.event_model, self.model
        zone = ZoneInfo(tz)
        start = datetime.combine(day, time.min, zone)
        end = datetime.combine(day + timedelta(days=1), time.min, zone)
        sold = self._sold(currency, start, end)
        started = [S.started_at >= start, S.started_at < end]
        r = DailyReport(self.platform_name, day, tz, currency)
        execute = self.session.execute

        r.items, r.revenue, r.median_price = await self._kpi(currency, start, end)
        r.prev_items, r.prev_revenue, _ = await self._kpi(currency, start - timedelta(days=1), start)
        week_items, week_revenue, _ = await self._kpi(currency, start - timedelta(days=7), start)
        r.week_items, r.week_revenue = week_items / 7, week_revenue / 7

        counted = S.status != self.status_lost
        row = (await execute(select(
            func.count().filter(counted),
            func.count(distinct(S.seller_id)).filter(counted),
            func.count().filter(S.status == self.status_active),
            func.count().filter(S.status == self.status_lost),
            func.count().filter(S.status.not_in([self.status_active, self.status_lost])),
        ).where(*started))).one()
        r.streams, r.sellers, r.streams_active, r.streams_lost, r.streams_finished = row

        hour = extract("hour", func.timezone(literal(tz, Text), E.sold_at))
        for h, n in (await execute(select(hour, func.count()).where(*sold).group_by(hour))).all():
            r.hours[int(h)] = n

        category = self._category_expr()
        rows = (await execute(
            select(category, func.count(), self._median(E.sold_price), self._median(E.sold_price, 0.25),
                   self._median(E.sold_price, 0.75))
            .where(*sold).group_by(category).having(func.count() >= min_n)
            .order_by(func.count().desc()).limit(8))).all()
        r.categories = [CategoryRow(*x) for x in rows]

        r.mix = dict((await execute(select(E.type, func.count()).where(*sold).group_by(E.type))).all())
        auctions = and_(*sold, E.type == self.auction_type, E.start_price > 0)
        r.avg_bids, r.price_ratio = (await execute(select(
            cast(func.avg(E.bids_count), Float), self._median(E.sold_price / E.start_price)).where(auctions))).one()

        per_seller = select(E.seller_id, func.count().label("n")).where(*sold).group_by(E.seller_id).cte("per_seller")
        tiles = select(per_seller.c.n, func.ntile(10).over(order_by=per_seller.c.n.desc()).label("tile")).cte("tiles")
        sellers_n, share = (await execute(select(
            func.count(),
            cast(func.sum(tiles.c.n).filter(tiles.c.tile == 1), Float) / func.nullif(func.sum(tiles.c.n), 0),
        ))).one()
        r.top_decile_share = share if sellers_n >= MIN_SELLERS else None

        if r.streams < min_streams:
            r.records_hidden = True
            return r

        per_stream = (
            select(S.id, S.status, S.viewers_peak, func.count(E.id).label("n_items"),
                   cast(func.coalesce(func.sum(E.sold_price), 0), Float).label("revenue"))
            .select_from(S).outerjoin(E, and_(E.stream_id == S.id, E.currency == currency, E.sold_price > 0))
            .where(*started, counted).group_by(S.id, S.status, S.viewers_peak).cte("per_stream"))
        ps = per_stream.c
        efficiency = self._median(cast(ps.n_items, Float) / ps.viewers_peak * 100).filter(
            and_(ps.viewers_peak > 0, ps.status != self.status_active))
        r.max_items_stream, r.top_revenue_stream, r.peak_viewers, r.items_per_100_viewers = (await execute(select(
            func.max(ps.n_items), func.max(ps.revenue), func.max(ps.viewers_peak), efficiency))).one()

        top = (await execute(select(E.title, cast(E.sold_price, Float), category).where(*sold)
                             .order_by(E.sold_price.desc()).limit(1))).first()
        r.priciest = tuple(top) if top else None
        return r