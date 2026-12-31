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
    head, facts = re.split(r'<div class="cb-facts of\d+">', said[0])
    order = [head.index(f'class="{c}"') for c in ("cb-brand", "cb-instrument", "cb-quote", "cb-status")]
    assert order == sorted(order) and facts.count('<div class="cb-meta ') == 2


def test_no_message_has_a_coloured_edge():
    for rule in re.findall(r"[^{}]*stAlertContent[^{}]*\{[^{}]*\}", CSS):
        assert not re.search(r"border-left-color:\s*var\(--(short|caution|system|long|accent)", rule), rule


def test_every_weight_is_loaded_and_every_sign_has_a_face():
    """650 was asked for and 400, 500, 600 and 700 loaded, so headings came out as 700. And neither face's usual files
    hold ₹, ▲ or ≈: each device drew them in whatever it had, on the page and again in each table's frame."""
    asked = {int(w) for w in re.findall(r"font(?:-weight)?: *([1-9]\d\d)\b(?! \d)", CSS)}
    for face in ("Inter", "JetBrains Mono"):
        ranges = re.findall(rf"family={face.replace(' ', '[+]')}:wght@(\d+)\.\.(\d+)", CSS)
        ranges += re.findall(rf"font-family: '{face}'; font-weight: (\d+) (\d+)", CSS)
        assert any(int(a) <= min(asked) and max(asked) <= int(b) for a, b in ranges), (face, sorted(asked))
    signs = re.search(r"/\* SIGNS.*?\*/(.*?)/\* end of SIGNS", CSS, re.S)[1]
    # The same weights as the main face, or it is chosen for every letter and has none.
    rupee = re.search(r"font-weight: ([0-9 ]+);[^}]*U[+]20B9", signs)[1]
    assert rupee == "100 800" if "jetbrains-mono-latin" in CSS else rupee == "400 700" and "Mono:wght@400..700" in CSS
    assert "U+20B9" in signs and ("%E2%96%B2" in signs or "U+25B2" in signs) and "Devanagari" in signs


def test_the_turn_guard_compares_the_page_with_the_window():
    """It goes by the window's own size, right in Chrome on an iPad after a turn, and fits in a quoted string."""
    js = theme._TURN_GUARD_JS
    assert "outerWidth" in js and "visibilitychange" in js and "innerWidth" not in js
    assert not set('"\\\n') & set(js)


def test_a_finger_moves_the_page_and_the_lit_segment_stays_lit():
    """Standards §19: a chart leaves the page to the finger; fields are 16px; None never reaches a control."""
    js = theme._TOUCH_GUARD_JS
    assert "touchstart" in js and "mouseout" in js    # together: the first alone hides a tap's figures
    assert not set('"\\\n') & set(js)
    css = Path(theme.__file__).with_name("theme.css").read_text(encoding="utf8")
    assert "pointer: coarse" in css and "font-size: 16px !important" in css

    class Session(dict):
        pass
    was, theme.st.session_state = theme.st.session_state, Session()
    try:
        put = theme.one_stays("k", "A")
        assert theme.st.session_state["k"] == "A"
        theme.st.session_state["k"] = "B"
        put = theme.one_stays("k", "A")
        theme.st.session_state["k"] = None
        put()
        assert theme.st.session_state["k"] == "B"
    finally:
        theme.st.session_state = was

def _looked_up() -> list[str]:
    """What stands inside every :has() of the app's stylesheets."""
    out = []
    for sheet in (ROOT / "ui").glob("*.css"):
        css = re.sub(r"/\*.*?\*/", "", sheet.read_text(encoding="utf-8"), flags=re.S)
        for found in re.finditer(r":has\(", css):
            depth, end = 1, found.end()
            while depth:
                depth += {"(": 1, ")": -1}.get(css[end], 0)
                end += 1
            out.append(css[found.end():end - 1])
    return out


def test_no_lookup_makes_every_chart_label_dear():
    """An [attribute], or a * inside :has() made the browser re-read the page for each
    label a chart draws: 15ms a label, seconds for a page of charts. Streamlit's elements
    carry their names as classes too."""
    bad = [x for x in _looked_up() if re.search(r"\[|\*", x)]
    assert not bad, bad
    assert _looked_up()
    sheets = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "ui").glob("*.css"))
    assert '[data-testid="stMainBlockContainer"]:has(' not in sheets    # the whole page hangs under it


def test_the_stylesheet_is_sent_without_its_notes():
    from ui import theme
    lean = theme._lean(CSS)
    assert "/*" not in lean and len(lean) < len(CSS) * 0.75
    assert lean.count("{") == re.sub(r"/\*.*?\*/", "", CSS, flags=re.S).count("{")    # every rule is still there


def test_what_is_on_the_page_is_not_washed_out_while_it_works():
    assert '.stApp [data-stale="true"] { opacity: 1 !important; }' in CSS
    assert '.stApp[data-test-script-state="running"]::after' in CSS


def test_the_built_in_theme_is_the_default_one():
    """The first picture is Streamlit's own theme: the other look there flashes before the page."""
    config = (ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8")
    assert 'base="dark"' in config.replace(" ", "") and "enableWebsocketCompression = true" in config
    assert config.count("[server]") == 1 and config.count("[theme]") == 1

def test_slate_is_the_default_and_an_old_kept_paper_does_not_hide_it():
    """The browser had Paper written down for everyone, chosen or not: a new default would have reached nobody."""
    from ui import auth
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert 'DEFAULT_PREFS = {"look": "Slate"' in app and '["Slate", "Paper"], key="ap_seg"' in app
    assert auth._LOOK == "anumaan_appearance" and auth.last_look() == "Slate"


def test_an_empty_calendar_square_has_no_ring():
    """The days outside the month were each drawn in a blue box: only a cell that is a day has a label."""
    assert '[role="gridcell"][aria-label]::after { border-color' in CSS and '[role="gridcell"]::after { border-color' not in CSS
