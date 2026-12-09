from abc import ABC

from src.core.logging.mixin import LoggedMixin
from src.core.clients.schemas import ClientConfig


class BaseClient[TConfig: ClientConfig](LoggedMixin, ABC):
    """Abstract base class for every client transport.

    Holds the transport configuration and provides a logger bound to the
    concrete class name. The request/response contract itself is defined
    by the specialised bases (``BaseHttpClient.fetch()`` for HTTP), so
    swapping a transport (curl_cffi, a browser, a fake in tests) never
    requires changes outside the DI container.
    """

    def __init__(self, config: TConfig | None = None) -> None:
        super().__init__()
        self.config: TConfig = config or ClientConfig()
