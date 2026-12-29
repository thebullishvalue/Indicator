"""From one chart, look and formula to the next: nothing is thrown away, nothing jumps, nothing waits behind what nobody wants (docs/VISION.md, 52 to 56)."""
import re
import threading
import time
from pathlib import Path

import pytest

from engine import data as D
from engine import kite as KT
from ui import components as K

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
PAGE = (ROOT / "ui" / "static" / "bridge" / "palette.js").read_text(encoding="utf-8")
CSS = (ROOT / "ui" / "terminal.css").read_text(encoding="utf-8")


def test_the_server_does_not_stop_to_clear_its_memory():
    for f in (ROOT / ".streamlit" / "config.toml", ROOT.parent / ".streamlit" / "config.toml"):
        assert re.search(r"^\[runner\][^\[]*^postScriptGC = false", f.read_text(encoding="utf-8"), re.M | re.S), f


def test_two_watchlists_do_not_fight_over_the_title():
    s = (ROOT / "ui" / "static" / "watchlist" / "index.html").read_text(encoding="utf-8")
    assert "__anumaanTitle" in s and re.search(r"new MutationObserver\(\(\) => \{ if \(!due\) due = setTimeout", s)


def test_nothing_above_the_chart_comes_and_goes():
    """A place that is there only sometimes moves everything after it, and Streamlit builds all of that anew."""
    body = APP[APP.index("progress_slot = st.empty()"):APP.index('st.container(key="workspace")')]
    assert not re.search(r"^if [^\n]*:\n    (with st\.container|K\.|st\.(html|markdown))", body.split("# \u2500\u2500 the command bar")[-1], re.M)
    assert "if off:" not in APP and "_look = st.empty()" not in APP


def test_a_note_is_a_word_in_the_header():
    one = K.note_chip([("info", "Old <bars>")])
    assert "1 note" in one and "Old &lt;bars&gt;" in one and 'role="button"' in one and 'tabindex="0"' in one
    assert "2 warnings" in K.note_chip([("warn", "a"), ("info", "b"), ("error", "c")]) and K.note_chip([]) == ""


def test_the_look_changes_in_the_browser():
    theme = (ROOT / "ui" / "theme.py").read_text(encoding="utf-8")
    assert "an-paper" in theme and "not all" in theme and "style.an-paper" in PAGE
    for f in ("watchlist", "board"):
        assert "__anumaanLook" in (ROOT / "ui" / "static" / f / "index.html").read_text(encoding="utf-8")
    assert "iframe.an-to-slate" in CSS and "iframe.an-to-paper" in CSS


def test_a_short_wait_is_not_shown():
    delay = re.search(r"html body \.stApp iframe\.an-dim\.an-dim \{ transition: opacity \d+ms linear (\d+)ms !important", CSS)
    assert delay and int(delay[1]) >= 500


def test_a_formula_counts_its_symbols():
    one = D._counted("=(A+B)", lambda t: t)
    assert D.SUM_IN["=(A+B)"] == 0 and one("A") == "A" and D.SUM_IN["=(A+B)"] == 1


def test_a_long_formula_is_checked_in_one_request(monkeypatch):
    legs = [f"S{i}.NS" for i in range(8)]
    asked = []
    monkeypatch.setattr(KT, "serves", lambda t: False)
    monkeypatch.setattr(D.F, "is_", lambda t: t == "SUM")
    monkeypatch.setattr(D.F, "legs", lambda t: legs)
    monkeypatch.setattr(D, "quotes", lambda ts: asked.append(list(ts)) or {t: (1.0, 0.0, 0.0) for t in ts if t != "S3.NS"})
    out = D.availability("SUM")
    assert asked == [legs] and all(v == "Yahoo has no bars for S3.NS" for v in out.values())


@pytest.mark.parametrize("n, gives_way", [(6, False), (7, True)])
def test_a_long_formula_gives_way(monkeypatch, n, gives_way):
    legs, seen = [f"MCX:S{i}" for i in range(n)], []
    monkeypatch.setattr(D.F, "legs", lambda t: legs)
    monkeypatch.setattr(KT, "bars", lambda t, k, fresh, days, ahead: seen.append(ahead) or (None, {}))
    monkeypatch.setattr(D, "_formula_of", lambda *a: None)
    monkeypatch.setattr(D, "_formula_meta", lambda *a: {})
    D.formula_kite("SUM", "D")
    assert seen == [gives_way] * n


def test_a_click_overtakes_requests_that_give_way():
    pace, done = KT._Pace(1, 0.15), []
    pace.wait()
    early = [threading.Thread(target=lambda: (pace.wait(ahead=True), done.append("formula"))) for _ in range(3)]
    for t in early:
        t.start()
    time.sleep(0.03)
    pace.wait()
    done.append("click")
    for t in early:
        t.join()
    assert done[0] == "click" and KT._BEHIND is not KT._POOL
