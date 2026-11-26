from src.core.clients.schemas import ClientConfig


class CurlCffiConfig(ClientConfig):
    """curl_cffi-specific configuration.

    Attributes:
        impersonate: Browser/TLS profile used by curl_cffi.
    """

    impersonate: str = "chrome"
