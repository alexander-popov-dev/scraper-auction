from src.platforms.core.auth.schemas import AccessTokenSchema
from src.platforms.tilt.stream.schemas import StreamProductsSchema, LiveStreamSchema
from src.platforms.tilt.auth.service import TiltAuthService
from src.platforms.tilt.stream.services import TiltStreamService


class TiltService:
    """Facade over the Tilt auth and stream services.

    Entry point for callers (CLI today, API layer later): they get tokens
    and stream data without touching scrapers or repositories directly.
    """

    def __init__(
            self,
            auth_service: TiltAuthService,
            stream_service: TiltStreamService
    ) -> None:
        self._auth_service = auth_service
        self._stream_service = stream_service

    async def get_access_token(self) -> AccessTokenSchema:
        """Return a valid access token, renewing it first if needed."""
        return await self._auth_service.get_access_token()

    async def get_live_streams(self) -> list[LiveStreamSchema]:
        """Return every currently live stream with its seller."""
        return await self._stream_service.get_live_streams()

    async def get_stream_products(self, stream_id: str) -> list[StreamProductsSchema]:
        """Return the sold products of the given rooms.

        Args:
            stream_id: Room id (or list of ids) to fetch products for.
        """
        return await self._stream_service.get_stream_products(stream_id=stream_id)