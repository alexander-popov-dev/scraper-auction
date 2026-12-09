class BaseClientException(Exception):
    """Root of the client error hierarchy."""


class ClientSessionException(BaseClientException):
    """Raised when a request is attempted before the session is opened."""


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
    ) -> None:
        super().__init__(f"{message}: [{status}] {url}")
        self.url = url
        self.status = status


class RetryableRequestException(ClientRequestException):
    """A failure worth retrying (network error or a transient status).

    Only this type is picked up by the retry loop in ``BaseHttpClient``.
    """


class ClientBrowserException(BaseClientException):
    """The browser transport failed to start or to open a context."""
