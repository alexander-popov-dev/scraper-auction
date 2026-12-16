from loguru import logger

from src.core.logging.config import configure_logging


def get_logger():
    """Return the shared global loguru logger, configured on first use."""
    configure_logging()
    return logger
