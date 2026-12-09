from dishka import Provider, Scope, provide

from src.core.clients.http.base import BaseHttpClient
from src.platforms.tilt.repositories.auth import TiltAuthRepository
from src.platforms.tilt.stream.graphql.parser import TiltStreamGraphQLParser
from src.platforms.tilt.stream.graphql.scraper import TiltStreamGraphQLScraper
from src.platforms.tilt.stream.services import TiltStreamService
from src.platforms.tilt.settings import TiltSettings


class TiltStreamProvider(Provider):
    """Wire the GraphQL scraper and the stream service."""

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
            auth_repo: TiltAuthRepository,
            stream_scraper: TiltStreamGraphQLScraper,
    ) -> TiltStreamService:
        """Compose the repository and the scraper into the stream service."""
        return TiltStreamService(
            auth_repo=auth_repo,
            stream_scraper=stream_scraper,
        )
