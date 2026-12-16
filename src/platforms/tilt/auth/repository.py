from src.platforms.base.auth.base_auth import BaseAuthRepository
from src.platforms.tilt.settings import get_tilt_settings

settings = get_tilt_settings()


class TiltAuthRepository(BaseAuthRepository):
    """Store Tilt tokens under the ``tilt:`` key prefix."""

    __prefix__ = settings.platform_key
