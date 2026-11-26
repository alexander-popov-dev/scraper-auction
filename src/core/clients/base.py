from abc import ABC, abstractmethod
from typing import Self

from src.core.logging.mixin import LoggedMixin
from src.core.clients.schemas import RequestSchema, ResponseSchema, ClientConfig


class BaseClient[TConfig: ClientConfig](LoggedMixin, ABC):
    """Abstract base class for every client transport.

    Defines the single contract that all implementations must satisfy:
    ``start()``, ``close()`` and ``fetch()``. Services depend only on this
    contract, so swapping the transport (curl_cffi, a browser, a fake in
    tests) never requires changes outside the DI container.
    """

    def __init__(self, config: TConfig | None = None) -> None:
        super().__init__()
        self.config: ClientConfig = config or ClientConfig()

    async def __aenter__(self) -> Self:
        """Enter the async context manager: open the underlying session."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit the async context manager: release the underlying session."""
        await self.close()

    @abstractmethod
    async def start(self) -> None:
        """Create/open the underlying transport session.

        Implementations must be idempotent: calling this twice must not
        create a second session.
        """
        ...

    @abstractmethod
    async def close(self) -> None:
        """Close the underlying transport session and free its resources.

        Must be safe to call when the session was never opened or is
        already closed.
        """
        ...

    @abstractmethod
    async def fetch(self, request_schema: RequestSchema) -> ResponseSchema:
        """Perform a request and return a normalized response.

        Raises:
            ClientSessionException: The session is not initialized.
            ClientRequestException: The request failed or returned a status
                outside ``config.allow_statuses``.
        """
        ...
