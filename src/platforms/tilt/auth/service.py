from tenacity import AsyncRetrying, stop_after_attempt, wait_fixed, retry_if_exception_type, RetryCallState

from src.platforms.core.auth.schemas import AuthSchema, AccessTokenSchema
from src.core.logging.mixin import LoggedMixin
from src.platforms.exceptions import RefreshTokenExpired, LoginFailedException
from src.platforms.tilt.auth.access.scraper import TiltAuthAccessScraper
from src.platforms.tilt.auth.refresh.scraper import TiltAuthRefreshScraper
from src.platforms.tilt.repositories.auth import TiltAuthRepository


class TiltAuthService(LoggedMixin):
    def __init__(
            self,
            auth_access_scraper: TiltAuthAccessScraper,
            auth_refresh_scraper: TiltAuthRefreshScraper,
            auth_repo: TiltAuthRepository,
            renew_margin: int = 900,          # обновлять, когда до конца осталось <= 15 минут
            login_attempts: int = 2,
            login_retry_delay: float = 10,
    ) -> None:
        self._auth_access_scraper = auth_access_scraper
        self._auth_refresh_scraper = auth_refresh_scraper
        self._auth_repo = auth_repo
        self._renew_margin = renew_margin
        self._login_attempts = login_attempts
        self._login_retry_delay = login_retry_delay

    async def ensure_access_token(self) -> AccessTokenSchema:
        token = await self._auth_repo.get_access_token()
        if token is not None and not token.expires_with(seconds=self._renew_margin):
            return token
        return await self.renew_access_token()

    async def renew_access_token(self) -> AccessTokenSchema:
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
            return access_token

    async def _login(self) -> AuthSchema:
        storage_state = await self._auth_repo.get_storage_state()
        auth = await self._login_with_retry(storage_state)

        if auth.storage_state is not None:
            await self._auth_repo.save_storage_state(auth.storage_state)
        await self._auth_repo.save_refresh_token(auth.refresh_token)
        await self._save_access_token(auth.access_token)
        return auth

    async def _login_with_retry(self, storage_state: dict | None) -> AuthSchema:
        retrying = AsyncRetrying(
            stop=stop_after_attempt(self._login_attempts),
            wait=wait_fixed(self._login_retry_delay),
            retry=retry_if_exception_type(LoginFailedException),
            before_sleep=self._log_login_retry,
            reraise=True,
        )
        return await retrying(self._auth_refresh_scraper.get_refresh_token, storage_state=storage_state)

    def _log_login_retry(self, state: RetryCallState) -> None:
        error = state.outcome.exception() if state.outcome else None
        self.logger.warning(f"Login attempt {state.attempt_number} failed: {error!r}")

    async def _save_access_token(self, access_token: AccessTokenSchema) -> None:
        await self._auth_repo.save_access_token(access_token=access_token, ttl=access_token.seconds_left())
