from typing import Protocol

from src.platforms.base.auth.schemas import AccessTokenSchema, AuthSchema


class AccessTokenProtocol(Protocol):
    """Read the current access token from wherever the entrypoint keeps it.

        The dataset entrypoint reads tokens from Redis while the actor reads
        the mirror kept in the Apify key-value store; both satisfy this
        protocol, so ``TiltStreamCoreService`` never learns which one it got.
        """

    async def get_access_token(self) -> AccessTokenSchema | None:
        """Return the stored token, or ``None`` when it is absent."""


class AccessTokenScraperProtocol(Protocol):
    """Exchange a refresh token for a fresh access token over HTTP."""

    async def get_access_token(self, refresh_token: str) -> AccessTokenSchema:
        """Return a fresh token; raises if the refresh token is rejected."""
        ...


class RefreshTokenScraperProtocol(Protocol):
    """Run the browser login scenario and capture a fresh token set."""

    async def get_refresh_token(self) -> AuthSchema:
        """Log in and return the captured tokens; raises if login fails."""
        ...
