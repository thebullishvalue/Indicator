"""anumaan.pine's palette and transparency ladder. Pine's color.new(c, t) is the colour at (100 - t)% opacity."""
from __future__ import annotations

import functools

A_SOLID, A_FIRM, A_QUIET, A_FAINT, A_WARM = 0, 40, 65, 80, 90

_DARK = dict(
    UP="#3FB980", DN="#E4776A", UPD="#2A8660", DND="#B4554B", NEUT="#8A97A0", CONE="#B4BEC6", GOLD="#D9B44A",
    TEXT="#C9D1D6", PANEL=("#0D1215", 8),
    POC="#FFB020", VA="#5B8FD6", VWAP="#F06BA8", NODE="#6E7C88", HVN="#8F7BD8", LVN="#C6BBEA", VIOLET="#A87ABF", SMA50="#67D3E6", SMA200="#2E93AB",
)
_LIGHT = dict(
    UP="#08724A", DN="#A8443A", UPD="#5C9E86", DND="#BC7A72", NEUT="#69757E", CONE="#414B53", GOLD="#8A6A0E",
    TEXT="#2B3338", PANEL=("#FFFFFF", 6),
    POC="#B26A00", VA="#2C5C99", VWAP="#A32468", NODE="#8A949B", HVN="#5E4B9E", LVN="#8F7DBB", VIOLET="#6A3F84", SMA50="#0B7F97", SMA200="#0A5566",
)


def palette(dark: bool) -> dict:
    return dict(_DARK if dark else _LIGHT)


@functools.lru_cache(maxsize=4096)
def rgba(hex_: str, transp: float = 0.0) -> str:
    """color.new(hex, transp) as a CSS rgba string."""
    h = hex_.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    a = max(0.0, min(1.0, 1.0 - transp / 100.0))
    return f"rgba({r},{g},{b},{a:.3f})"


def ramp(lo: float, hi: float, c1: tuple[str, float], c2: tuple[str, float]):
    """x -> color.from_gradient(x, lo, hi, color.new(h1, t1), color.new(h2, t2)): linear in RGB and in opacity, clamped. What does not
    change from bar to bar is worked out once."""
    (h1, t1), (h2, t2) = c1, c2
    (r1, g1, b1), (r2, g2, b2) = _rgb(h1), _rgb(h2)
    dr, dg, db, o1 = r2 - r1, g2 - g1, b2 - b1, 1 - t1 / 100.0
    do = (1 - t2 / 100.0) - o1

    def at(x: float) -> str:
        f = 0.0 if hi == lo else max(0.0, min(1.0, (x - lo) / (hi - lo)))
        return f"rgba({round(r1 + dr * f)},{round(g1 + dg * f)},{round(b1 + db * f)},{max(0.0, min(1.0, o1 + do * f)):.3f})"
    return at


@functools.lru_cache(maxsize=256)
def _rgb(hex_: str) -> tuple[int, int, int]:
    h = hex_.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
