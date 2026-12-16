from src.core.clients.exceptions import ClientRequestException
from src.core.clients.http.base import BaseHttpClient
from src.core.clients.schemas import RequestSchema
from src.platforms.base.auth.schemas import AccessTokenSchema
from src.platforms.exceptions import RefreshTokenExpired
from src.platforms.tilt.auth.access.parser import TiltAuthAccessParser
from src.platforms.tilt.settings import TiltSettings


class TiltAuthAccessScraper:
    """Exchange a Tilt (Cognito) refresh token for a fresh access token.

    Pure HTTP, no browser involved: this is the cheap renewal path used
    on every token expiry.
    """
    def __init__(
            self,
            client: BaseHttpClient,
            settings: TiltSettings,
            parser: TiltAuthAccessParser
    ) -> None:
        self._client = client
        self._settings = settings
        self._parser = parser

    async def get_access_token(self, refresh_token: str) -> AccessTokenSchema:
        """Call Cognito's ``GetTokensFromRefreshToken``.

        Args:
            refresh_token: Token stored by the previous login.

        Raises:
            RefreshTokenExpired: Cognito answered 400, i.e. the refresh
                token is no longer valid and a full login is required.
        """
        headers = {
            "content-type": "application/x-amz-json-1.1",
            "x-amz-target": "AWSCognitoIdentityProviderService.GetTokensFromRefreshToken"
        }
        body = {
            "ClientId": self._settings.tilt_client_id.get_secret_value(),
            "RefreshToken": refresh_token,
        }
        request_schema = RequestSchema(
            method="POST",
            url=self._settings.auth_url,
            headers=headers,
            json_body=body
        )

        try:
            response = await self._client.fetch(request_schema)
        except ClientRequestException as e:
            if e.status == 400:
                raise RefreshTokenExpired("Refresh token invalid") from e
            raise

        return self._parser.parse_access_token(response=response.body)
