from src.core.clients.base import BaseClient
from src.core.clients.schemas import RequestSchema
from src.platforms.exceptions import RetryRequestException
from src.platforms.tilt.auth.access.parser import TiltAuthAccessParser
from src.platforms.tilt.auth.schemas import AccessTokenSchema
from src.platforms.tilt.settings import TiltSettings


class TiltAuthAccessScraper:
    def __init__(
            self,
            client: BaseClient,
            settings: TiltSettings,
            parser: TiltAuthAccessParser
    ) -> None:
        self._client = client
        self._settings = settings
        self._parser = parser

    async def get_access_token(self, refresh_token: str) -> AccessTokenSchema:

        headers = {
            "content-type": "application/x-amz-json-1.1",
            "x-amz-target": "AWSCognitoIdentityProviderService.GetTokensFromRefreshToken"
        }
        body = {
            "ClientId": self._settings.client_id,
            "RefreshToken": refresh_token,
        }
        request_schema = RequestSchema(
            method="POST",
            url=self._settings.auth_url,
            headers=headers,
            json_body=body
        )

        try:
            result = await self._client.fetch(request_schema)
            return self._parser.parse_access_token(response=result.body)
        except RetryRequestException as e:
                raise

        raise e
