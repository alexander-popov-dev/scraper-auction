from src.core.exceptions import ExpectedException


class BasePlatformException(ExpectedException):
    """Root of the platform-specific error hierarchy."""


class PlatformPrefixException(BasePlatformException):
    """An auth repository was defined without a ``__prefix__``."""


class AccessTokenExpired(BasePlatformException):
    """No usable access token is stored (it must be renewed or logged in)."""


class RefreshTokenExpired(BasePlatformException):
    """The platform rejected the refresh token; a full login is required."""


class LoginFailedException(BasePlatformException):
    """The browser login scenario failed at one of its steps."""
