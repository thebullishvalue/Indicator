"""The look's promises, held by arithmetic: every colour text is set in clears 7:1 on every ground it stands on, in
both themes; charts and tables use the page's own values; nothing is set under 12px."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui import chart, components, theme  # noqa: E402

CSS = (ROOT / "ui" / "theme.css").read_text(encoding="utf-8")
TEXT = ("ink", "ink-secondary", "ink-tertiary", "accent", "long", "short", "caution", "violet")


def _tokens(css: str) -> dict:
    return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9A-Fa-f]{6})", css))


SLATE = _tokens(CSS)
PAPER = {**SLATE, **_tokens(theme.LIGHT_TOKENS)}


def _lum(h: str) -> float:
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("name,t", [("Slate", SLATE), ("Paper", PAPER)])
def test_text_clears_seven_to_one(name, t):
    low = {(k, g): round(ratio(t[k], t[g]), 2) for k in TEXT for g in ("bg", "surface-1", "surface-2")
           if ratio(t[k], t[g]) < 7.0}
    assert not low, f"{name}: {low}"
    assert ratio("#FFFFFF", t["accent-solid"]) >= 7.0


@pytest.mark.parametrize("t", [SLATE, PAPER])
def test_a_card_stands_off_the_canvas(t):
    assert ratio(t["bg"], t["surface-1"]) >= 1.15


@pytest.mark.parametrize("dark,t", [(True, SLATE), (False, PAPER)])
def test_the_chart_uses_the_pages_colours(dark, t):
    drawn = chart.tokens(dark)
    for key, token in (("bg", "surface-1"), ("ink", "ink"), ("axis", "ink-tertiary"), ("accent", "accent"),
                       ("textUp", "long"), ("textDown", "short")):
        assert drawn[key].upper() == t[token].upper(), key
    assert (drawn["candle_up"], drawn["candle_down"]) == ("#089981", "#F23645")      # the candles stay TradingView's


def test_nothing_is_set_under_twelve_pixels():
    sizes = {k: float(v) * 16 for k, v in re.findall(r"--(fs-[a-z0-9]+):\s*([\d.]+)rem", CSS)}
    assert min(sizes.values()) >= 12
    for f in [*ROOT.glob("ui/*.py"), ROOT / "ui" / "terminal.css", *ROOT.glob("ui/static/*.css"), *ROOT.glob("ui/static/*/index.html")]:
        small = re.findall(r"font=dict\([^)]*size=(\d+)|font(?:-size)?:[^;}]*?\b(\d+(?:\.\d+)?)px", f.read_text(encoding="utf-8"))
        assert all(float(a or b) >= 12 for a, b in small), f.name


def test_the_header_is_two_bands_with_a_place_for_each_part(monkeypatch):
    said = []
    monkeypatch.setattr(components.st, "markdown", lambda html, **_: said.append(html))
    components.command_bar(name="NIFTY", description="Nifty 50", price=1234.5, change_pct=-0.5, decimals=2,
                           meta=[("Exchange", "NSE"), ("As of", "24 Dec 2026")], status=("Closed", "neutral"))
    head, facts = said[0].split('<div class="cb-facts">')
    order = [head.index(f'class="{c}"') for c in ("cb-brand", "cb-instrument", "cb-quote", "cb-status")]
    assert order == sorted(order) and facts.count('<div class="cb-meta ') == 2


def test_no_message_has_a_coloured_edge():
    for rule in re.findall(r"[^{}]*stAlertContent[^{}]*\{[^{}]*\}", CSS):
        assert not re.search(r"border-left-color:\s*var\(--(short|caution|system|long|accent)", rule), rule
