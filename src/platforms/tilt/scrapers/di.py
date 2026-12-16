from dishka import Provider, Scope, provide

from src.core.clients.http.base import BaseHttpClient
from src.platforms.base.auth.protocols import AccessTokenProtocol
from src.platforms.tilt.scrapers.stream.graphql.parser import TiltStreamGraphQLParser
from src.platforms.tilt.scrapers.stream.graphql.scraper import TiltStreamGraphQLScraper
from src.platforms.tilt.settings import TiltSettings
from src.platforms.tilt.scrapers.service import TiltStreamCoreService


class TiltStreamCoreProvider(Provider):
    """Wire the GraphQL scraper and the core stream service."""

    @provide(scope=Scope.REQUEST)
    def get_tilt_graphql_parser(self, settings: TiltSettings) -> TiltStreamGraphQLParser:
        """Create the GraphQL payload parser."""
        return TiltStreamGraphQLParser(settings=settings)

    @provide(scope=Scope.REQUEST)
    def get_tilt_graphql_scraper(
            self,
            client: BaseHttpClient,
            settings: TiltSettings,
            stream_parser: TiltStreamGraphQLParser,
    ) -> TiltStreamGraphQLScraper:
        """Create the scraper that queries Tilt's GraphQL API."""
        return TiltStreamGraphQLScraper(
            client=client,
            settings=settings,
            stream_parser=stream_parser,
        )

    @provide(scope=Scope.REQUEST)
    def get_tilt_stream_service(
            self,
            access_token_protocol: AccessTokenProtocol,
            stream_scraper: TiltStreamGraphQLScraper,
    ) -> TiltStreamCoreService:
        """Compose the token repository and the scraper into the core service."""
        return TiltStreamCoreService(
            access_token_protocol=access_token_protocol,
            stream_scraper=stream_scraper,
        )
