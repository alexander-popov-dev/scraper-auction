from typing import Literal

from src.core.clients.schemas import ClientConfig


class PlaywrightConfig(ClientConfig):
    """Configuration for a single persistent browser context.

    Attributes:
        headless: Whether to hide the browser window.
        browser: Playwright browser type to launch.
        args: Extra command-line flags passed to the browser.
        context: Extra options for ``launch_persistent_context``.
        user_data_dir: Profile directory; keeps cookies between runs.
        channel: Browser channel to use (e.g. ``chrome``).
        viewport: Window size override; ``None`` keeps the default.
        timeout_ms: Default timeout for Playwright operations.
    """

    headless: bool = True
    browser: Literal["chromium", "firefox"] = "chromium"
    args: list[str] = []
    context: dict = {}
    user_data_dir: str | None = None
    channel: str | None = None
    viewport: dict[str, int] | None = None
    timeout_ms: int = 30_000