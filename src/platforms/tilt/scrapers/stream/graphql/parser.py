import uuid
from typing import Literal

from src.core.helpers import price_to_decimal
from src.core.logging.errors import format_failure
from src.platforms.tilt.scrapers.schemas import SellerSchema, StreamSchema, EventSchema, LiveStreamSchema, \
    StreamEventsSchema, RunErrorSchema, ParseResult
from src.platforms.tilt.settings import TiltSettings


class TiltStreamGraphQLParser:
    """Turn raw GraphQL payloads into room/seller/product schemas."""

    def __init__(self, settings: TiltSettings) -> None:
        self._settings = settings

    @staticmethod
    def _make_error(
            stream_id: str | None,
            stage: Literal["seller", "stream", "event"],
            exc: BaseException,
            raw_data: dict,
    ) -> RunErrorSchema:
        """Wrap a parse failure into an error record with its raw payload."""
        return RunErrorSchema(
            stream_id=stream_id,
            stage=stage,
            error=format_failure(f"{stage} parsing failed", exc),
            raw_data=raw_data,
        )

    def _media(self, path: str | list[str] | None) -> str | None:
        """Join a Tilt media path with the media base URL.

        ``imagePaths`` may arrive as a list (the first entry wins) and
        any path may be null; both cases yield ``None`` instead of a
        broken URL like ``https://media.tilt.app/None``.
        """
        if isinstance(path, list):
            path = path[0] if path else None
        return f"{self._settings.media_url}{path}" if path else None

    def _parse_seller(self, json_body: dict) -> SellerSchema:
        """Build the seller from the room's ``hostUser`` node.

        Review data may be absent (``aggregatedBundleReview`` is null),
        in which case rate and review count stay ``None``.
        """
        seller_data = json_body["seller"]
        aggregated_review = seller_data["aggregatedBundleReview"]
        average_rate = aggregated_review.get("averageRate") if aggregated_review else None
        return SellerSchema(
            id=seller_data["id"],
            username=seller_data["displayedName"],
            image_url=self._media(path=json_body["profilePicturePath"]),
            country=seller_data["country"],
            currency=seller_data["currency"],
            description=seller_data["description"],
            category=", ".join(c["interest"]["name"] for c in seller_data["typedInterests"]),
            rate=round(average_rate, 2) if isinstance(average_rate, (float, int)) else None,
            reviews_count=aggregated_review.get("numberOfReviews") if aggregated_review else None,
        )

    def _parse_stream(self, json_body: dict) -> StreamSchema:
        """Build a room, resolving absolute page and media URLs."""
        viewers_summary = json_body.get("viewersSummary", {})

        return StreamSchema(
            id=json_body["id"],
            title=json_body["title"],
            description=json_body["description"],
            status=json_body["status"],
            viewers=(viewers_summary or {}).get("numberOfParticipants") or 0,
            url=f'{self._settings.base_url}/rooms/{json_body["id"]}',
            image_url=self._media(path=json_body["coverPath"]),
            started_at=json_body["startedAt"],
            ended_at=json_body["endedAt"],
        )

    def _parse_events(
            self,
            stream_id: str,
            auctions: list,
            buy_now: list,
            flash_sales: list,
            errors: list[RunErrorSchema]
    ) -> list[EventSchema]:
        """Build product records for one room from every sale kind.

        Prices arrive in minor units (cents) and are converted to major
        units here. Buy-now sales generate one record per sold unit;
        flash sales only re-price an already generated record.

        Args:
            stream_id: Room the sales belong to.
            auctions: Completed auctions with a non-null winner bid.
            buy_now: Buy-now sales of the same query.
            flash_sales: Flash sales of the same query.
            errors: Sink for per-record parse failures.
        """
        products: dict[str, EventSchema] = {}

        # 1. Auction
        for auction in auctions:
            try:
                event_id = auction["id"]
                variants = auction["product"]["variants"] or []
                size = ", ".join(
                    str(val["name"])
                    for item in variants
                    if item.get("name") == "Size"
                    for val in item.get("values", [])
                    if val.get("name")
                )
                products[event_id] = EventSchema(
                    id=event_id,
                    product_id=auction["product"]["id"],
                    winner_id=auction["winnerUserId"],
                    type="AUCTION",
                    title=auction["product"]["name"],
                    description=auction["product"]["description"],
                    brand=auction["product"]["brand"],
                    size=size or None,
                    category=", ".join(c["displayName"] for c in auction["product"]["categories"]),
                    currency=auction["currency"],
                    start_price=price_to_decimal(price=auction["startPrice"]),
                    sold_price=price_to_decimal(price=auction["winnerBid"]["value"]),
                    sold_at=auction["winnerBid"]["createdAt"],
                    bids_count=auction["summary"]["numberOfBids"],
                    image_url=self._media(path=auction["product"]["imagePaths"]),
                )
            except Exception as e:
                errors.append(self._make_error(stream_id=stream_id, stage="event", exc=e, raw_data=auction))

        # 2. Buy now
        for sale in buy_now:
            try:
                if sale["roomId"] != stream_id:
                    continue
                sale_id = uuid.UUID(sale["id"])
                product = sale["product"]
                for i in range(1, sale["soldQuantity"] + 1):
                    event_id = str(uuid.uuid5(sale_id, f"{product['id']}:{i}"))
                    products[event_id] = EventSchema(
                        id=event_id,
                        product_id=product["id"],
                        winner_id=None,
                        type="BUY_NOW",
                        title=product["name"],
                        description=product["description"],
                        category=", ".join(c["displayName"] for c in product["categories"]),
                        currency=product["currency"],
                        start_price=price_to_decimal(price=sale["price"]),
                        sold_price=price_to_decimal(price=sale["price"]),
                        sold_at=product["endAt"],
                        bids_count=None,
                        image_url=self._media(path=product["imagePaths"]),
                    )
            except Exception as e:
                errors.append(self._make_error(stream_id=stream_id, stage="event", exc=e, raw_data=sale))

        # 3. Flash sale
        for flash in flash_sales:
            try:
                if flash["sale"]["roomId"] != stream_id:
                    continue
                sale_id = uuid.UUID(flash["onstreamBuyNowSaleId"])
                product_id = flash["sale"]["flashSale"]["sale"]["product"]["id"]
                sold = flash["sale"]["flashSale"]["sale"]["soldQuantity"]
                price = flash["sale"]["flashSale"]["discountedPrice"]

                for i in range(1, sold + 1):
                    event_id = str(uuid.uuid5(sale_id, f"{product_id}:{i}"))
                    if event_id in products:
                        products[event_id].type = "FLASH_SALE"
                        products[event_id].sold_price = price_to_decimal(price=price)
            except Exception as e:
                errors.append(self._make_error(stream_id=stream_id, stage="event", exc=e, raw_data=flash))

        return list(products.values())

    def parse_live_stream(self, json_body: dict) -> ParseResult[LiveStreamSchema]:
        """Parse the ``rooms`` list of the ACTIVE_STREAMS query.

        Every room is parsed independently: a malformed room becomes a
        ParseErrorSchema instead of aborting the whole batch.
        """
        result: ParseResult[LiveStreamSchema] = ParseResult(items=[], errors=[])

        for stream in json_body["data"]["rooms"]:
            stream_id = stream.get("id", None)

            try:
                parsed_seller = self._parse_seller(json_body=stream["hostUser"])
            except Exception as e:
                result.errors.append(self._make_error(stream_id=stream_id, stage="seller", exc=e, raw_data=stream))
                continue

            try:
                parsed_stream = self._parse_stream(json_body=stream)
            except Exception as e:
                result.errors.append(self._make_error(stream_id=stream_id, stage="stream", exc=e, raw_data=stream))
                continue

            result.items.append(
                LiveStreamSchema(
                    seller=parsed_seller,
                    stream=parsed_stream,
                )
            )

        return result

    def parse_stream_events(self, json_body: dict) -> ParseResult[StreamEventsSchema]:
        """Parse rooms together with the sales returned by the same query.

        Room metadata and products are guarded separately: when the
        product payload is broken the room is still returned, with an
        empty event list and a stage="event" error. A later re-run
        re-parses the same room and heals the empty list.
        """
        result: ParseResult[StreamEventsSchema] = ParseResult(items=[], errors=[])

        buy_now = json_body["data"]["onstreamBuyNowSales"]
        flash_sales = json_body["data"]["onstreamBuyNowFlashSales"]

        for stream in json_body["data"]["rooms"]:
            stream_id = stream.get("id", None)

            try:
                parsed_seller = self._parse_seller(json_body=stream["hostUser"])
            except Exception as e:
                result.errors.append(self._make_error(stream_id=stream_id, stage="seller", exc=e, raw_data=stream))
                continue

            try:
                parsed_stream = self._parse_stream(json_body=stream)
            except Exception as e:
                result.errors.append(self._make_error(stream_id=stream_id, stage="stream", exc=e, raw_data=stream))
                continue

            parsed_events = self._parse_events(
                stream_id=stream_id,
                auctions=stream.get("auctions") or [],
                buy_now=buy_now,
                flash_sales=flash_sales,
                errors=result.errors
            )
            result.items.append(
                StreamEventsSchema(seller=parsed_seller, stream=parsed_stream, events=parsed_events)
            )

        return result
