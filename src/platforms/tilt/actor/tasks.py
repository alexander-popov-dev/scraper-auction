from pprint import pprint

from loguru import logger

from src.core.logging.config import configure_logging
from src.core.logging.decorators import log_execution

from src.platforms.tilt.actor.service import TiltStreamActorService
from src.platforms.tilt.container import get_container

configure_logging()
platform = "Tilt"


@log_execution
async def run_live_streams_actor_task() -> list[dict]:
    """Return the live streams as flat records (and pretty-print them)."""
    with logger.contextualize(platform=platform):
        async with get_container(entrypoint="actor") as container:
            async with container() as scope:
                service = await scope.get(TiltStreamActorService)
                streams = await service.get_live_streams()
                pprint(streams, indent=4)
                pprint([s["stream_id"] for s in streams])
                return streams


@log_execution
async def run_stream_events_actor_task(stream_ids: list[str]) -> list[dict]:
    """Return the products sold in the given room(s) as flat records."""
    with logger.contextualize(platform=platform):
        async with get_container(entrypoint="actor") as container:
            async with container() as scope:
                service = await scope.get(TiltStreamActorService)
                events = await service.get_stream_events(stream_ids=stream_ids)
                pprint(events, indent=4)
                print(len(events))
                return events
