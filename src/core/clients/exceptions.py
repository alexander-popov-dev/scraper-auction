class BaseClientException(Exception):
    """Root of the client error hierarchy."""

    pass


class ClientSessionException(BaseClientException):
    """Raised when a request is attempted before the session is opened."""

    pass


class ClientRequestException(BaseClientException):
    """Raised when a request fails or returns a non-allowed status.

    Carries structured metadata so upper layers (e.g. a retry wrapper) can
    decide what to do without parsing the message string.

    Attributes:
        url: The URL that was requested.
        status: HTTP status of the failed response, if any.
    """

    def __init__(
            self,
            message: str,
            url: str,
            status: int | None = None,
    )-> None:
        super().__init__(f"{message}: [{status}] {url}")
        self.url = url
        self.status = status
