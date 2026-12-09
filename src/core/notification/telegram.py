import html
import traceback

from src.core.clients.http.base import BaseHttpClient
from src.core.clients.schemas import RequestSchema
from src.core.settings import BaseProjectSettings


class TelegramManager:
    """Sends notifications to a configured Telegram channel."""

    def __init__(self, client: BaseHttpClient, settings: BaseProjectSettings):
        self._client = client
        self._settings = settings

    async def send_error(self, platform: str, message: str) -> None:
        """Send an HTML-formatted error message to the configured channel.

        Args:
            platform: Platform name shown as the message header.
            message: Plain-text body; it is escaped before embedding.
        """
        message = f"<b>[{platform}]</b>\n\n<pre><code>{html.escape(message)}</code></pre>"
        request_schema = RequestSchema(
            method="POST",
            url=f"{self._settings.telegram_base_url}"
                f"/bot{self._settings.telegram_bot_token.get_secret_value()}"
                f"/sendMessage",
            json_body={
                "chat_id": self._settings.telegram_chat_id.get_secret_value(),
                "message_thread_id": self._settings.telegram_thread_id.get_secret_value(),
                "text": message,
                "parse_mode": "HTML"
            }
        )
        await self._client.fetch(request_schema=request_schema)
