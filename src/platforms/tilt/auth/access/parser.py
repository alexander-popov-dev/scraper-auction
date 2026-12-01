import json

from src.platforms.exceptions import ParsingException
from src.platforms.tilt.auth.schemas import AccessTokenSchema


class TiltAuthAccessParser:
    def parse_access_token(self, response: str) -> AccessTokenSchema:
        try:
            result = json.loads(response)
            return AccessTokenSchema(
                token=result["AuthenticationResult"]["IdToken"],
                expires_in=result["AuthenticationResult"]["ExpiresIn"],
            )
        except Exception as e:
            raise ParsingException(f"Cannot parse access token from response {e.args}") from e