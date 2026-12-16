from apify_client import ApifyClientAsync
from dishka import Provider, provide, Scope

from src.core.apify.service import ApifyService
from src.core.apify.settings import get_apify_settings, ApifySettings


class ApifyProvider(Provider):

    @provide(scope=Scope.APP)
    def get_apify_settings(self) -> ApifySettings:
        return get_apify_settings()

    @provide(scope=Scope.APP)
    def get_apify_client(self, settings: ApifySettings) -> ApifyClientAsync:
        return ApifyClientAsync(token=settings.apify_api_token.get_secret_value())

    @provide(scope=Scope.APP)
    def get_apify_service(self, client: ApifyClientAsync) -> ApifyService:
        return ApifyService(client=client)
