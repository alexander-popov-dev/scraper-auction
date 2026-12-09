from tenacity import AsyncRetrying, stop_after_attempt, wait_fixed, retry_if_exception_type, RetryCallState

from src.platforms.core.auth.schemas import AuthSchema, AccessTokenSchema
from src.core.logging.mixin import LoggedMixin
from src.platforms.exceptions import RefreshTokenExpired, LoginFailedException
from src.platforms.tilt.auth.access.scraper import TiltAuthAccessScraper
from src.platforms.tilt.auth.refresh.scraper import TiltAuthRefreshScraper
from src.platforms.tilt.repositories.auth import TiltAuthRepository


class TiltAuthService(LoggedMixin):
    """Obtain and renew Tilt tokens, logging in through the browser if needed.

    Renewal path: reuse the cached access token while it is fresh enough,
    otherwise exchange the refresh token for a new one. When the refresh
    token is missing or rejected, fall back to the full browser login.

    Args:
        auth_access_scraper: Exchanges a refresh token for an access token.
        auth_refresh_scraper: Runs the browser login scenario.
        auth_repo: Token storage shared with the rest of the app.
        renew_margin: Renew the token when it expires within this many
            seconds (default: 15 minutes).
        login_attempts: How many times the browser login is retried.
        login_retry_delay: Delay in seconds between login attempts.
    """
    def __init__(
            self,
            auth_access_scraper: TiltAuthAccessScraper,
            auth_refresh_scraper: TiltAuthRefreshScraper,
            auth_repo: TiltAuthRepository,
            renew_margin: int = 900,
            login_attempts: int = 2,
            login_retry_delay: float = 10,
    ) -> None:
        self._auth_access_scraper = auth_access_scraper
        self._auth_refresh_scraper = auth_refresh_scraper
        self._auth_repo = auth_repo
        self._renew_margin = renew_margin
        self._login_attempts = login_attempts
        self._login_retry_delay = login_retry_delay

    async def get_access_token(self) -> AccessTokenSchema:
        """Return a still-fresh access token, renewing it when necessary."""
        token = await self._auth_repo.get_access_token()
        if token is not None and not token.expires_with(seconds=self._renew_margin):
            self.logger.info(f"Retrieving access token from cache expires left: {token.time_left()}")
            return token
        return await self.renew_access_token()

    async def renew_access_token(self) -> AccessTokenSchema:
        """Renew the access token under a lock.

        The lock keeps concurrent workers from refreshing (and possibly
        logging in) at the same time. A missing refresh token, or one the
        platform rejects, triggers a fresh browser login.
        """
        self.logger.info('Renewing access token started')
        async with self._auth_repo.renew_lock():
            refresh_token = await self._auth_repo.get_refresh_token()
            if refresh_token is None:
                self.logger.info("Refresh token not found, logging in")
                return (await self._login()).access_token

            try:
                access_token = await self._auth_access_scraper.get_access_token(refresh_token=refresh_token.token)
            except RefreshTokenExpired:
                self.logger.info("Refresh token rejected, logging in again")
                await self._auth_repo.delete_refresh_token()
                return (await self._login()).access_token

            await self._save_access_token(access_token)
            self.logger.info('Renewing access token completed')
            return access_token

    async def _login(self) -> AuthSchema:
        """Run the login scenario and persist everything it returns."""
        auth = await self._login_with_retry()

        if auth.storage_state is not None:
            await self._auth_repo.save_storage_state(storage_state=auth.storage_state)
        await self._auth_repo.save_refresh_token(refresh_token=auth.refresh_token)
        await self._save_access_token(access_token=auth.access_token)
        return auth

    async def _login_with_retry(self) -> AuthSchema:
        """Retry the browser login on ``LoginFailedException`` only.

        Any other error (e.g. a timeout while waiting for the token) is
        propagated to the caller immediately.
        """
        retrying = AsyncRetrying(
            stop=stop_after_attempt(self._login_attempts),
            wait=wait_fixed(self._login_retry_delay),
            retry=retry_if_exception_type(LoginFailedException),
            before_sleep=self._log_login_retry,
            reraise=True,
        )
        return await retrying(self._auth_refresh_scraper.get_refresh_token)

    def _log_login_retry(self, state: RetryCallState) -> None:
        """Report a failed login attempt before the next retry sleeps."""
        error = state.outcome.exception() if state.outcome else None
        self.logger.warning(f"Login attempt {state.attempt_number} failed: {error!r}")

    async def _save_access_token(self, access_token: AccessTokenSchema) -> None:
        """Store the token with a TTL matching its real lifetime."""
        await self._auth_repo.save_access_token(access_token=access_token, ttl=access_token.seconds_left())
