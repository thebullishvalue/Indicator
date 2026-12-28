"""How the pages say a thing: a count with its noun, an interval as a reader says it, and what went wrong without the program's own error."""
from __future__ import annotations

# the interval as a reader says it: "daily bars", not "D bars"
IV = {"1m": "1-minute", "5m": "5-minute", "15m": "15-minute", "30m": "30-minute", "1h": "hourly", "4h": "4-hour",
      "D": "daily", "W": "weekly", "M": "monthly"}


def bars(tf: str) -> str:
    """D → "daily bars"."""
    return f"{IV.get(tf, tf)} bars"


def count(n, noun: str, many: str = "") -> str:
    """``1 bar``, ``8 bars``: a count never stands beside the wrong form of its noun."""
    return f"{int(n):,} {noun if int(n) == 1 else many or noun + 's'}"


def trouble(exc: BaseException) -> str:
    """What went wrong, as a sentence for the page. The error's own text goes to the log, never to a reader."""
    name = type(exc).__name__
    text = f"{name} {exc}".lower()
    if "ratelimit" in text or "too many requests" in text or "429" in text:
        return "Yahoo is refusing requests just now: it limits how often it is asked. Try again in a few minutes."
    if isinstance(exc, (ConnectionError, TimeoutError)) or any(w in text for w in ("timeout", "timed out", "connection", "could not resolve", "curl", "ssl", "proxy")):
        return "Yahoo could not be reached. Try again in a minute."
    return f"Something in the terminal failed ({name}). The details are in its log."


def unsaved(exc: BaseException) -> str:
    """Why a workspace was not saved. A ValueError here is the store's own sentence (engine/store.py)."""
    if type(exc) is ValueError:
        return f"{str(exc).rstrip('.')}."
    return "The last change could not be saved on the server. This browser keeps it, and the next change tries again."


def store_trouble(error: str) -> str:
    """The store's last failure with its repository, as a sentence."""
    if "could not reach" in error:
        return "GitHub could not be reached, so the newest changes are on this server only. It tries again by itself."
    if "answered 401" in error or "answered 403" in error:
        return "GitHub refused the terminal's key, so the newest changes are on this server only. The github_token in the app's secrets may have expired."
    return "GitHub did not take the last request, so the newest changes are on this server only. It tries again by itself."
