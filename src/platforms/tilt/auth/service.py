import asyncio

from src.core.logging.mixin import LoggedMixin
from src.platforms.exceptions import RefreshTokenExpired
from src.platforms.tilt.auth.access.scraper import TiltAuthAccessScraper
from src.platforms.tilt.auth.refresh.scraper import TiltAuthRefreshScraper
from src.platforms.tilt.repositories.auth import TiltAuthRepository


class TiltAuthService(LoggedMixin):
    def __init__(self,
                 auth_access_scraper: TiltAuthAccessScraper,
                 auth_refresh_scraper: TiltAuthRefreshScraper,
                 auth_repo: TiltAuthRepository,
                 ) -> None:
        self._auth_access_scraper = auth_access_scraper
        self._auth_refresh_scraper = auth_refresh_scraper
        self._auth_repo = auth_repo
        self._lock = asyncio.Lock()

    async def get_access_token(self, invalid_token: str | None = None) -> str:
        async with self._lock:
            token = await self._auth_repo.get_access_token()
            if token and invalid_token != token:
                return token
            return await self._renew_access_token()

    async def _renew_access_token(self) -> str:
        refresh_token = await self._auth_repo.get_refresh_token()
        if refresh_token is None:
            refresh_token = await self._renew_refresh_token()
        try:
            access_token = await self._auth_access_scraper.get_access_token(refresh_token=refresh_token)
        except RefreshTokenExpired:
            self.logger.info("Refresh token rejected, logging in again")
            await self._auth_repo.delete_refresh_token()
            refresh_token = await self._renew_refresh_token()
            access_token = await self._auth_access_scraper.get_access_token(refresh_token=refresh_token)

        await self._auth_repo.save_access_token(
            access_token=access_token.token,
            expires_in=access_token.expires_in - 60,
        )
        return access_token.token


    async def _renew_refresh_token(self) -> str:
        storage_state = await self._auth_repo.get_storage_state()
        refresh_token = await self._auth_refresh_scraper.get_refresh_token(storage_state=storage_state)

        if refresh_token.storage_state:
            await self._auth_repo.save_storage_state(storage_state=refresh_token.storage_state)
        await self._auth_repo.save_refresh_token(refresh_token=refresh_token.token)

        return refresh_token.token
