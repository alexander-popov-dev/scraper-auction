import functools
import time

from src.core.logging.errors import log_failure
from src.core.logging.logger import get_logger


def log_execution(func):
    """Log the start, the finish and the duration of an async call."""

    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        log = get_logger().bind(component=func.__qualname__)
        start = time.perf_counter()

        log.info("Started")

        try:
            return await func(*args, **kwargs)
        finally:
            duration = round(time.perf_counter() - start, 3)
            log.info("Finished in {}s", duration)

    return wrapper


def log_failures(message: str, *, reraise: bool = False):
    """Log any exception raised by an async function.

    Args:
        message: Context added to the failure report.
        reraise: Re-raise the exception after logging it. When ``False``
            the wrapper swallows the error and returns ``None``.
    """

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as exc:
                log_failure(get_logger().bind(component=func.__qualname__), message, exc)
                if reraise:
                    raise
        return wrapper
    return decorator