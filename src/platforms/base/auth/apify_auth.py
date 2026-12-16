from src.core.apify.service import ApifyService
from src.platforms.base.auth.schemas import AccessTokenSchema


class ApifyAccessTokenRepository:
    """Read the mirrored access token from an Apify key-value store.

    The actor entrypoint has no Redis, so it consumes the record that
    ``BaseAuthService`` mirrors on every auth tick. The record key must
    be built with ``settings.apify_access_token_key`` on both sides —
    the writer and this reader — or the lookup silently misses.

    Args:
        service: Apify API wrapper used for the record read.
        store_id: Id of the key-value store holding the mirror.
        token_key: Full KV record key of the mirrored token
            (e.g. ``tilt_access_token``), not just the platform name.
    """

    def __init__(self, service: ApifyService, store_id: str, token_key: str) -> None:
        self._service = service
        self._store_id = store_id
        self._token_key = token_key


    async def get_access_token(self) -> AccessTokenSchema | None:
        """Return the mirrored token, or ``None`` when the record is absent."""
        value = await self._service.get_value(key=self._token_key, store_id=self._store_id)
        return AccessTokenSchema.model_validate(value) if value else None