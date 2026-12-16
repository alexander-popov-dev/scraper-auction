from typing import Any

from apify_client import ApifyClientAsync


class ApifyService:
    """Thin async wrapper over the Apify key-value store API.

    Args:
        client: Async Apify client shared by the entrypoint.
    """

    def __init__(self, client: ApifyClientAsync) -> None:
        self._client = client

    async def save_value(self, key: str, value: Any, store_id: str) -> None:
        """Create or overwrite the record under ``key`` (idempotent).

        Args:
            key: Record key; must satisfy Apify's charset
                (``a-zA-Z0-9!-_.'()``) — no ``:``.
            value: JSON-serialisable payload to store.
            store_id: Id of the target key-value store.
        """
        store = self._client.key_value_store(key_value_store_id=store_id)
        await store.set_record(key=key, value=value)

    async def get_value(self, key: str, store_id: str) -> Any:
        """Return the record's value, or ``None`` when it does not exist.

        Args:
            key: Record key to read.
            store_id: Id of the target key-value store.
        """
        store = self._client.key_value_store(key_value_store_id=store_id)
        result = await store.get_record(key=key)
        return result.get("value") if result else None
