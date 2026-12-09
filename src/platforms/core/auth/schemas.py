from datetime import datetime, UTC, timedelta
from typing import Self

from pydantic import BaseModel


class AccessTokenSchema(BaseModel):
    """An access token together with its absolute expiry moment.

    Built from the platform's ``expires_in`` so every consumer can decide
    whether the token is still usable without decoding it.
    """

    token: str
    expires_at: datetime

    @classmethod
    def from_expires_in(cls, token: str, expires_in: int) -> Self:
        """Create a token that expires ``expires_in`` seconds from now."""
        return cls(token=token, expires_at=datetime.now(UTC) + timedelta(seconds=expires_in))

    def time_left(self) -> timedelta:
        """Remaining lifetime; negative once the token has expired."""
        return self.expires_at - datetime.now(UTC)

    def seconds_left(self) -> int:
        """Remaining lifetime in seconds, never below zero."""
        return max(0, int((self.time_left()).total_seconds()))

    def expires_with(self, seconds: int) -> bool:
        """Whether the token expires within the next ``seconds`` seconds."""
        return self.seconds_left() <= seconds

class RefreshTokenSchema(BaseModel):
    """A refresh token; it never expires on its own and is kept in Redis."""

    token: str

class AuthSchema(BaseModel):
    """Result of a successful login.

    ``storage_state`` (cookies/local storage) is optional: it is only
    returned by the browser-based login flow.
    """

    access_token: AccessTokenSchema
    refresh_token: RefreshTokenSchema
    storage_state: dict | None = None