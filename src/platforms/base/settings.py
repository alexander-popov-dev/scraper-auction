from typing import ClassVar

from src.settings import BaseProjectSettings


class BasePlatformSettings(BaseProjectSettings):
    """Settings shared by every platform entrypoint.

    Subclasses declare the platform identity as a ``ClassVar`` (it is not
    read from the environment, so it can never collide with an env var)
    and provide defaults for the auth tuning below.

    Attributes:
        platform: Display name of the platform (e.g. ``Tilt``); used in
            logs and Telegram alerts.
        renew_margin: Renew the token when it expires within this many
            seconds (default: 15 minutes).
        login_attempts: How many times the browser login is retried.
        login_retry_delay: Delay in seconds between login attempts.
    """

    platform: ClassVar[str]
    renew_margin: int
    login_attempts: int
    login_retry_delay: float

    @property
    def platform_key(self) -> str:
        """Lowercase platform name used as the key namespace (e.g. ``tilt``)."""
        return self.platform.lower()

    @property
    def apify_access_token_key(self) -> str:
        """Apify KV record key for the mirrored access token.

        The separator is ``_`` because Apify KV allows only
        ``a-zA-Z0-9!-_.'()`` in record keys — unlike Redis, where the
        same key uses ``:`` (e.g. ``tilt_access_token`` here,
        ``tilt:access_token`` in Redis).
        """
        return f"{self.platform_key}_access_token"
