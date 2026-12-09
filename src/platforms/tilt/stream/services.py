from src.platforms.core.auth.schemas import AccessTokenSchema
from src.platforms.tilt.stream.schemas import StreamProductsSchema, LiveStreamSchema
from src.platforms.exceptions import AccessTokenExpired
from src.platforms.tilt.repositories.auth import TiltAuthRepository
from src.platforms.tilt.stream.graphql.scraper import TiltStreamGraphQLScraper


class TiltStreamService:
    """Read Tilt stream data on behalf of the facade.

    Only reuses the stored access token; renewing it is the job of
    ``TiltAuthService`` (both are composed by ``TiltService``).
    """
    def __init__(
            self,
            auth_repo: TiltAuthRepository,
            stream_scraper: TiltStreamGraphQLScraper,
    ) -> None:
        self._auth_repo = auth_repo
        self._stream_scraper = stream_scraper

    async def _get_access_token(self) -> AccessTokenSchema:
        """Return the stored token, or raise if none is available."""
        access_token = await self._auth_repo.get_access_token()
        if access_token is None:
            raise AccessTokenExpired("Access token expired")
        return access_token

    async def get_live_streams(self) -> list[LiveStreamSchema]:
        """Return every room that is currently ACTIVE."""
        access_token = await self._get_access_token()
        streams = await self._stream_scraper.get_live_streams(access_token=access_token.token)
        return streams

    async def get_stream_products(self, stream_id: str) -> list[StreamProductsSchema]:
        """Return the sold products of the given rooms.

        Args:
            stream_id: Room id (or list of ids) passed to the GraphQL query.
        """
        access_token = await self._get_access_token()
        streams = await self._stream_scraper.get_stream_products(access_token=access_token.token, stream_id=stream_id)
        return streams
