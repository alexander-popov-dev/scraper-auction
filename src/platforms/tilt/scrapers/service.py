from src.platforms.base.auth.protocols import AccessTokenProtocol
from src.platforms.base.auth.schemas import AccessTokenSchema
from src.platforms.tilt.scrapers.schemas import StreamEventsSchema, LiveStreamSchema, ParseResult
from src.platforms.exceptions import AccessTokenExpired
from src.platforms.tilt.scrapers.stream.graphql.scraper import TiltStreamGraphQLScraper


class TiltStreamCoreService:
    """Fetch Tilt rooms and their sold products through the GraphQL scraper.

    Only reuses the stored access token; renewing it is the job of
    ``BaseAuthService``. Returns parse results (items + errors) and knows
    nothing about the database or notifications — that is the wrapper
    services' job.
    """
    def __init__(
            self,
            access_token_protocol: AccessTokenProtocol,
            stream_scraper: TiltStreamGraphQLScraper,
    ) -> None:
        self._access_token_protocol = access_token_protocol
        self._stream_scraper = stream_scraper

    async def _get_access_token(self) -> AccessTokenSchema:
        """Return the stored token, or raise if none is available."""
        access_token = await self._access_token_protocol.get_access_token()
        if access_token is None or access_token.expires_with(seconds=0):
            raise AccessTokenExpired("Access token expired")
        return access_token

    async def get_live_streams(self) -> ParseResult[LiveStreamSchema]:
        """Return every room that is currently ACTIVE."""
        access_token = await self._get_access_token()
        parsed_streams = await self._stream_scraper.get_live_streams(access_token=access_token.token)
        return parsed_streams

    async def get_completed_stream_events(self, stream_ids: list[str]) -> ParseResult[StreamEventsSchema]:
        """Return the sold products of the given rooms.

        Args:
            stream_ids: Room id (or list of ids) passed to the GraphQL query.
        """
        access_token = await self._get_access_token()
        parsed_events = await self._stream_scraper.get_completed_stream_events(
            access_token=access_token.token,
            stream_ids=stream_ids
        )
        return parsed_events

    async def get_live_streams_events(self) -> ParseResult[StreamEventsSchema]:
        """Return every ACTIVE room together with the products sold in it.

        One query covers live and ended rooms' sales, so a single run
        records both states.
        """
        access_token = await self._get_access_token()
        parsed_streams = await self._stream_scraper.get_live_streams_events(access_token=access_token.token)
        return parsed_streams
