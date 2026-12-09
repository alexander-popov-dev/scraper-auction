from pydantic import BaseModel, Field


class ClientConfig(BaseModel):
    """Base configuration shared by every client transport.

    Attributes:
        proxy: Optional proxy URL applied to the whole session.
    """

    proxy: str | None = None


class HttpClientConfig(ClientConfig):
    """HTTP-specific configuration.

    Attributes:
        retry_attempts: Maximum number of attempts for retryable failures.
        retry_statuses: Status codes that are re-sent automatically.
            Any other ``>= 400`` status raises ``ClientRequestException``.
    """

    retry_attempts: int = 3
    retry_statuses: frozenset[int] = frozenset({429, 500, 502, 503, 504})


class RequestSchema(BaseModel):
    """Transport-agnostic description of a single outbound request.

    This DTO is the only thing a service passes to ``BaseClient.fetch()``,
    which keeps business code independent of the concrete HTTP library.
    """

    url: str
    method: str
    headers: dict | None = None
    params: dict | None = None
    json_body: dict | list | None = None
    data: str | None = None
    cookies: dict | None = None
    proxy: str | None = None
    timeout: int = 30
    verify: bool = True

    def to_kwargs(self) -> dict:
        """Convert the DTO into keyword arguments for the transport library.

        Drops fields that are not set and renames ``json_body`` to ``json``,
        the name expected by curl_cffi/httpx/aiohttp.
        """
        kwargs = self.model_dump(exclude_none=True)
        # ``exclude_none=True`` removes unset fields entirely, hence the default.
        if (body := kwargs.pop("json_body", None)) is not None:
            kwargs["json"] = body

        return kwargs


class ResponseSchema(BaseModel):
    """Transport-agnostic view of a response returned by ``fetch()``.

    Carries the original ``RequestSchema`` so callers always know exactly
    what was sent alongside what came back.
    """

    url: str
    status: int
    body: str
    headers: dict
    request_schema: RequestSchema
