"""What a chart costs to send and to work out (docs/VISION.md, 60 and 61): the numbers travel as steps and come back exactly as they were, and
the bars inside the bars are one table, not thousands."""
import base64
import gzip
import json
import math
import pickle
import re
import shutil
import subprocess
from concurrent.futures import Future
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from engine import anumaan as P
from engine import data as D
from engine import profile as PR
from ui import chart as C
from ui import live as LV

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")


def bars(n=900, px=25000.0, dec=2, freq="5min", seed=3):
    rs = np.random.default_rng(seed)
    c = px * np.exp(np.cumsum(rs.normal(0, 0.001, n)))
    o = np.r_[px, c[:-1]] * (1 + rs.normal(0, 0.0003, n))
    d = dict(open=o, high=np.maximum(o, c) * 1.0004, low=np.minimum(o, c) * 0.9996, close=c)
    ix = pd.date_range("2026-01-05 09:15", periods=n, freq=freq, tz="Asia/Kolkata")
    return pd.DataFrame({k: v.round(dec) for k, v in d.items()} | dict(volume=rs.integers(1, 9e5, n).astype(float)), index=ix)


def drawn(px, dec, tf="5m", seed=3, **inputs):
    """(the payload before it is packed, the text that is sent)."""
    df = bars(px=px, dec=dec, freq="5min" if tf == "5m" else "D", seed=seed)
    kept = {}
    real, inp = C.pack, {**P.Inputs().as_dict(), **inputs}
    C.pack = lambda p: kept.setdefault("p", p) and real(p)
    try:
        sent = LV.drawing(df, P.run(df, P.Inputs(**inp)), {"currency": "INR"}, {}, inp, tf, False, False, True, 10.0 ** -dec, dec)[2]
    finally:
        C.pack = real
    return json.loads(json.dumps(C._clean(kept["p"]), default=C._json_default)), sent


CASES = [(25000.0, 2, "5m", {}), (138000.0, 0, "5m", dict(cone=True, trail=True, vp_trail=True)), (1400.0, 2, "D", dict(pane="Proof")), (0.0000123, 10, "D", dict(cone=True))]


@pytest.mark.skipif(not shutil.which("node"), reason="the page's own code is run by node")
@pytest.mark.parametrize("px, dec, tf, inputs", CASES)
def test_the_browser_gets_every_number_back(tmp_path, px, dec, tf, inputs):
    was, sent = drawn(px, dec, tf, **inputs)
    a, b = C.BOOT.index("  const widen"), C.BOOT.index("  // kept as text")
    (tmp_path / "o.js").write_text("const A = {};\n" + C.BOOT[a:b] + "\nA.open(require('fs').readFileSync(0, 'utf8')).then(p => console.log(JSON.stringify(p)));", encoding="utf-8")
    out = json.loads(subprocess.run(["node", tmp_path / "o.js"], input=sent, capture_output=True, text=True, check=True, timeout=30).stdout)
    assert "steps" not in out and out == was


def test_a_chart_is_a_third_lighter_to_send():
    was, sent = drawn(25000.0, 2)
    plain = base64.b64encode(gzip.compress(json.dumps(was, separators=(",", ":")).encode(), 4))
    assert len(sent) < 0.72 * len(plain)


def test_a_row_that_would_not_come_back_is_sent_as_it_is():
    p = dict(times=[1, 2, 3], nd=2, o=[1.0, 2.0, 3.0], h=[1.0, 2.0, 3.0], l=[1.0, 2.0, 3.0], c=[1.0, 2.0, 3.123456], uRaw=[1.0, None, 2.0])
    q = C.steps(p)
    assert q["c"] == p["c"] and q["o"] == p["o"] and [w[0] for w in q["steps"]] == [["times"], ["uRaw"]]
    assert q["uRaw"] == [100, None, 100] and p["uRaw"] == [1.0, None, 2.0], "the payload itself is kept as it was"


@pytest.fixture()
def inside(monkeypatch):
    lo = bars(6000, freq="1min")
    a = lo.resample("5min").agg(dict(open="first", high="max", low="min", close="last", volume="sum"))
    f = Future()
    f.set_result(lo)
    monkeypatch.setattr(D, "ask_intrabars", lambda *x, **y: f)
    return lo, a, D.fetch_intrabars("X.NS", D.TIMEFRAMES["5m"], a, 250)[0]


def test_the_bars_inside_the_bars_are_one_table(inside):
    lo, a, ib = inside
    pos = len(a) - 7
    want = lo.loc[a.index[pos]:a.index[pos + 1] - pd.Timedelta(seconds=1), ["high", "low", "volume", "close"]].to_numpy(float)
    assert np.array_equal(ib.get(pos), want) and pos in ib and ib.get(-1) is None and len(ib) > 500
    assert pickle.dumps(ib).count(b"DataFrame") == 0 and len(pickle.loads(pickle.dumps(ib))) == len(ib)


def test_the_profile_is_the_same_from_either(inside):
    _lo, a, ib = inside
    frames = {t: pd.DataFrame(ib.get(t), columns=["high", "low", "volume", "close"]) for t in ib}
    one, two = (PR.build(a, P.Inputs(), 300, 0.01, LV.palette(False), x) for x in (ib, frames))
    assert np.array_equal(one["vwap"], two["vwap"], equal_nan=True) and json.dumps(one["draw"], default=str) == json.dumps(two["draw"], default=str)


def test_the_page_looks_into_its_cache_once():
    assert not re.search(r"load_quotes\(\w+\) for \w+ in", APP) and "not in quoted_" in APP


def test_cci_reads_the_last_twenty_bars_as_the_rolling_one_did():
    tp = pd.Series(bars(80).close.to_numpy())
    md = tp.rolling(20).apply(lambda x: np.mean(np.abs(x - x.mean())), raw=True)
    old = float(((tp - tp.rolling(20).mean()) / (0.015 * md)).iloc[-1])
    w = tp.to_numpy()[-20:]
    assert math.isclose(old, (w[-1] - w.mean()) / (0.015 * np.abs(w - w.mean()).mean()), rel_tol=1e-9)


def test_the_legend_reads_what_the_tabs_read():
    df = bars()
    e = P.run(df, P.Inputs())
    was, _sent = drawn(25000.0, 2)
    u = [None if math.isnan(x) else x for x in e["series"]["u"].tolist()]
    assert [x if x is None else f"{x:.2f}" for x in was["uRaw"]] == [x if x is None else f"{round(x, 2):.2f}" for x in u]


def test_the_board_does_not_wait_for_the_quotes_first():
    body = APP[APP.index("def board_dialog"):APP.index("read = list(asked_)")]
    assert body.index("asked_ = warm_pool()") < body.index("q = load_quotes(")


def test_the_benchmark_is_asked_ahead_and_gives_way():
    body = APP[APP.index("def benchmark_ahead"):APP.index("def list_tokens")]
    assert "ahead=True" in body and "KT.serves(tk)" in body and "if KITE:\n    benchmark_ahead(" in APP


def test_the_averages_are_the_scripts_and_their_colours_are_theirs_alone():
    import re
    from engine import palette as PL
    from ui import inputs as I
    pine = I.PINE.read_text(encoding="utf-8")
    for n in (50, 200):
        got = re.search(rf"color C_SMA{n}\s*= darkMode \? (#\w+) : (#\w+)", pine).groups()
        assert got == (PL.palette(True)[f"SMA{n}"], PL.palette(False)[f"SMA{n}"]) and f"ta.sma(close, {n})" in pine
    for dark in (True, False):
        vals = [v for v in PL.palette(dark).values() if isinstance(v, str)]
        assert len(vals) == len(set(vals))
    assert {"sma50", "sma200"} <= {f["field"] for f in I.load()} and all(f["default"] is True for f in I.load() if f["field"].startswith("sma"))
    was, _ = drawn(1400.0, 2)
    c = was["c"]
    assert was["sma50"]["v"][48] is None and was["sma50"]["v"][-1] == pytest.approx(sum(c[-50:]) / 50, abs=0.01)
    assert was["sma200"]["v"][198] is None and was["sma200"]["v"][-1] == pytest.approx(sum(c[-200:]) / 200, abs=0.01)
    off, _ = drawn(1400.0, 2, sma50=False, sma200=False)
    assert not any(off["sma50"]["v"]) and not any(off["sma200"]["v"])


def test_the_stronger_weaker_signal_is_the_scripts_and_starts_off():
    import re
    import numpy as np
    from ui import inputs as I
    from ui import panels as UP_
    pine = I.PINE.read_text(encoding="utf-8")
    assert "T >= 1.06 ? 1 : T <= -0.55 ? -1 : (dirWas == 1 and T < 0.49) or (dirWas == -1 and T > 0.0) ? 0 : dirWas" in pine
    assert next(f for f in I.load() if f["field"] == "call")["default"] is False and P.Inputs().call is False
    e = P.run(bars(900, 1400.0), P.Inputs(call=True))
    s = e["series"]
    T, d = s["T"], s["dirS"]
    assert {-1, 0, 1} <= set(d.tolist()) and not d[np.isnan(T)].any()
    assert (T[d == 1] >= 0.49).all() and (T[d == -1] <= 0.0).all() and (d[T >= 1.06] == 1).all() and (d[T <= -0.55] == -1).all()
    assert (T[s["dirUp"]] >= 1.06).all() and (T[s["dirDn"]] <= -0.55).all()
    run = 0
    for k in range(len(d)):
        run = run + 1 if d[k] == (d[k - 1] if k else 0) else 1
        assert s["dirN"][k] == run
    assert set(e["alerts"]) == set(re.findall(r'alertcondition\(.*?title = "([^"]+)"', pine)) == set(UP_.ALERT_TEXT)
    off = P.run(bars(900, 1400.0), P.Inputs())
    assert not off["alerts"]["Trend · stronger"].any() and not off["alerts"]["Trend · weaker"].any()
    on, plain = drawn(1400.0, 2, call=True)[0], drawn(1400.0, 2)[0]
    at = lambda w: [x is not None for x in w["tS"]["v"]]      # noqa: E731  the rail stands for as long as the state does
    assert at(on) == [bool(x) for x in P.run(bars(px=1400.0, dec=2), P.Inputs())["series"]["dirS"]] and any(at(on)) and not any(plain["tS"]["v"])
    ys = lambda w: [g["y"] for g in w["tapeTags"]]            # noqa: E731  each word stands at its own tape's height
    rail = [C.RAIL_Y] if P.run(bars(px=1400.0, dec=2), P.Inputs())["series"]["dirS"][-1] else []
    assert ys(on) == [C.OUT_Y, C.TAPE_Y, *rail, -C.TAPE_Y, -C.OUT_Y] and ys(plain) == [C.OUT_Y, C.TAPE_Y, -C.TAPE_Y, -C.OUT_Y]
    for y in ("OUT_Y", "TAPE_Y", "RAIL_Y", "-TAPE_Y", "-OUT_Y"):
        assert re.search(r"f_tapeTag\(\s*" + re.escape(y) + r"\s*,", pine), y
    assert on["markers"] == plain["markers"]                  # and nothing of it is on the candles
    wary = s["dirWary"]                                       # v2.11: the green goes faint, and only it, while risk is stressed
    assert (wary == ((d == 1) & (s["regRaw"] == 2))).all() and "bool dirWary = dirS == 1 and regRaw == 2" in pine
    seed, f = next((q, x) for q in range(3, 60) for x in [P.run(bars(px=1400.0, dec=2, seed=q), P.Inputs())["series"]]
                   if len(set(zip(x["dirS"].tolist(), x["dirWary"].tolist()))) == 4)       # bars with a stronger state under stressed risk
    c = drawn(1400.0, 2, seed=seed, call=True)[0]["tS"]["c"]
    look = {(int(q), bool(w)): c[i] for i, (q, w) in enumerate(zip(f["dirS"], f["dirWary"])) if q}
    assert set(look) == {(1, False), (1, True), (-1, False)} and len(set(look.values())) == 3
    k = {n: float(v) for n, v in re.findall(r"const float (\w+)\s*= ([\d.]+)", pine)}
    assert (k["RAIL_Y"], k["RAIL_H"], k["TAPE_Y"], k["TAPE_H"]) == (C.RAIL_Y, C.RAIL_H, C.TAPE_Y, C.TAPE_H)


def plot_counts(pine):
    """TradingView's count (Pine docs, Limitations, Plot limits): one a call, and one more for every colour that is not a constant."""
    code = "\n".join(x.split("//")[0] for x in pine.splitlines())
    n = 0
    for m in re.finditer(r"^\s*(?:\w+\s*=\s*)?(plot|plotshape|plotchar|plotarrow|plotbar|plotcandle|bgcolor|barcolor|fill|alertcondition)\(", code, re.M):
        assert m[1] in ("plot", "plotshape", "alertcondition"), "teach plot_counts its rule first"
        k, depth, quoted, args = m.end(), 0, False, [""]
        while quoted or depth or code[k] != ")":
            ch = code[k]
            quoted ^= ch == '"'
            depth += 0 if quoted else (ch in "([") - (ch in ")]")
            if ch == "," and not depth and not quoted:
                args.append("")
            else:
                args[-1] += ch
            k += 1
        named = dict(a.strip().split(" = ", 1) for a in args if re.match(r"\s*\w+ = ", a))
        ink = [] if m[1] == "alertcondition" else [args[2] if m[1] == "plot" else args[4], named.get("textcolor", "#0")]
        n += 1 + sum(not x.strip().startswith("#") for x in ink)
    return n


@pytest.mark.parametrize("name", ["anumaan.pine", "pragyam.pine"])
def test_the_script_stays_under_tradingviews_plot_limit(name):
    assert plot_counts((ROOT.parent / name).read_text(encoding="utf-8")) <= 62      # 64 is the limit: two are kept free
