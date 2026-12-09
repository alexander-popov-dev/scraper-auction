"""Tilt CLI entry point.

Usage::

    python -m src.platforms.tilt.main -r get_access_token
    python -m src.platforms.tilt.main -r get_live_streams
    python -m src.platforms.tilt.main -r get_stream_products

Each run builds its own container/scope, prints the result and reports
failures to Telegram.
"""

import asyncio
import getopt
import sys
from pprint import pprint

from loguru import logger

from src.core.container import get_container
from src.core.logging.config import configure_logging
from src.core.logging.decorators import log_execution
from src.core.logging.errors import log_failure, format_failure
from src.core.notification.telegram import TelegramManager
from src.platforms.tilt.stream.schemas import StreamSchema, LiveStreamOutputSchema, SoldItemOutputSchema, \
    LiveStreamSchema
from src.platforms.tilt.auth.service import TiltAuthService
from src.platforms.tilt.service import TiltService

configure_logging()
platform = "Tilt"

@log_execution
async def get_access_token() -> None:
    """Ensure a fresh access token exists (logs in if there is none)."""
    with logger.contextualize(platform=platform):
        async with get_container() as container:
            async with container() as scope:

                service = await scope.get(TiltAuthService)
                notificator = await scope.get(TelegramManager)

                try:
                    await service.get_access_token()

                except Exception as e:
                    msg = "Renewing access token failed with exception"
                    log_failure(logger, msg, e)
                    await notificator.send_error(platform=platform, message=f"{msg}\n{str(e)}")

@log_execution
async def get_live_streams() -> list[dict]:
    """Return the live streams as flat records (and pretty-print them)."""
    with logger.contextualize(platform=platform):
        async with get_container() as container:
            async with container() as scope:

                service = await scope.get(TiltService)
                notificator = await scope.get(TelegramManager)

                try:
                    live_streams = await service.get_live_streams()
                    result = [
                        LiveStreamOutputSchema.to_flat_dict(
                            stream=stream.stream,
                            seller=stream.seller,
                        )
                        for stream in live_streams
                    ]
                    pprint(result, indent=4)
                    return result

                except Exception as e:
                    msg = "Retrieving live streams failed with exception"
                    log_failure(logger, msg, e)
                    await notificator.send_error(platform=platform, message=format_failure(msg, e, limit=3500))


@log_execution
async def get_stream_products(stream_id: str) -> None:
    """Return the products sold in the given room(s) as flat records."""
    with logger.contextualize(platform=platform):
        async with get_container() as container:
            async with container() as scope:

                service = await scope.get(TiltService)
                notificator = await scope.get(TelegramManager)

                try:
                    stream_products = await service.get_stream_products(stream_id=stream_id)
                    result = [
                        SoldItemOutputSchema.to_flat_dict(
                            stream=stream.stream,
                            seller=stream.seller,
                            product=product,
                        )

                        for stream in stream_products for product in stream.products
                    ]
                    pprint(result, indent=4)
                    return result

                except Exception as e:
                    msg = "Retrieving stream products failed with exception"
                    log_failure(logger, msg, e)
                    await notificator.send_error(platform=platform, message=format_failure(msg, e, limit=3500))



if __name__ == "__main__":
    # Parse -r/--run and dispatch to the matching coroutine.
    # asyncio.run(get_access_token())
    try:
        opts, args = getopt.getopt(sys.argv[1:], "hr:", ["help", "run="])
        if len(opts) == 0:
            sys.exit(2)
    except getopt.GetoptError:
        sys.exit(2)
    for opt, arg in opts:
        if opt in ("-r", "--run"):
            if arg == "get_access_token":
                asyncio.run(get_access_token())
            elif arg == "get_live_streams":
                asyncio.run(get_live_streams())
            elif arg == "get_stream_products":
                asyncio.run(get_stream_products())
