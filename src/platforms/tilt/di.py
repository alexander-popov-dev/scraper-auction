from dishka import Provider, provide, Scope

from src.platforms.tilt.auth.service import TiltAuthService
from src.platforms.tilt.stream.services import TiltStreamService
from src.platforms.tilt.service import TiltService
from src.platforms.tilt.settings import TiltSettings, get_tilt_settings


class TiltProvider(Provider):
    """Expose Tilt settings and the ``TiltService`` facade."""

    @provide(scope=Scope.APP)
    def get_tilt_settings(self) -> TiltSettings:
        """Build the cached Tilt settings singleton."""
        return get_tilt_settings()

    @provide(scope=Scope.REQUEST)
    def get_tilt_service(
            self,
            auth_service: TiltAuthService,
            stream_service: TiltStreamService
    ) -> TiltService:
        """Compose the auth and stream services into the facade."""
        return TiltService(auth_service=auth_service, stream_service=stream_service)
