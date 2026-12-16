from functools import cache

from pydantic import SecretStr

from src.settings import BaseProjectSettings


class ApifySettings(BaseProjectSettings):

    apify_proxy: SecretStr
    apify_api_token: SecretStr
    apify_store_id: str


@cache
def get_apify_settings() -> ApifySettings:
    """Return the process-wide settings singleton (the env is read once)."""
    return ApifySettings()
