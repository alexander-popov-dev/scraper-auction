import json

from src.core.clients.http.base import BaseHttpClient
from src.core.clients.schemas import RequestSchema
from src.core.exceptions import ScrapingException
from src.core.logging.mixin import LoggedMixin
from src.platforms.tilt.scrapers.schemas import StreamEventsSchema, LiveStreamSchema, ParseResult
from src.platforms.tilt.scrapers.stream.graphql.parser import TiltStreamGraphQLParser
from src.platforms.tilt.scrapers.stream.graphql.queries import ACTIVE_STREAMS_QUERY, COMPLETED_STREAMS_EVENTS_QUERY, \
    ACTIVE_STREAMS_EVENTS_QUERY
from src.platforms.tilt.settings import TiltSettings


class TiltStreamGraphQLScraper(LoggedMixin):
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

    async def _get_response(self, access_token: str, query: str, variables: dict | None = None) -> dict:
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
        response = await self._client.fetch(request_schema=request_schema)

        if "<html>" in response.body:
            raise ScrapingException(f"Error fetching data: {response.body[:1000]}")

        try:
            data = json.loads(response.body)
        except json.decoder.JSONDecodeError as e:
            raise ScrapingException(f"Error decode data: {response.body[:1000]}")

        if isinstance(data, dict) and data.get("errors"):
            raise ScrapingException(f"Error type or response data: {response.body[:1000]}")

        if not isinstance(data, dict) or data.get("data") is None:
            raise ScrapingException(f"Response has no data envelope: {response.body[:1000]}")

        return data

    async def get_live_streams(self, access_token: str) -> ParseResult[LiveStreamSchema]:
        """Fetch and parse every ACTIVE room."""
        json_body = await self._get_response(
            access_token=access_token,
            query=ACTIVE_STREAMS_QUERY,
        )
        return self._stream_parser.parse_live_stream(json_body=json_body)

    async def get_live_streams_events(self, access_token: str) -> ParseResult[StreamEventsSchema]:
        """Fetch and parse every ACTIVE room together with its sales.

        One query returns live rooms and the products sold in them, so a
        single run covers both.
        """
        json_body = await self._get_response(
            access_token=access_token,
            query=ACTIVE_STREAMS_EVENTS_QUERY,
        )
        return self._stream_parser.parse_stream_events(json_body=json_body)

    async def get_completed_stream_events(
            self, access_token: str,
            stream_ids: list[str]
    ) -> ParseResult[StreamEventsSchema]:
        """Fetch and parse the sold products of the given room ids.

        Args:
            access_token: Bearer token used for the request.
            stream_ids: Room id or list of ids sent as ``roomIds``.
        """
        json_body = await self._get_response(
            access_token=access_token,
            query=COMPLETED_STREAMS_EVENTS_QUERY,
            variables={"roomIds": stream_ids},
        )
        return self._stream_parser.parse_stream_events(json_body=json_body)
