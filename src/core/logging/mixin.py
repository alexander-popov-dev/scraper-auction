from functools import cached_property

from src.core.logging.errors import log_failure
from src.core.logging.logger import get_logger


class LoggedMixin:
    """Give every class a logger bound to its component name."""

    __log_layer__: str | None = None
    """Optional layer tag (e.g. ``scraper``) added to every log record."""

    @cached_property
    def logger(self):
        """A loguru logger bound to the class name and the optional layer."""
        context = {
            "component": self.__class__.__name__,
        }

        if self.__log_layer__:
            context["layer"] = self.__log_layer__

        return get_logger().bind(**context)

    def log_failure(self, message: str, exc: BaseException) -> None:
        """Log ``exc`` through this class' logger (see ``log_failure``)."""
        log_failure(self.logger, message, exc)
