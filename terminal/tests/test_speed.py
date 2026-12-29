"""1.30.0: what keeps the terminal quick, held in place."""
from __future__ import annotations

import re
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import data as D, evidence as EV, kite as KT, palette as PL  # noqa: E402

X = dict(token=1, sym="ZINC27JANFUT", name="ZINC", ex="MCX", kind="FUT", expiry="2027-01-29", tick=0.05)
SHARE = dict(token=2, sym="INFY", name="INFOSYS", ex="NSE", kind="EQ", expiry="", tick=0.05)


@pytest.fixture()
def asked(monkeypatch):
    """Kite's candles made up here, one an hour round the clock; the spans asked for are written down."""
    out = []

    def ask(token, interval, a, b, cont, ahead=False):
        out.append((interval, a, b, ahead))
        ix = pd.date_range(a.ceil("h"), b, freq="D" if interval == "day" else "h")
        return KT._frame([[t.isoformat(), 1, 2, 1, 2, 5] for t in ix])
    monkeypatch.setattr(KT, "_ask", ask)
    monkeypatch.setattr(KT.LINK, "state", "on")
    KT._KEPT.clear()
    yield out
    KT._KEPT.clear()


def test_no_style_rule_is_anchored_on_the_whole_page():
    for f in ("terminal.css", "theme.css"):
        css = re.sub(r"/\*.*?\*/", "", (ROOT / "ui" / f).read_text(encoding="utf-8"), flags=re.S)
        assert not re.findall(r"(?:\bbody|\bhtml|:root|\*)(?:\.[\w-]+)?:has\(", css), f


def test_a_long_history_has_no_hole_where_two_requests_meet(asked):
    df = KT.candles(SHARE, "1h", days=1200)
    assert len(asked) == 3
    assert (df.index[1:] - df.index[:-1]).max() <= pd.Timedelta(hours=1)


def test_a_longer_history_asks_only_for_what_is_missing(asked):
    KT.candles(SHARE, "D", days=400)
    n, first = len(asked), asked[0][1]
    df = KT.candles(SHARE, "D", days=3000)
    assert all(b <= first + pd.Timedelta(days=2) for _i, _a, b, _h in asked[n:])
    assert df.index.is_unique and df.index.is_monotonic_increasing and (df.index[-1] - df.index[0]).days > 2990
    n = len(asked)
    KT.candles(SHARE, "D", days=400)
    assert len(asked) == n, "what is kept serves the shorter one too"


def test_each_market_is_asked_for_the_days_its_hours_need():
    mcx, nse = KT.days_for(X, 5000, 300), KT.days_for(SHARE, 5000, 300)
    assert mcx < nse < 130
    assert mcx * 5 / 7 * 170 > 5000 and nse * 5 / 7 * 75 > 5000


def test_a_request_ahead_gives_way():
    pace, order = KT._Pace(1, 0.3), []
    pace.wait()

    def go(name, ahead):
        pace.wait(ahead)
        order.append(name)
    a = threading.Thread(target=go, args=("ahead", True))
    a.start()
    time.sleep(0.05)
    b = threading.Thread(target=go, args=("click", False))
    b.start()
    a.join(3)
    b.join(3)
    assert order == ["click", "ahead"] and pace.first == 0


def test_two_who_want_the_same_bars_ask_once(asked):
    ts = [threading.Thread(target=KT.candles, args=(SHARE, "1h")) for _ in range(4)]
    [t.start() for t in ts]
    [t.join(5) for t in ts]
    assert len({(i, a) for i, a, _b, _h in asked}) == len(asked)


def test_warm_asks_for_the_chart_the_profile_and_the_year_and_stops_when_the_pointer_leaves(asked, monkeypatch):
    monkeypatch.setattr(KT, "serves", lambda t: True)
    monkeypatch.setattr(KT, "instrument", lambda t: SHARE)
    assert D.warm("INFY.NS", "5m", lambda: True)
    assert [i for i in dict.fromkeys(x[0] for x in asked)] == ["5minute", "minute", "day"] and all(x[3] for x in asked)
    n, left = len(asked), iter([True, False])
    KT._KEPT.clear()
    assert not D.warm("INFY.NS", "5m", lambda: next(left))
    assert {x[0] for x in asked[n:]} == {"5minute"}
    monkeypatch.setattr(KT, "serves", lambda t: False)
    n = len(asked)
    assert not D.warm("AAPL", "5m", lambda: True) and len(asked) == n


def test_a_ramp_is_pines_gradient():
    at = PL.ramp(0.1, 0.4, ("#D9B44A", 65), ("#2A8660", 40))
    a, b = (0xD9, 0xB4, 0x4A), (0x2A, 0x86, 0x60)
    for x in (-1.0, 0.1, 0.1234, 0.25, 0.4, 3.0):
        f = max(0.0, min(1.0, (x - 0.1) / (0.4 - 0.1)))
        rgb = ",".join(str(round(p + (q - p) * f)) for p, q in zip(a, b))
        assert at(x) == f"rgba({rgb},{0.35 + 0.25 * f:.3f})"


def test_the_cones_record_is_worked_out_once(monkeypatch):
    n = []
    monkeypatch.setattr(EV, "_cone_skill", lambda e, c, i, h: n.append(1) or dict(skill=0.1))
    e = {}
    a = EV.cone_skill(e, np.ones(5), 0, 5)
    a["skill"] = 9
    assert EV.cone_skill(e, np.ones(5), 0, 5) == dict(skill=0.1) and len(n) == 1


def test_a_tab_is_drawn_when_it_is_opened():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    page = (ROOT / "ui" / "static" / "bridge" / "palette.js").read_text(encoding="utf-8")
    assert "if label not in ss.desk_drawn:" in app and 'key=f"opentab_{label}"' in app and "st-key-opentab_" in page
