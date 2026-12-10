import uuid

from src.platforms.tilt.stream.schemas import SellerSchema, StreamSchema, ProductSchema, LiveStreamSchema, \
    StreamProductsSchema
from src.platforms.tilt.settings import TiltSettings


class TiltStreamGraphQLParser:
    """Turn raw GraphQL payloads into stream/seller/product models."""

    def __init__(self, settings: TiltSettings) -> None:
        self._settings = settings

    def _parse_stream(self, json_body: dict) -> StreamSchema:
        """Build a room, resolving absolute page and media URLs."""
        viewers_summary = json_body.get("viewersSummary", {})

        return StreamSchema(
            id=json_body["id"],
            title=json_body["title"],
            description=json_body["description"],
            status=json_body["status"],
            viewers=viewers_summary["numberOfParticipants"] if viewers_summary is not None else 0,
            url=f'{self._settings.base_url}/rooms/{json_body["id"]}',
            image_url=f'{self._settings.media_url}{json_body["coverPath"]}',
            started_at=json_body["startedAt"],
            ended_at=json_body["endedAt"],
        )

    def _parse_seller(self, json_body: dict) -> SellerSchema:
        """Build the seller from the room's ``hostUser`` node.

        Review data may be absent (``aggregatedBundleReview`` is null),
        in which case rate and review count stay ``None``.
        """
        seller_data = json_body["seller"]
        aggregated_review = seller_data["aggregatedBundleReview"]
        rate = round(aggregated_review.get("averageRate"), 2) if aggregated_review else None
        return SellerSchema(
            id=seller_data["id"],
            username=seller_data["displayedName"],
            image_url=f'{self._settings.media_url}{json_body["profilePicturePath"]}',
            country=seller_data["country"],
            currency=seller_data["currency"],
            description=seller_data["description"],
            category=", ".join(c["interest"]["name"] for c in seller_data["typedInterests"]),
            rate=rate,
            reviews_count=aggregated_review.get("numberOfReviews") if aggregated_review else None,
        )

    def _parse_products(
            self,
            stream_id: str,
            auctions: list,
            buy_now: list,
            flash_sales: list
    ) -> list[ProductSchema]:
        """Build product records from completed auctions.

        Prices arrive in minor units (cents) and are converted to major
        units here. ``buy_now`` and ``flash_sales`` are accepted for
        symmetry with the query but are not turned into products yet.

        Args:
            stream_id: Room the auctions belong to.
            auctions: Completed auctions with a non-null winner bid.
            buy_now: Buy-now sales of the same query (unused for now).
            flash_sales: Flash sales of the same query (unused for now).
        """
        products = []

        for auction in auctions:
            products.append(
                ProductSchema(
                    event_id=auction["id"],
                    product_id=auction["product"]["id"],
                    winner_id=auction["winnerUserId"],
                    type="AUCTION",
                    title=auction["product"]["name"],
                    description=auction["product"]["description"],
                    category=", ".join(c["displayName"] for c in auction["product"]["categories"]),
                    currency=auction["currency"],
                    start_price=auction["startPrice"] / 100,
                    sold_price=auction["winnerBid"]["value"] / 100,
                    bids_count=auction["summary"]["numberOfBids"],
                    image_url=f'{self._settings.media_url}{auction["product"]["imagePaths"]}',
                )
            )
        for sale in buy_now:
            if not stream_id == sale["roomId"]:
                continue

            sale_id = uuid.UUID(sale["id"])
            prodict_id = sale["product"]["id"]
            for i in range(1, sale["soldQuantity"] + 1):
                products.append(
                    ProductSchema(
                        event_id=str(uuid.uuid5(sale_id, f"{prodict_id}:{i}")),
                        product_id=sale["product"]["id"],
                        winner_id=None,
                        type="BUY_NOW",
                        title=sale["product"]["name"],
                        description=sale["product"]["description"],
                        category=", ".join(c["displayName"] for c in sale["product"]["categories"]),
                        currency=sale["product"]["currency"],
                        start_price=sale["price"] / 100,
                        sold_price=sale["price"] / 100,
                        bids_count=None,
                        image_url=f'{self._settings.media_url}{sale["product"]["imagePaths"]}',
                    )
                )

        return products

    def parse_live_stream(self, json_body: dict) -> list[LiveStreamSchema]:
        """Parse the ``rooms`` list of the ACTIVE_STREAMS query."""
        result = []

        for stream in json_body["data"]["rooms"]:
            result.append(
                LiveStreamSchema(
                    stream=self._parse_stream(json_body=stream),
                    seller=self._parse_seller(json_body=stream["hostUser"]),
                )
            )

        return result

    def parse_stream_products(self, json_body: dict) -> list[StreamProductsSchema]:
        """Parse rooms together with the sales returned by the same query."""
        result = []

        streams = json_body["data"]["rooms"]
        buy_now = json_body["data"]["onstreamBuyNowSales"]
        flash_sales = json_body["data"]["onstreamBuyNowFlashSales"]

        for stream in streams:
            result.append(
                StreamProductsSchema(
                    stream=self._parse_stream(json_body=stream),
                    seller=self._parse_seller(json_body=stream["hostUser"]),
                    products=self._parse_products(
                        stream_id=stream["id"],
                        auctions=stream["auctions"],
                        buy_now=buy_now,
                        flash_sales=flash_sales
                    ),
                )
            )

        return result
