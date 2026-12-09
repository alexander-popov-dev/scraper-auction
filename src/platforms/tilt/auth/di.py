from typing import Annotated

from dishka import Provider, provide, Scope, FromComponent
from redis.asyncio import Redis

from src.core.clients.browser.playwright.client import PlaywrightClient
from src.core.clients.browser.playwright.schemas import PlaywrightConfig
from src.core.clients.http.base import BaseHttpClient
from src.platforms.tilt.auth.access.parser import TiltAuthAccessParser
from src.platforms.tilt.auth.access.scraper import TiltAuthAccessScraper
from src.platforms.tilt.auth.refresh.parser import TiltAuthRefreshParser
from src.platforms.tilt.auth.refresh.scraper import TiltAuthRefreshScraper
from src.platforms.tilt.auth.service import TiltAuthService
from src.platforms.tilt.repositories.auth import TiltAuthRepository
from src.platforms.tilt.settings import TiltSettings


class TiltAuthProvider(Provider):
    """Wire the whole Tilt token flow: repository, scrapers and service."""

    # Repository
    @provide(scope=Scope.REQUEST)
    def get_auth_repository(self, redis_client: Annotated[Redis, FromComponent("auth")]) -> TiltAuthRepository:
        """Create the token repository on the auth Redis component."""
        return TiltAuthRepository(client=redis_client)

    # Access token
    @provide(scope=Scope.REQUEST)
    def get_auth_access_parser(self) -> TiltAuthAccessParser:
        """Create the Cognito access-token parser."""
        return TiltAuthAccessParser()

    @provide(scope=Scope.REQUEST)
    def get_auth_access_scraper(
            self,
            client: BaseHttpClient,
            settings: TiltSettings,
            parser: TiltAuthAccessParser,
    ) -> TiltAuthAccessScraper:
        """Create the HTTP exchange of refresh token for access token."""
        return TiltAuthAccessScraper(
            client=client,
            settings=settings,
            parser=parser,
        )

    # Refresh token
    @provide(scope=Scope.REQUEST)
    def get_auth_refresh_parser(self) -> TiltAuthRefreshParser:
        """Create the parser for the login response."""
        return TiltAuthRefreshParser()

    @provide(scope=Scope.REQUEST)
    def get_playwright_config(self, settings: TiltSettings) -> PlaywrightConfig:
        """Browser options for the login scenario (headed, own profile)."""
        return PlaywrightConfig(
                headless=False,
                user_data_dir=settings.user_data_dir,
                channel="chrome",
                context={"no_viewport": True},
                proxy=settings.proxy,
            )

    @provide(scope=Scope.REQUEST)
    def get_auth_refresh_scraper(
            self,
            client: PlaywrightClient,
            config: PlaywrightConfig,
            settings: TiltSettings,
            parser: TiltAuthRefreshParser,
    ) -> TiltAuthRefreshScraper:
        """Create the browser login scenario."""
        return TiltAuthRefreshScraper(
            client=client,
            config=config,
            settings=settings,
            parser=parser
        )

    # Service
    @provide(scope=Scope.REQUEST)
    def get_auth_service(
            self,
            auth_access_scraper: TiltAuthAccessScraper,
            auth_refresh_scraper: TiltAuthRefreshScraper,
            auth_repo: TiltAuthRepository,
    ) -> TiltAuthService:
        """Compose both scrapers and the repository into the auth service."""
        return TiltAuthService(
            auth_access_scraper=auth_access_scraper,
            auth_refresh_scraper=auth_refresh_scraper,
            auth_repo=auth_repo
        )
