import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from urllib.parse import unquote, urlparse

from patchright.async_api import Browser, BrowserContext, Playwright, ProxySettings, async_playwright

from src.core.clients.browser.playwright.schemas import PlaywrightConfig
from src.core.clients.exceptions import ClientBrowserException
from src.core.logging.mixin import LoggedMixin


class PlaywrightClient(LoggedMixin):
    """Shared Playwright runtime.

    Starts a single Playwright instance lazily and serialises browser
    contexts through a semaphore, because the persistent profile on disk
    can only be used by one context at a time.
    """

    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._start_lock = asyncio.Lock()
        self._semaphore = asyncio.Semaphore(1)

    async def start(self) -> None:
        """Start Playwright once, even if called concurrently."""
        async with self._start_lock:
            if self._playwright is None:
                self._playwright = await async_playwright().start()
                self.logger.info(f"Playwright started")

    async def stop(self) -> None:
        """Stop Playwright, ignoring an already-stopped runtime."""
        if self._playwright is not None:
            with suppress(Exception):
                await self._playwright.stop()
            self._playwright = None
            self.logger.info(f"Playwright stopped")

    def _get_proxy(self, proxy: str) -> ProxySettings:
        """Convert a proxy URL into Playwright's proxy dictionary."""
        parsed = urlparse(proxy)
        host = f"{parsed.hostname}:{parsed.port}" if parsed.port else parsed.hostname
        proxy = ProxySettings(server=f"{parsed.scheme}://{host}")
        if parsed.username:
            proxy["username"] = unquote(parsed.username)
        if parsed.password:
            proxy["password"] = unquote(parsed.password)
        return proxy

    async def _get_browser(self, config: PlaywrightConfig) -> BrowserContext:
        """Open a persistent context from ``user_data_dir``.

        Stale singleton files are removed first: they are left over by a
        crashed Chrome and would otherwise block the profile from opening.
        Note: ``headless`` and ``context`` from the config are not applied
        yet, the context is always launched headed.
        """
        browser_type = getattr(self._playwright, config.browser)
        profile = Path(path=config.user_data_dir)
        profile.mkdir(parents=True, exist_ok=True)

        for name in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
            (profile / name).unlink(missing_ok=True)

        return await browser_type.launch_persistent_context(
            user_data_dir=config.user_data_dir,
            headless=False,
            args=config.args,
            channel=config.channel,
            proxy=self._get_proxy(proxy=config.proxy) if config.proxy else None,
        )

    @asynccontextmanager
    async def get_context(
            self,
            config: PlaywrightConfig,
    ) -> AsyncIterator[BrowserContext]:
        """Yield an open context and always close it afterwards.

        Only one context is opened at a time (see the class docstring);
        once opened, it is closed even if the body raises.
        """

        await self.start()
        async with self._semaphore:

            try:
                context = await self._get_browser(config=config)
                yield context

            except Exception as e:
                raise # ClientBrowserException(f"Failed to start {config.browser}") from e

            finally:
                await context.close()
