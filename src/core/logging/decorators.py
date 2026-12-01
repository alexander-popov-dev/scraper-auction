import functools
import time

from src.core.logging.logger import get_logger


def log_execution(func):
    """Log the start, the finish and the duration of an async call."""

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        log = get_logger().bind(component=func.__qualname__)
        start = time.perf_counter()

        log.debug("Started")

        try:
            return await func(*args, **kwargs)
        finally:
            duration = round(time.perf_counter() - start, 3)
            log.debug("Finished in {}s", duration)

    return wrapper
