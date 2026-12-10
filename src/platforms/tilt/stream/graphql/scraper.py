import json

from src.core.clients.http.base import BaseHttpClient
from src.core.clients.schemas import RequestSchema, ResponseSchema
from src.core.exceptions import ScrapingException
from src.platforms.tilt.stream.schemas import StreamSchema, ProductSchema, StreamProductsSchema, LiveStreamSchema
from src.platforms.tilt.stream.graphql.parser import TiltStreamGraphQLParser
from src.platforms.tilt.settings import TiltSettings

# All rooms that are currently ACTIVE, with seller profile and viewer count.
ACTIVE_STREAMS_QUERY = """
query LiveRooms {rooms( where: { status: { _eq: ACTIVE } } ) { 
    id status title endedAt startedAt shareImagePath coverPath viewersSummary { numberOfParticipants }
        hostUser { username profilePicturePath seller { id displayedName interests country currency 
        aggregatedBundleReview { averageRate numberOfReviews}
            typedInterests(where: { interest: { type: { _eq: CATEGORY } } }) { interest { name } } } } } }
"""

# The given rooms plus everything sold in them: completed auctions,
# buy-now sales and flash sales. Room ids are passed via ``roomIds``.
STREAM_PRODUCTS_QUERY = """
    query ProductsRooms($roomIds: [uuid!]!) {
    rooms(where: { id: { _in: $roomIds } } ) {
        id
        status
        title
        endedAt
        startedAt
        coverPath
        description
        viewersSummary {
            numberOfParticipants
        }
        hostUser {
            username
            profilePicturePath
            seller {
                id
                displayedName
                interests
                country
                currency
                description
                aggregatedBundleReview {
                    averageRate
                    numberOfReviews
                }
                typedInterests(where: { interest: { type: { _eq: CATEGORY } } }) {
                    interest {
                        name
                    }
                }
            }
        }
        auctions(
            where: {
                status: { _eq: COMPLETED }
                winnerBid: { value: { _is_null: false } }
                bids: { timing: { _eq: "ON_TIME" }, value: { _is_null: false } }
            }
        ) {
            id
            product{
                id
                name
                imagePaths
                categories{
                    name
                }
                description
            }
            startPrice
            currency
            summary {
                numberOfBids
            }
            winnerBid{
                value
            }
            winnerUserId
        }
    }
    onstreamBuyNowSales(
        where: {
            room: { id: { _in: $roomIds }, status: { _eq: COMPLETED } }
            soldQuantity: { _neq: 0 }
        }
    ) {
        id
        roomId
        soldQuantity
        price
        product {
            id
            imagePaths
            name
            currency
            description
        }
    }
    onstreamBuyNowFlashSales(
        where: {
            sale: {
                room: { id: { _in: $roomIds }, status: { _eq: COMPLETED } }
                soldQuantity: { _neq: 0 }
            }
        }
    ) {
        onstreamBuyNowSaleId
        sale {
            roomId
            flashSale {
                discountedPrice
                sale {
                    soldQuantity
                    price
                    product {
                        id
                        name
                    }
                }
            }
        }
    }
}

    """

# Rooms that already ended (COMPLETED/DELETED) with auction aggregates.
# Reserved for later use; no caller references it yet.
COMPLETED_STREAMS_QUERY = """
    query EndedRooms($roomIds: [uuid!]!) { 
        rooms( where: { id: { _in: $roomIds }, status: { _in: [COMPLETED, DELETED] } } ) {
            id status title endedAt startedAt shareImagePath coverPath viewersSummary { numberOfParticipants }
            hostUser { username profilePicturePath seller { id displayedName interests country currency 
            aggregatedBundleReview { averageRate numberOfReviews}
            typedInterests(where: { interest: { type: { _eq: CATEGORY } } }) { interest { name } } } }

    # --- Actions ---
    auctions( where: { status: { _eq: COMPLETED }, bids: { timing: { _eq: "ON_TIME" }, value: { _is_null: false } } } ){
        id bids_aggregate { aggregate { max { value timing } } } } viewers_aggregate { aggregate { count } } }

    # --- Buy Now ---
    onstreamBuyNowSales( where: { 
    room: { id: { _in: $roomIds }, status: { _in: [COMPLETED, DELETED] } }, soldQuantity: { _neq: 0 } } ) {
        id roomId soldQuantity price product { id name } }

    # --- Flash Sales ---
    onstreamBuyNowFlashSales( where: { 
        sale: { room: { id: { _in: $roomIds }, status: { _in: [COMPLETED, DELETED] } }, soldQuantity: { _neq: 0 } } } ){
        onstreamBuyNowSaleId 
        sale { roomId flashSale { discountedPrice sale { soldQuantity price product { id name } } } } } }
    """


class TiltStreamGraphQLScraper:
    """Query Tilt's GraphQL API for live rooms and their sold products."""

    def __init__(
            self,
            client: BaseHttpClient,
            settings: TiltSettings,
            stream_parser: TiltStreamGraphQLParser,
    ) -> None:
        self._client = client
        self._settings = settings
        self._stream_parser = stream_parser

    async def _get_response(self, access_token: str, query: str, variables: dict | None = None) -> ResponseSchema:
        """Run a query with the bearer token and reject error payloads.

        The platform answers with HTTP 200 even for GraphQL errors, so the
        body is inspected for an ``errors`` key or an HTML error page.
        """
        headers = {
            "Authorization": f"Bearer {access_token}"
        }
        payload = {
            "query": query,
            "variables": variables,
        }
        request_schema = RequestSchema(
            method="POST",
            url=self._settings.graphql_url,
            headers=headers,
            json_body=payload
        )
        response = await self._client.fetch(request_schema)

        if "errors" in response.body or "<html>" in response.body:
            raise ScrapingException(f"Error fetching live streams: {response}")

        return response

    async def get_live_streams(self, access_token: str) -> list[LiveStreamSchema]:
        """Fetch and parse every ACTIVE room."""
        response = await self._get_response(
            access_token=access_token,
            query=ACTIVE_STREAMS_QUERY,
        )

        return self._stream_parser.parse_live_stream(json.loads(response.body))

    async def get_stream_products(self, access_token: str, stream_id: str) -> list[StreamProductsSchema]:
        """Fetch and parse the sold products of the given room ids.

        Args:
            access_token: Bearer token used for the request.
            stream_id: Room id or list of ids sent as ``roomIds``.
        """
        response = await self._get_response(
            access_token=access_token,
            query=STREAM_PRODUCTS_QUERY,
            variables={"roomIds": stream_id},
        )

        if "errors" in response.body or "<html>" in response.body:
            raise ScrapingException(f"Error fetching live streams: {response}")

        return self._stream_parser.parse_stream_products(json.loads(response.body))