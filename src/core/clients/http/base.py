from abc import ABC, abstractmethod

from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential_jitter, retry_if_exception_type

from src.core.clients.exceptions import RetryableRequestException, ClientRequestException
from src.core.clients.base import BaseClient
from src.core.clients.schemas import RequestSchema, ResponseSchema, HttpClientConfig


class BaseHttpClient[TConfig: HttpClientConfig](BaseClient[TConfig], ABC):
    """HTTP transport with a retry pipeline.

    ``fetch()`` wraps the concrete ``_send()`` with exponential backoff:
    transient failures are retried up to ``retry_attempts`` times, while
    unexpected statuses are raised as ``ClientRequestException``.
    """

    async def fetch(self, request_schema: RequestSchema) -> ResponseSchema:
        """Send a request, retrying transient failures.

        Args:
            request_schema: Transport-agnostic description of the request.

        Returns:
            The validated response.

        Raises:
            ClientRequestException: The final attempt failed.
        """
        retrying = AsyncRetrying(
            stop=stop_after_attempt(self.config.retry_attempts),
            wait=wait_exponential_jitter(max=10),
            retry=retry_if_exception_type(RetryableRequestException),
            reraise=True,
        )
        return await retrying(self._attempt, request_schema)

    async def _attempt(self, request_schema: RequestSchema) -> ResponseSchema:
        """Perform a single attempt and validate its response."""
        return self._check(await self._send(request_schema))

    def _check(self, response: ResponseSchema) -> ResponseSchema:
        """Turn retryable statuses into retries and the rest into errors."""
        if response.status in self.config.retry_statuses:
            raise RetryableRequestException("Retryable status", url=response.url, status=response.status)
        if response.status >= 400:
            raise ClientRequestException("Request failed", url=response.url, status=response.status)
        return response

    @abstractmethod
    async def _send(self, request_schema: RequestSchema) -> ResponseSchema:
        """Perform the actual request; implemented by each transport."""
        ...
