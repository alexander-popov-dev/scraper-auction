from datetime import UTC, datetime

from loguru import logger
from tenacity import AsyncRetrying, RetryCallState, retry_if_exception_type, stop_after_attempt, wait_fixed

from src.core.apify.service import ApifyService
from src.core.logging.errors import format_failure, log_failure
from src.core.logging.mixin import LoggedMixin
from src.core.telegram.manager import TelegramManager
from src.platforms.base.auth.base_auth import BaseAuthRepository
from src.platforms.base.auth.protocols import AccessTokenScraperProtocol, RefreshTokenScraperProtocol
from src.platforms.base.auth.schemas import AccessTokenSchema, AuthSchema
from src.platforms.base.settings import BasePlatformSettings
from src.platforms.exceptions import LoginFailedException, RefreshTokenExpired


class BaseAuthService(LoggedMixin):
    """Obtain and renew platform tokens, logging in through the browser if needed.

    Renewal path: reuse the cached access token while it is fresh enough,
    otherwise exchange the refresh token for a new one. When the refresh
    token is missing or rejected, fall back to the full browser login.

    Every token handed out is mirrored into an Apify key-value store under
    ``<platform>_access_token`` (e.g. ``tilt_access_token``), so entrypoints
    without Redis (the actor) can read it back. The mirror write is
    idempotent and runs on every call; a failed write alerts but never
    fails the run, because Redis stays the source of truth and the next
    tick retries the mirror. Apify KV forbids ``:`` in record keys, which
    is why the mirror key uses ``_`` while the Redis key keeps ``:``.

    Args:
        auth_access_scraper: Exchanges a refresh token for an access token.
        auth_refresh_scraper: Runs the browser login scenario.
        auth_repo: Token storage shared with the rest of the app.
        notificator: Telegram notifier for failure reports.
        apify_service: Writes the key-value mirror the actor reads from.
        apify_store_id: Id of that Apify key-value store.
        settings: Platform settings: display name used in logs and
            Telegram alerts, the KV record key (``apify_access_token_key``)
            and the renewal/login tuning (``renew_margin``,
            ``login_attempts``, ``login_retry_delay``).
    """

    def __init__(
            self,
            auth_access_scraper: AccessTokenScraperProtocol,
            auth_refresh_scraper: RefreshTokenScraperProtocol,
            auth_repo: BaseAuthRepository,
            notificator: TelegramManager,
            apify_service: ApifyService,
            apify_store_id: str,
            settings: BasePlatformSettings
    ) -> None:
        self._auth_access_scraper = auth_access_scraper
        self._auth_refresh_scraper = auth_refresh_scraper
        self._auth_repo = auth_repo
        self._notificator = notificator
        self._apify_service = apify_service
        self._apify_store_id = apify_store_id
        self._settings = settings

    async def get_access_token(self) -> AccessTokenSchema:
        """Return a still-fresh access token, renewing it when necessary.

        The token is mirrored into the Apify key-value store on every
        call, so the actor's copy stays at most one tick behind Redis.
        """
        try:
            token = await self._auth_repo.get_access_token()
            if token is not None and not token.expires_with(seconds=self._settings.renew_margin):
                self.logger.info(f"Retrieving access token from cache expires left: {token.time_left()}")
                await self._push_access_token(access_token=token)
                return token
            return await self.renew_access_token()

        except Exception as e:
            msg = "Renewing access token failed with exception"
            log_failure(logger=logger, message=msg, exc=e)
            await self._notificator.send_error(
                platform=self._settings.platform,
                message=format_failure(message=msg, exc=e, limit=3500)
            )
            raise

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

            await self._save_access_token(access_token=access_token)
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
        """Store the token in Redis (TTL = real lifetime), then mirror it."""
        await self._auth_repo.save_access_token(access_token=access_token, ttl=access_token.seconds_left())
        await self._push_access_token(access_token=access_token)

    async def _push_access_token(self, access_token: AccessTokenSchema) -> None:
        """Mirror the token into the Apify key-value store.

        The record is keyed ``<platform>_access_token`` (from
        ``settings.apify_access_token_key``) so platforms never overwrite
        each other, and carries ``issued_at`` next to the token fields
        (the store has no TTL). A failure is logged and alerted but
        swallowed: Redis stays the source of truth and the next tick
        retries the mirror.
        """
        try:
            await self._apify_service.save_value(
                key=self._settings.apify_access_token_key,
                value={
                    **access_token.model_dump(mode="json"),
                    "issued_at": datetime.now(UTC).isoformat(),
                },
                store_id=self._apify_store_id,
            )
        except Exception as e:
            msg = "Pushing access token to Apify KV failed with exception"
            log_failure(logger=logger, message=msg, exc=e)
            await self._notificator.send_error(
                platform=self._settings.platform,
                message=format_failure(msg, e, limit=3500)
            )
