from functools import cache

from pydantic import SecretStr

from src.core.settings import BaseProjectSettings


class TiltSettings(BaseProjectSettings):
    """Tilt-specific endpoints and login credentials.

    URLs default to the public Tilt/Cognito endpoints; ``client_id`` and
    the Google credentials are required to run the login scenario.
    """

    base_url: str = "https://tilt.app"
    auth_url: str = "https://cognito-idp.eu-west-2.amazonaws.com/"
    graphql_url: str = "https://api.tilt.app/v1/graphql"
    media_url: str = "https://media.tilt.app/"

    client_id: SecretStr
    login_email: SecretStr
    login_pass: SecretStr

    proxy: str | None = None

    @property
    def user_data_dir(self) -> str:
        """Chrome profile directory dedicated to this platform."""
        return f"{self.chrome_profile_path}/tilt"

    @property
    def login_url(self):
        """Login page opened by the browser scenario."""
        return f"{self.base_url}/login"

@cache
def get_tilt_settings() -> TiltSettings:
    """Return the Tilt settings singleton (the env is read once)."""
    return TiltSettings()
