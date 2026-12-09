from typing import AsyncIterator

from dishka import Provider, provide, Scope

from src.core.clients.browser.playwright.client import PlaywrightClient
from src.core.clients.browser.playwright.schemas import PlaywrightConfig
from src.core.clients.http.base import BaseHttpClient
from src.core.clients.http.curlcffi.client import CurlCffiClient
from src.core.notification.telegram import TelegramManager
from src.core.settings import BaseProjectSettings, get_settings


class BaseSettingsProvider(Provider):
    """Expose the root project settings at application scope."""

    @provide(scope=Scope.APP)
    def get_settings(self) -> BaseProjectSettings:
        """Build the cached settings singleton."""
        return get_settings()


class TelegramProvider(Provider):
    """Expose a Telegram notifier bound to the current request scope."""

    @provide(scope=Scope.REQUEST)
    async def get_telegram_notificator(
            self,
            client: BaseHttpClient,
            settings: BaseProjectSettings
    ) -> TelegramManager:
        """Create a notifier backed by the request's HTTP client."""
        return TelegramManager(
            client=client,
            settings=settings,
        )


class ClientProvider(Provider):
    """Expose the HTTP and browser transports.

    The HTTP client is request-scoped so every request gets a fresh
    session, while the Playwright runtime is application-scoped and is
    stopped exactly once when the container closes.
    """

    @provide(scope=Scope.REQUEST, provides=BaseHttpClient)
    async def get_curl_cffi_client(self) -> CurlCffiClient:
        """Create a fresh HTTP client for the current request."""
        return CurlCffiClient()

    @provide(scope=Scope.APP)
    async def get_playwright_client(self) -> AsyncIterator[PlaywrightClient]:
        """Start Playwright for the app and stop it when it closes."""
        client = PlaywrightClient()
        try:
            yield client
        finally:
            await client.stop()
