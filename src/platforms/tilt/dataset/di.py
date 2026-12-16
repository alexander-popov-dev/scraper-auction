from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.clients.http.curlcffi.schemas import CurlCffiConfig
from src.core.telegram.manager import TelegramManager
from src.platforms.base.auth.protocols import AccessTokenProtocol
from src.platforms.tilt.auth.repository import TiltAuthRepository
from src.platforms.tilt.scrapers.repositories import SellerRepository, StreamRepository, EventRepository, ErrorRepository
from src.platforms.tilt.scrapers.service import TiltStreamCoreService
from src.platforms.tilt.dataset.service import TiltStreamDatasetService
from src.platforms.tilt.settings import TiltSettings


class TiltStreamDatasetProvider(Provider):
    """Wire the per-session repositories and the dataset service."""

    @provide(scope=Scope.REQUEST)
    def get_access_token_protocol(self, auth_repo: TiltAuthRepository) -> AccessTokenProtocol:
        """Expose the Redis-backed token repository as the read protocol."""
        return auth_repo

    @provide(scope=Scope.REQUEST)
    def get_tilt_seller_repo(self, session: AsyncSession) -> SellerRepository:
        """Create the seller repository bound to the request's session."""
        return SellerRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def get_tilt_stream_repo(self, session: AsyncSession) -> StreamRepository:
        """Create the stream repository bound to the request's session."""
        return StreamRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def get_tilt_event_repo(self, session: AsyncSession) -> EventRepository:
        """Create the event repository bound to the request's session."""
        return EventRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def get_tilt_error_repo(self, session: AsyncSession) -> ErrorRepository:
        """Create the error repository bound to the request's session."""
        return ErrorRepository(session=session)

    @provide(scope=Scope.REQUEST)
    def get_tilt_stream_dataset_service(
            self,
            seller_repo: SellerRepository,
            stream_repo: StreamRepository,
            event_repo: EventRepository,
            error_repo: ErrorRepository,
            tilt_stream_core_service: TiltStreamCoreService,
            notificator: TelegramManager
    ) -> TiltStreamDatasetService:
        """Compose the repositories, core service and notifier."""
        return TiltStreamDatasetService(
            seller_repo=seller_repo,
            stream_repo=stream_repo,
            event_repo=event_repo,
            error_repo=error_repo,
            tilt_stream_core_service=tilt_stream_core_service,
            notificator=notificator
        )


class TiltDatasetHttpConfigProvider(Provider):
    """Expose the HTTP config used by the dataset entrypoint."""

    @provide(scope=Scope.APP)
    def get_dataset_http_config(self, settings: TiltSettings) -> CurlCffiConfig:
        """Route dataset requests through the platform proxy, if any."""
        return CurlCffiConfig(proxy=settings.tilt_proxy)