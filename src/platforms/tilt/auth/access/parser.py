import json

from src.core.exceptions import ParsingException
from src.platforms.core.auth.schemas import AccessTokenSchema


class TiltAuthAccessParser:
    """Extract an access token from a Cognito ``GetTokensFromRefreshToken`` response."""

    def parse_access_token(self, response: str) -> AccessTokenSchema:
        """Parse ``AuthenticationResult`` into an :class:`AccessTokenSchema`."""
        try:
            result = json.loads(response)
            return AccessTokenSchema.from_expires_in(
                token=result["AuthenticationResult"]["IdToken"],
                expires_in=result["AuthenticationResult"]["ExpiresIn"],
            )
        except Exception as e:
            raise ParsingException(f"Cannot parse access token from response {e.args}") from e