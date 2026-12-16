from dishka import Provider, Scope, provide

from src.platforms.tilt.settings import TiltSettings, get_tilt_settings


class TiltSettingsProvider(Provider):
    """Expose the cached Tilt settings singleton at application scope."""

    @provide(scope=Scope.APP)
    def get_tilt_settings(self) -> TiltSettings:
        """Build the cached Tilt settings singleton."""
        return get_tilt_settings()
