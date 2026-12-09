from src.core.clients.schemas import HttpClientConfig


class CurlCffiConfig(HttpClientConfig):
    """curl_cffi-specific configuration.

    Attributes:
        impersonate: Browser/TLS profile used by curl_cffi.
    """

    impersonate: str = "chrome"
