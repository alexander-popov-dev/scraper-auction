import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncIterator

from patchright.async_api import Page, BrowserContext, Response
from patchright.async_api import TimeoutError as PlaywrightError

from src.core.clients.browser.playwright.client import PlaywrightClient
from src.core.clients.browser.playwright.schemas import PlaywrightConfig
from src.core.logging.mixin import LoggedMixin
from src.platforms.base.auth.schemas import AuthSchema
from src.platforms.exceptions import LoginFailedException
from src.platforms.tilt.auth.refresh.parser import TiltAuthRefreshParser
from src.platforms.tilt.settings import TiltSettings


class TiltAuthRefreshScraper(LoggedMixin):
    """Run the browser login scenario and capture a fresh refresh token.

    The scenario signs into Tilt with Google and listens for Cognito's
    response, which carries both the refresh and the access token. The
    tokens are returned inside an :class:`AuthSchema` together with the
    browser storage state, so the next run can skip the login entirely.

    Args:
        client: Shared Playwright runtime.
        config: Persistent context configuration (profile, proxy).
        settings: Tilt endpoints and Google credentials.
        parser: Turns the captured Cognito response into an AuthSchema.
    """
    SIGNIN_BTN_XPATH = "//button[@class=\"avatar-button\"]"
    LOGIN_BTN_XPATH = "//form//span[text()=\"Continue with Google\"]"
    EMAIL_INPUT_ID = "#identifierId"
    PASSWORD_INPUT_ID = "#password input[type=\"password\"]"
    NEXT_BTN = "Next"
    CONTINUE_BTN = "text=\"Continue\""

    def __init__(
            self,
            client: PlaywrightClient,
            config: PlaywrightConfig,
            settings: TiltSettings,
            parser: TiltAuthRefreshParser
    ) -> None:
        self._client = client
        self._config = config
        self._settings = settings
        self._parser = parser
        self._login_future: asyncio.Future[str] | None = None

    @asynccontextmanager
    async def _step(self, step_name: str) -> AsyncIterator[None]:
        """Log a scenario step and turn Playwright failures into login errors."""
        self.logger.info(step_name)
        try:
            yield
        except (PlaywrightError, TimeoutError) as e:
            raise LoginFailedException(f"Step failed: {step_name}") from e

    async def _save_debug(self, context: BrowserContext) -> list[str]:
        """Screenshot every open page so a failed login can be inspected.

        Returns a list of human-readable notes instead of raising: the
        debug dump must never mask the original login error.
        """
        try:
            self._settings.screenshot_path.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            return [f"Screenshot skipped: {self._settings.screenshot_path} is not writable ({e})"]

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        notes: list[str] = []
        for index, page in enumerate(context.pages):
            url = page.url.split("?")[0]
            path = self._settings.screenshot_path / f"{stamp}-{index}.png"
            try:
                await page.screenshot(path=path, timeout=5_000)
                notes.append(f"Screenshot saved: {path} ({url})")
            except (PlaywrightError, OSError) as e:
                notes.append(f"Screenshot failed ({url}): {e}")
        return notes

    async def _login(self, page: Page, context: BrowserContext) -> None:
        """Walk through the Tilt + Google sign-in flow.

        Two branches exist: typing the credentials into an empty Google
        form, or picking the account already saved in the profile.
        """
        # Click Login button
        async with self._step(step_name="Click Login button"):
            await page.locator(selector=self.SIGNIN_BTN_XPATH).click()

        # Close iframe
        self.logger.info("Close iframe")
        try:
            await page.wait_for_selector(selector="iframe", state="attached", timeout=3_000)
        except PlaywrightError:
            self.logger.info("iframe not found")
        await page.mouse.click(x=100, y=100)

        # Click "Continue with Google" button
        async with context.expect_page() as login_page:
            async with self._step(step_name="Click \"Continue with Google\" button"):
                locator = page.locator(selector=self.LOGIN_BTN_XPATH)
                await locator.hover(force=True)
                await page.mouse.down()
                await page.mouse.up()

        # Wait login window
        async with self._step(step_name="Wait for login page"):
            login_page = await login_page.value
            await login_page.wait_for_load_state()

        # Type credentials
        email_input = login_page.locator(selector=self.EMAIL_INPUT_ID)
        if await email_input.is_visible():
            self.logger.info("Type email")
            await email_input.type(
                text=self._settings.tilt_login_email.get_secret_value(),
                delay=200
            )
            await login_page.get_by_role(role="button", name=self.NEXT_BTN).click()

            # Type password
            self.logger.info("Type password")
            pass_input = login_page.locator(self.PASSWORD_INPUT_ID)
            await pass_input.wait_for(state="visible")
            await pass_input.fill(self._settings.tilt_login_pass.get_secret_value())
            await login_page.get_by_role(role="button", name=self.NEXT_BTN).click()

            return

        # Click on exist account
        async with self._step(step_name="Click on exist account"):
            await login_page.locator(selector=f"text=\"{self._settings.tilt_login_email.get_secret_value()}\"").click()

    async def _on_response(self, response: Response) -> None:
        """Resolve the login future with Cognito's token response.

        The login window is a different page, so the token is caught on
        the network layer instead of being read from the DOM.
        """
        if response.url != self._settings.auth_url:
            return

        try:
            body = await response.text()
        except Exception:
            return

        if "RefreshToken" not in body:
            return

        if self._login_future and not self._login_future.done():
            self._login_future.set_result(body)

    async def get_refresh_token(self) -> AuthSchema:
        """Open a browser, log in and return the captured tokens.

        Raises:
            LoginFailedException: A scenario step failed or no token
                arrived within 30 seconds; screenshots are attached as
                notes to the exception.
        """
        self._login_future = asyncio.get_running_loop().create_future()

        async with self._client.get_context(config=self._config) as context:

            page = await context.new_page()

            try:
                context.on("response", self._on_response)

                async with self._step(step_name="Open the login page"):
                    await page.goto(url=self._settings.login_url, wait_until="load")

                await self._login(context=context, page=page)

                login_data = await asyncio.wait_for(self._login_future, timeout=30.0)

            except LoginFailedException as e:
                for note in await self._save_debug(context):
                    e.add_note(note)
                raise

            auth_schema = self._parser.parse_refresh_token(response=login_data)
            auth_schema.storage_state = await context.storage_state()

            return auth_schema
