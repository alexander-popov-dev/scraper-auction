from curl_cffi import AsyncSession
from curl_cffi.requests.exceptions import RequestException

from src.core.clients.curlcffi.schemas import CurlCffiConfig
from src.core.clients.base import BaseClient

from src.core.clients.exceptions import ClientSessionException, ClientRequestException
from src.core.clients.schemas import RequestSchema, ResponseSchema


class CurlCffiClient(BaseClient[CurlCffiConfig]):
    """curl_cffi-based implementation of :class:`BaseClient`.

    Uses TLS/browser impersonation through ``AsyncSession`` and exposes the
    same ``fetch()`` contract as any other transport.
    """

    def __init__(self, config: CurlCffiConfig | None = None) -> None:
        super().__init__(config or CurlCffiConfig())
        self._session: AsyncSession | None = None

    async def start(self) -> None:
        """Open the session if it is not already open (idempotent)."""
        if self._session is None:
            self._session = AsyncSession(
                proxy=self.config.proxy,
                impersonate=self.config.impersonate,
            )
            self.logger.info("Session initialized")

    async def close(self) -> None:
        """Close the session and drop the reference (idempotent)."""
        if self._session is not None:
            await self._session.close()

        self._session = None
        self.logger.info("Session closed")

    async def fetch(self, request_schema: RequestSchema) -> ResponseSchema:
        """Send one request and normalize the response.

        Args:
            request_schema: Transport-agnostic request description.

        Returns:
            ResponseSchema with status, headers, body and the original request.

        Raises:
            ClientSessionException: Session was not initialized.
            ClientRequestException: Empty response, status outside
                ``allow_statuses`` or a transport-level failure.
        """
        if self._session is None:
            raise ClientSessionException("Session not initialized")

        try:
            response = await self._session.request(**request_schema.to_kwargs())

            # curl_cffi may hand back None in edge cases; check before using it.
            if response is None:
                raise ClientRequestException(
                    message="Empty response",
                    url=request_schema.url
                )

            # Only whitelisted statuses count as a valid response.
            if response.status_code not in self.config.allow_statuses:
                raise ClientRequestException(
                    message="Invalid status code",
                    status=response.status_code,
                    url=request_schema.url
                )

        except RequestException as e:
            # Keep the original traceback; status is optional on transport errors.
            rsp = getattr(e, "response", None)
            raise ClientRequestException(
                message="Failed request",
                url=request_schema.url,
                status=getattr(rsp, "status_code", None),
            ) from e

        return ResponseSchema(
            url=response.url,
            status=response.status_code,
            body=response.text,
            headers=response.headers,
            request_schema=request_schema,
        )
