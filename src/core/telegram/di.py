from typing import Annotated

from dishka import Provider, Scope, FromComponent, provide

from src.core.clients.http.base import BaseHttpClient
from src.core.clients.http.curlcffi.client import CurlCffiClient
from src.core.clients.http.curlcffi.schemas import CurlCffiConfig
from src.core.telegram.manager import TelegramManager
from src.core.telegram.settings import get_telegram_settings, TelegramSettings


class TelegramClientProvider(Provider):
    component = "telegram"

    @provide(scope=Scope.REQUEST, provides=BaseHttpClient)
    def get_telegram_client_provider(self):
        return CurlCffiClient(config=CurlCffiConfig())


class TelegramProvider(Provider):
    """Expose a Telegram notifier bound to the current request scope."""

    @provide(scope=Scope.APP)
    def get_telegram_settings(self) -> TelegramSettings:
        return get_telegram_settings()

    @provide(scope=Scope.REQUEST)
    async def get_telegram_manager(
            self,
            client: Annotated[BaseHttpClient, FromComponent("telegram")],
            settings: TelegramSettings
    ) -> TelegramManager:
        """Create a notifier backed by the request's HTTP client."""
        return TelegramManager(
            client=client,
            settings=settings,
        )
