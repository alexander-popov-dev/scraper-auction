"""Helpers for turning raw exceptions into log- and Telegram-friendly reports."""

import textwrap

from src.core.exceptions import ExpectedException


def describe_error(exc: BaseException, width: int = 300) -> str:
    """Render an exception chain as a compact numbered list.

    Walks ``__cause__``/``__context__`` so the original error is not lost,
    collapses multi-line Playwright call logs into a single line and
    appends any ``__notes__`` attached by upper layers.
    """
    chain: list[BaseException] = []
    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        chain.append(current)
        current = current.__cause__ or (None if current.__suppress_context__ else current.__context__)
    chain.reverse()

    lines: list[str] = []
    for number, error in enumerate(chain, start=1):
        try:
            text = " ".join(str(error).split()) or "(no message)"  # collapse a multi-line call log into one line
        except Exception:
            text = "(message unavailable)"
        lines.append(f"  {number}. {type(error).__name__}: {textwrap.shorten(text, width=width, placeholder='…')}")
        lines.extend(f"     {note}" for note in getattr(error, "__notes__", []))
    return "\n".join(lines)


def format_failure(message: str, exc: BaseException, limit: int | None = None) -> str:
    """Build a failure report and optionally truncate it to ``limit`` chars.

    The limit keeps Telegram messages under the API size restriction.
    """
    text = f"{message}\n{describe_error(exc)}"
    if limit is not None and len(text) > limit:
        text = text[: limit - 1] + "…"
    return text


def log_failure(logger, message: str, exc: BaseException) -> str:
    """Log a failure and return the formatted report.

    Expected failures (see ``ExpectedException``) are logged as a DEBUG
    traceback so they do not look like crashes; the short report itself
    is always logged at ERROR.
    """
    report = format_failure(message, exc)
    level = "DEBUG" if isinstance(exc, ExpectedException) else "ERROR"
    logger.opt(exception=exc).log(level, f"Traceback: {message}")
    logger.error(report)
    return report
