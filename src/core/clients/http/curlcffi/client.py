from curl_cffi import AsyncSession
from curl_cffi.requests.exceptions import RequestException

from src.core.clients.http.base import BaseHttpClient
from src.core.clients.http.curlcffi.schemas import CurlCffiConfig

from src.core.clients.exceptions import ClientSessionException, RetryableRequestException
from src.core.clients.schemas import RequestSchema, ResponseSchema


class CurlCffiClient(BaseHttpClient[CurlCffiConfig]):
    """HTTP transport backed by curl_cffi (TLS/browser impersonation).

    Each attempt opens a short-lived session, so no cookies are carried
    over between requests; the config supplies proxy and impersonation.
    """

    def __init__(self, config: CurlCffiConfig | None = None) -> None:
        super().__init__(config or CurlCffiConfig())

    async def _send(self, request_schema: RequestSchema) -> ResponseSchema:
        """Perform one request, mapping transport errors to retries."""
        try:
            async with AsyncSession(
                proxy=self.config.proxy,
                impersonate=self.config.impersonate,
            ) as session:
                response = await session.request(**request_schema.to_kwargs())
                return ResponseSchema(
                    url=response.url,
                    status=response.status_code,
                    body=response.text,
                    headers=dict(response.headers),
                    request_schema=request_schema,
                )
        except RequestException as e:
            raise RetryableRequestException(message="Network error", url=request_schema.url) from e
