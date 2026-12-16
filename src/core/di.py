from typing import AsyncIterator

from dishka import Provider, provide, Scope

from src.core.clients.browser.playwright.client import PlaywrightClient
from src.core.clients.http.base import BaseHttpClient
from src.core.clients.http.curlcffi.client import CurlCffiClient
from src.core.clients.http.curlcffi.schemas import CurlCffiConfig
from src.settings import BaseProjectSettings, get_settings


class BaseSettingsProvider(Provider):
    """Expose the root project settings at application scope."""

    @provide(scope=Scope.APP)
    def get_settings(self) -> BaseProjectSettings:
        """Build the cached settings singleton."""
        return get_settings()


class CurlCffiClientProvider(Provider):
    """Expose the HTTP and browser transports.

    The HTTP client is request-scoped so every request gets a fresh
    session, while the Playwright runtime is application-scoped and is
    stopped exactly once when the container closes.
    """

    @provide(scope=Scope.REQUEST, provides=BaseHttpClient)
    async def get_curl_cffi_client(self, config: CurlCffiConfig) -> CurlCffiClient:
        """Create a fresh HTTP client for the current request."""
        return CurlCffiClient(config=config)


class PlaywrightClientProvider(Provider):
    @provide(scope=Scope.APP)
    async def get_playwright_client(self) -> AsyncIterator[PlaywrightClient]:
        """Start Playwright for the app and stop it when it closes."""
        client = PlaywrightClient()
        try:
            yield client
        finally:
            await client.stop()
