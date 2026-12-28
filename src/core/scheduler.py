"""Interval scheduler for recurring platform maintenance ticks."""

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

from loguru import logger


@dataclass(frozen=True)
class Tick:
    """One action of a scheduler tick and how its failure is treated.

    Attributes:
        name: Label used in log lines.
        run: The async action to perform.
        required: When True, a failure skips the remaining steps of the
            tick (e.g. a failed token renewal makes the collection
            pointless, so the tick ends there).
    """

    name: str
    run: Callable[[], Awaitable[None]]
    required: bool = True


class Scheduler:
    """Run a sequence of async steps on a fixed interval, forever.

    The interval is counted from tick start to tick start: a tick that
    takes longer than the interval is followed by an immediate next one.
    Overlapping *runs* are not this loop's business — the caller's own
    run lock (e.g. the dataset's Redis lock) skips them. Step failures
    are logged and never stop the loop.
    """

    def __init__(self, *, name: str, interval: float, steps: Sequence[Tick]) -> None:
        """Create the scheduler.

        Args:
            name: Scheduler label shown in the start log line.
            interval: Seconds from one tick's start to the next.
            steps: Steps of a tick, executed in order.
        """
        if interval <= 0:
            raise ValueError("interval must be positive")
        self._name = name
        self._interval = interval
        self._steps = tuple(steps)

    async def run(self) -> None:
        """Run ticks until the task is cancelled (Ctrl+C / SIGTERM)."""
        loop = asyncio.get_running_loop()
        logger.info(
            f"{self._name} started: interval={self._interval:g}s "
            f"steps={[step.name for step in self._steps]}"
        )

        while True:
            started = loop.time()
            await self._tick()
            elapsed = loop.time() - started
            await asyncio.sleep(max(self._interval - elapsed, 0))

    async def _tick(self) -> None:
        """Run the steps in order, ending the tick at a failed required step."""
        for step in self._steps:
            try:
                await step.run()
            except Exception as e:
                logger.error(f"{self._name}: step '{step.name}' failed: {e!r}")
                if step.required:
                    return
