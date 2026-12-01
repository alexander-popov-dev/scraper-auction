from typing import Annotated

from dishka import Provider, provide, Scope, FromComponent
from redis.asyncio import Redis

from src.core.clients.curlcffi.client import CurlCffiClient
from src.platforms.tilt.auth.access.parser import TiltAuthAccessParser
from src.platforms.tilt.auth.access.scraper import TiltAuthAccessScraper
from src.platforms.tilt.auth.service import TiltAuthService
from src.platforms.tilt.repositories.auth import TiltAuthRepository
from src.platforms.tilt.settings import TiltSettings


class TiltAuthProvider(Provider):

    @provide(scope=Scope.REQUEST)
    def get_auth_repository(self, redis_client: Annotated[Redis, FromComponent("auth")]) -> TiltAuthRepository:
        return TiltAuthRepository(client=redis_client)

    @provide(scope=Scope.REQUEST)
    def get_auth_parser(self) -> TiltAuthAccessParser:
        return TiltAuthAccessParser()

    @provide(scope=Scope.REQUEST)
    def get_auth_scraper(
            self,
            client: CurlCffiClient,
            settings: TiltSettings,
            parser: TiltAuthAccessParser,
    ) -> TiltAuthAccessScraper:
        return TiltAuthAccessScraper(
            client=client,
            settings=settings,
            parser=parser,
        )

    @provide(scope=Scope.REQUEST)
    def get_auth_service(self, auth_scraper: TiltAuthAccessScraper, auth_repo: TiltAuthRepository) -> TiltAuthService:
        return TiltAuthService(
            auth_access_scraper=auth_scraper,
            auth_repo=auth_repo,
        )
