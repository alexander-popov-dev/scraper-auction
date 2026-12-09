from src.platforms.core.auth.base_auth import BaseAuthRepository


class TiltAuthRepository(BaseAuthRepository):
    """Store Tilt tokens under the ``tilt:`` key prefix."""

    __prefix__ = "tilt"
