"""Single assembly point for every Tilt entrypoint container.

Adding a provider means editing the ``_ENTRYPOINTS`` table below —
never a per-entrypoint file, so a forgotten provider is impossible.
"""

from dishka import Provider, make_async_container

from src.core.apify.di import ApifyProvider
from src.core.containers import get_base_providers
from src.core.di import PlaywrightClientProvider
from src.database.redis.di import RedisAuthDBProvider
from src.platforms.base.entrypoints import Entrypoint
from src.platforms.tilt.di import TiltSettingsProvider
from src.platforms.tilt.scrapers.di import TiltStreamCoreProvider
from src.platforms.tilt.auth.di import TiltAuthProvider, TiltAuthHttpConfigProvider, TiltAuthFlowProvider
from src.platforms.tilt.actor.di import TiltStreamActorProvider, TiltActorHttpConfigProvider
from src.platforms.tilt.dataset.di import TiltStreamDatasetProvider, TiltDatasetHttpConfigProvider
from src.database.postgres.di import PostgresProvider

_ENTRYPOINTS: dict[Entrypoint, tuple[type[Provider], ...]] = {
    "auth": (
        TiltAuthHttpConfigProvider, TiltSettingsProvider, TiltAuthProvider, TiltAuthFlowProvider,
        ApifyProvider, PlaywrightClientProvider, RedisAuthDBProvider
    ),
    "actor": (
        TiltActorHttpConfigProvider, TiltSettingsProvider, TiltStreamCoreProvider, TiltStreamActorProvider,
        ApifyProvider
    ),
    "dataset": (
        TiltDatasetHttpConfigProvider, TiltSettingsProvider, TiltAuthProvider,
        TiltStreamCoreProvider, TiltStreamDatasetProvider,
        PostgresProvider, RedisAuthDBProvider
    ),
}


def get_container(entrypoint: Entrypoint):
    """Build a fresh container for the given entrypoint.

    Dishka validates the whole dependency graph eagerly, so a missing
    factory raises here, at container construction, not mid-run.
    """
    extra = _ENTRYPOINTS[entrypoint]
    return make_async_container(*(p() for p in (*get_base_providers(), *extra)))
