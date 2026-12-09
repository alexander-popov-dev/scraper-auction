import sys
from functools import cache

from loguru import logger

from src.core.settings import get_settings


CONSOLE_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss:SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<green>{extra[platform]: <8}</green> | "
    "<cyan>{extra[component]: <25}</cyan> | "
    "<level>{message}</level> {extra[layer]}"
)


@cache
def configure_logging() -> None:
    """Configure the global loguru logger once for the whole process.

    Repeated calls are cached, so sinks are never duplicated.
    """
    settings = get_settings()
    logger.remove()
    logger.configure(extra={"platform": "", "component": "", "layer": ""})

    if settings.log_json:
        # Windows: default console encoding (cp1252) cannot encode
        # loguru's serialized JSON payload.
        sys.stdout.reconfigure(encoding="utf-8")
        logger.add(
            sys.stdout,
            level=settings.log_level,
            colorize=False,
            serialize=True,
            backtrace=False,
            diagnose=False,
        )
    else:
        logger.add(
            sys.stdout,
            level=settings.log_level,
            colorize=True,
            format=CONSOLE_FORMAT,
        )
