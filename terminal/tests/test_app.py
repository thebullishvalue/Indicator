"""The page's own logic that a browser test would only catch by timing."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def moved_on(monkeypatch):
    """app.moved_on, lifted out of the page (importing app.py would run it), with Streamlit's real request object."""
    import streamlit.runtime.scriptrunner as SR
    from streamlit.proto.WidgetStates_pb2 import WidgetStates
    from streamlit.runtime.scriptrunner_utils.script_requests import ScriptRequests
    from streamlit.runtime.scriptrunner_utils.script_requests import RerunData
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    code = src[src.index("def moved_on()"):src.index("def _quietly(")]

    class State(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__
    ss = State(ws_ack=1, cmd_seen=["old"], watch_nonce=5)
    ns = {"json": json, "ss": ss, "D": NS(clean_symbol=lambda s: s or "")}
    exec(code, ns)

    def ask(value):
        req = ScriptRequests()
        if value is not None:
            ws = WidgetStates()
            w = ws.widgets.add()
            w.id, w.json_value = "x", json.dumps(value)
            req.request_rerun(RerunData(widget_states=ws, fragment_id="frag"))
        monkeypatch.setattr(SR, "get_script_run_ctx", lambda: NS(script_requests=req))
        return ns["moved_on"]()
    return ask


@pytest.mark.parametrize("value,want", [
    (None, False),
    ({"kind": "env", "nonce": 2, "cmds": [{"cmd": "open", "n": "a"}]}, True),
    ({"kind": "env", "nonce": 2, "cmds": [{"cmd": "find", "n": "old"}]}, False),        # handled before
    ({"kind": "env", "nonce": 2, "cmds": [], "docs": {"k": 1}}, False),                 # a drawing saved: the page goes on
    ({"kind": "env", "nonce": 2, "cmds": [{"cmd": "refresh", "n": "b"}]}, False),
    ({"kind": "open", "nonce": 6, "symbol": "TCS"}, True),
    ({"kind": "open", "nonce": 5, "symbol": "TCS"}, False)])
def test_the_page_gives_way_only_to_another_chart(moved_on, value, want):
    assert moved_on(value) is want


def test_settings_read_what_they_say():
    """Every input explains itself, and the ones another input switches off name real inputs and real values."""
    from ui import inputs as I
    spec = {s["field"]: s for s in I.load()}
    assert all(s["tooltip"] for s in spec.values())
    for f, (other, need) in I.NEEDS.items():
        assert f in spec and other in spec
        assert set(need) <= set(spec[other]["options"] or (True, False)), f
    base = {f: s["default"] for f, s in spec.items()}
    assert I.live("vp_bins_per_atr", base) and not I.live("vp_bin_ticks", base)
    assert not I.live("vp_poc", {**base, "vp": False})


def test_signed_numbers_in_thousands():
    """A change of a thousand points or more broke every tab: its separators were read back as a number."""
    from ui import panels as PN
    assert PN._sg(2134.25, ",.2f") == "+2,134.25"
    assert PN._sg(-2134.25, ",.2f") == "−2,134.25"
    assert PN._sg(-0.001, ",.2f") == "0.00"


def test_first_cross_finds_what_a_minute_check_misses():
    """A spike between two checks, or a cross while no page was open; never one from before the alert was made."""
    import ast
    import pandas as pd
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "first_cross")
    ns: dict = {}
    exec("from __future__ import annotations\n" + ast.get_source_segment(src, fn), ns)  # noqa: S102 - app.py runs a page when imported
    cross = ns["first_cross"]
    ix = pd.date_range("2026-12-01 09:15", periods=4, freq="5min", tz="Asia/Kolkata")
    b = pd.DataFrame(dict(high=[110, 101, 108, 109], low=[99, 95, 100, 90]), index=ix)
    ms = [int(t.timestamp() * 1000) for t in ix]
    assert cross(b, "above", 107, ms[0]) == ms[0]
    assert cross(b, "above", 107, ms[0] + 1) == ms[2]          # the bar the alert was made in does not count
    assert cross(b, "below", 95, ms[0]) == ms[1]
    assert cross(b, "above", 111, ms[0]) is None
    assert cross(None, "above", 1, 0) is None


def test_an_alert_rings_on_the_trade_that_reached_it():
    """1.29.3: the live price can be back before the page looks. Only a price that is through the alert's own rings it."""
    import ast
    from types import SimpleNamespace as NS
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "check_alerts")
    rang: list = []
    ss = NS(alerts=[dict(id="a", t="X", op="above", px=100.0), dict(id="b", t="X", op="below", px=50.0)])
    ns = dict(ss=ss, _ask_past=lambda t: None, _past_bars=dict, load_quotes=lambda t: {"X": (90.0, 0, 0)}, SX=NS(now_ms=lambda: 1), first_cross=lambda *a: None,
              _set_alerts=lambda a: None, _announce=lambda a: rang.append((a["id"], a["hit"]["px"])))
    exec("from __future__ import annotations\n" + ast.get_source_segment(src, fn), ns)  # noqa: S102 - app.py runs a page when imported
    ns["check_alerts"]()
    ns["check_alerts"]([["a", 99.0], ["b", 60.0], ["nobody", 1.0], "junk"])
    assert rang == []
    ns["check_alerts"]([["a", 101.0]])
    assert rang == [("a", 101.0)]


def test_months_and_weeks_are_whole_across_a_clock_change():
    """New York's March and November once became two monthly bars each: the days counted back to the 1st in hours."""
    import pandas as pd
    from engine import data as D
    for tz in ("America/New_York", "Europe/Berlin", "Asia/Kolkata", "Australia/Sydney"):
        ix = pd.bdate_range("2023-01-02", "2025-12-31", tz=tz)
        d = pd.DataFrame({c: range(1, len(ix) + 1) for c in ("open", "high", "low", "close", "volume")}, index=ix).astype(float)
        m, w = D._rollup(d, "1mo"), D._rollup(d, "1wk")
        assert len(m) == 36 and all(t.day == 1 and t.hour == 0 for t in m.index)
        assert len(w) == 157 and all(t.weekday() == 0 and t.hour == 0 for t in w.index)
        assert m.volume.sum() == w.volume.sum() == d.volume.sum()


def test_the_board_reads_what_the_chart_reads():
    """A Board row and the chart's own table come from the same bars, so they must say the same."""
    import numpy as np
    import pandas as pd
    from engine import anumaan as P, board as BD, table as TB
    rng = np.random.default_rng(5)
    ix = pd.bdate_range("2021-01-01", periods=1300, tz="Asia/Kolkata")
    c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, len(ix)))), index=ix)
    d = pd.DataFrame(dict(open=c.shift(1).fillna(100.0), close=c, volume=1e6))
    d["high"], d["low"] = d[["open", "close"]].max(axis=1) * 1.004, d[["open", "close"]].min(axis=1) * 0.996
    r, tb = BD.row(d, P.Inputs()), {x["key"]: x["value"] for x in TB.rows(P.run(d, P.Inputs()), float(c.iloc[-1]), 2)}
    assert tb["TREND"] == f"{r['trend'].split()[0]} · ladder {r['ladder']}"
    assert tb["RISK"].split(" · ", 1)[1] == r["risk"]
    assert tb["EXPOSURE"] == f"{r['exp']:.0f}%"
    assert abs(r["w1"] - (c.iloc[-1] / c[c.index <= ix[-1] - pd.Timedelta(days=7)].iloc[-1] - 1) * 100) < 1e-9
    assert 0 <= r["pos"] <= 100
    short = BD.row(d.iloc[:100], P.Inputs())
    assert short["m1"] is not None and short["exp"] is None


def test_the_boards_returns_follow_the_price_beside_them():
    from engine import board as BD
    r = dict(close=100.0, lo=80.0, hi=120.0, w1=10.0, m1=None, ytd=-20.0, pos=50.0)
    got = BD.at_price(r, 110.0)
    assert round(got["w1"], 6) == 21.0 and got["m1"] is None and round(got["ytd"], 6) == -12.0 and got["pos"] == 75.0
    assert BD.at_price(r, 124.0)["pos"] == 100.0 and BD.at_price(r, None) is r and BD.at_price({"why": "x"}, 5.0) == {"why": "x"}


def _reading(monkeypatch, n):
    """The Reading panel's text on n made-up daily bars, with the engine's own output."""
    import contextlib
    import numpy as np
    import pandas as pd
    from engine import anumaan as P
    from ui import panels as PN
    rng = np.random.default_rng(3)
    ix = pd.bdate_range(end="2026-12-24", periods=n, tz="Asia/Kolkata")
    c = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, n))), index=ix)
    d = pd.DataFrame(dict(open=c.shift(1).fillna(100.0), close=c, volume=1e6))
    d["high"], d["low"] = d[["open", "close"]].max(axis=1) * 1.004, d[["open", "close"]].min(axis=1) * 0.996
    e, said = P.run(d, P.Inputs()), []
    monkeypatch.setattr(PN.K, "panel", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(PN.K, "note", said.append)
    monkeypatch.setattr(PN.st, "markdown", lambda s, **k: said.append(s))
    PN.reading(e, d, "TEST", 2, tf="D", sec=86400)
    return e, d, " ".join(said)


def test_the_reading_says_what_the_tabs_say(monkeypatch):
    from engine import table as TB
    e, d, said = _reading(monkeypatch, 1300)
    tb, w = {x["key"].split()[0]: x["value"] for x in TB.rows(e, float(d.close.iloc[-1]), 2)}, TB.words(e, e["n"] - 1)
    lo, hi = tb["CONE"].split(" – ")
    assert f"<b>{lo}</b>" in said and f"<b>{hi}</b>" in said
    assert f"<b>{tb['EXPOSURE']}</b> of a full position" in said
    assert f"trend is <b>{w['trWord']}</b>" in said and f"risk is <b>{w['regTxt']}</b>" in said
    assert "nan" not in said


def test_the_reading_of_a_short_chart_says_why_there_is_none(monkeypatch):
    assert "bars to read risk" in _reading(monkeypatch, 100)[2]


def test_up_and_down_are_one_pair_of_colours():
    """The lists' frames cannot see the page's variables, so their copy must match theme.css and the Paper tokens."""
    import re
    app, css, th = ((ROOT / f).read_text(encoding="utf-8") for f in ("app.py", "ui/theme.css", "ui/theme.py"))
    fn = app[app.index("def list_tokens("):app.index("# ── the Board")]
    ups, downs = re.findall(r'up="(#\w+)", down="(#\w+)"', fn)
    for i, src in enumerate((css, th)):          # Slate first in both
        assert (ups, downs)[i] == (re.search(r"--long:\s*(#\w+)", src)[1], re.search(r"--short:\s*(#\w+)", src)[1])


def _lifted(name: str, until: str, ns: dict) -> dict:
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    exec(src[src.index(f"def {name}("):src.index(f"def {until}(")], ns)
    return ns


def test_a_viewers_note_is_shown_letter_for_letter():
    import re
    ns = _lifted("_plain", "_announce", {"re": re})
    assert ns["_plain"]("sell at 2,400, half") == "sell at 2,400, half"
    assert ns["_plain"]("**b** $x$ :red[z]") == r"\*\*b\*\* \$x\$ \:red\[z\]"


def test_a_repeated_hello_leaves_the_pages_own_chart():
    """The browser says hello until it is answered. The second one took another tab's layout over the chart this tab opened."""
    got = []

    class State(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__
    ss = State(ws_id=None, ws_pending={}, alerts=[], mylist=[], ws_apply_seq=0, url_symbol=True, layout_saved={"x": 1}, prefs_saved={"x": 1})
    docs = {"lay": {"v": "other tab", "t": 9}, "al": {"v": "[]", "t": 9}}
    ns = _lifted("_hello", "_restore", {
        "ss": ss, "LAYOUT_KEY": "lay", "ALERTS_KEY": "al", "MINE_KEY": "mine", "PAGE_KEYS": ("lay", "al"), "json": json,
        "STORE": NS(load=lambda ws: docs, save=lambda ws, up: docs), "SX": NS(merge=lambda a, b: {**a, **b}, newer=lambda a, b: dict(a)),
        "_clean_alerts": lambda x: x or [], "_clean_mine": lambda x: x or [], "_wsjson": lambda d, k: None, "_save_layout": lambda: None, "_save_prefs": lambda: None, "_adopt": lambda give: got.append(set(give)) or False})
    ns["_hello"]("w1", {})
    ns["_hello"]("w1", {})
    ns["_hello"]("w2", {})            # another workspace, joined on purpose: its layout is what was asked for
    assert got == [{"lay", "al"}, {"al"}, {"lay", "al"}]


def test_a_download_made_later_does_not_read_the_session():
    """Streamlit runs a download's function on another thread, without the session: the workspace's export read ss there
    and gave no file and no message."""
    import ast
    for f in [ROOT / "app.py", *(ROOT / "ui").glob("*.py")]:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "download_button":
                late = [x for a in [*n.args, *(k.value for k in n.keywords)] if isinstance(a, ast.Lambda) for x in ast.walk(a)]
                assert not [x for x in late if isinstance(x, ast.Name) and x.id in ("ss", "st")], f"{f.name}:{n.lineno}"
