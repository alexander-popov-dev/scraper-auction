from loguru import logger

from src.core.logging.config import configure_logging
from src.core.logging.decorators import log_execution

from src.platforms.tilt.container import get_container
from src.platforms.tilt.dataset.service import TiltStreamDatasetService

configure_logging()
platform = "Tilt"


@log_execution
async def run_live_ended_streams_dataset_task() -> None:
    """Save live and ended streams (with their sales) to the database."""
    with logger.contextualize(platform=platform):
        async with get_container(entrypoint="dataset") as container:
            async with container() as scope:
                service = await scope.get(TiltStreamDatasetService)
                await service.get_live_and_ended_streams()
