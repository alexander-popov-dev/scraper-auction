import json

from src.core.exceptions import ParsingException
from src.platforms.core.auth.schemas import AccessTokenSchema, AuthSchema
from src.platforms.core.auth.schemas import RefreshTokenSchema


class TiltAuthRefreshParser:
    """Build an :class:`AuthSchema` from the Cognito response captured mid-login."""

    def parse_refresh_token(self, response: str) -> AuthSchema:
        """Parse ``AuthenticationResult`` into refresh + access tokens."""
        try:
            data = json.loads(response)["AuthenticationResult"]
            return AuthSchema(
                refresh_token=RefreshTokenSchema(
                    token=data["RefreshToken"]
                ),
                access_token=AccessTokenSchema.from_expires_in(
                    token=data["IdToken"],
                    expires_in=data["ExpiresIn"],
                )
            )
        except Exception as e:
            raise ParsingException("Cannot parse refresh token") from e
