class ExpectedException(Exception):
    """Base class for failures that are part of normal, expected flow.

    Handlers log these at a lower level than unexpected errors (see
    ``log_failure``), so a rejected token or a blocked request does not
    look like a crash.
    """


class ScrapingException(ExpectedException):
    """A scraping request failed (platform returned an error payload)."""


class ParsingException(ExpectedException):
    """The platform responded, but the payload could not be parsed."""


class ScrapingBlockedException(ScrapingException):
    """The platform refused the request (anti-bot / rate limit)."""
