from loguru import logger

from src.core.logging.config import configure_logging
from src.core.logging.decorators import log_execution
from src.platforms.base.auth.service import BaseAuthService
from src.platforms.tilt.container import get_container

configure_logging()
platform = "Tilt"


@log_execution
async def run_access_token_task() -> None:
    """Ensure a fresh access token exists (logs in if there is none)."""
    with logger.contextualize(platform=platform):
        async with get_container(entrypoint="auth") as container:
            async with container() as scope:
                service = await scope.get(BaseAuthService)
                await service.get_access_token()
