from dishka import Provider, Scope, provide

from src.core.apify.service import ApifyService
from src.core.apify.settings import ApifySettings
from src.core.clients.http.curlcffi.schemas import CurlCffiConfig
from src.core.telegram.manager import TelegramManager
from src.platforms.base.auth.apify_auth import ApifyAccessTokenRepository
from src.platforms.base.auth.protocols import AccessTokenProtocol
from src.platforms.tilt.actor.service import TiltStreamActorService
from src.platforms.tilt.scrapers.service import TiltStreamCoreService
from src.platforms.tilt.settings import TiltSettings


class TiltStreamActorProvider(Provider):
    """Wire the core service and the actor-facing service."""

    @provide(scope=Scope.REQUEST)
    def get_apify_repo(
            self,
            apify_service: ApifyService,
            apify_settings: ApifySettings,
            tilt_settings: TiltSettings,
    ) -> AccessTokenProtocol:
        """Read tokens from the Apify KV mirror (the actor has no Redis)."""
        return ApifyAccessTokenRepository(
            service=apify_service,
            store_id=apify_settings.apify_store_id,
            token_key=tilt_settings.apify_access_token_key
        )

    @provide(scope=Scope.REQUEST)
    def get_tilt_stream_actor_service(
            self,
            core_service: TiltStreamCoreService,
            notificator: TelegramManager
    ) -> TiltStreamActorService:
        """Compose the core service and the notifier."""
        return TiltStreamActorService(
            tilt_core_stream_service=core_service,
            notificator=notificator
        )


class TiltActorHttpConfigProvider(Provider):
    """Expose the HTTP config used by the actor entrypoint."""

    @provide(scope=Scope.APP)
    def get_actor_http_config(self, apify_settings: ApifySettings) -> CurlCffiConfig:
        """Route actor requests through the Apify proxy."""
        return CurlCffiConfig(proxy=apify_settings.apify_proxy.get_secret_value())
