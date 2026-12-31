"""1.29.0: prices from Zerodha's Kite CLI, tried against a small stand-in for the program that prints what kite 0.3.2 prints."""
from __future__ import annotations

import json
import os
import stat
import sys
import textwrap
import time
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import data as D, kite as KT  # noqa: E402

pytestmark = pytest.mark.skipif(os.name == "nt", reason="the stand-in is a script with a shebang")

STAND_IN = '''#!{py}
import sys, json, time, datetime as dt, os
a = sys.argv[1:]
flag = {flag!r}
if os.path.exists(flag):
    print(json.dumps(dict(error=dict(message="session expired; run `kite auth login`", type="Session"), ok=False))); sys.exit(1)
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
now = dt.datetime.now(IST)
ins = [dict(instrument_token=256265, tradingsymbol="NIFTY 50", name="NIFTY 50", exchange="NSE", expiry="", strike=0, tick_size=0.05, lot_size=0, instrument_type="EQ", segment="INDICES"),
       dict(instrument_token=408065, tradingsymbol="INFY", name="INFOSYS", exchange="NSE", expiry="", strike=0, tick_size=0.05, lot_size=1, instrument_type="EQ", segment="NSE")]
for k, d in enumerate((20, 80)):
    e = (now + dt.timedelta(days=d)).date()
    ins.append(dict(instrument_token=700 + k, tradingsymbol="GOLD%dFUT" % (27 + k), name="GOLD", exchange="MCX", expiry=str(e), strike=0, tick_size=1.0, lot_size=1, instrument_type="FUT", segment="MCX-FUT"))
ins.append(dict(instrument_token=699, tradingsymbol="GOLD26FUT", name="GOLD", exchange="MCX", expiry="2020-01-05", strike=0, tick_size=1.0, lot_size=1, instrument_type="FUT", segment="MCX-FUT"))
ins.append(dict(instrument_token=5, tradingsymbol="NIFTY27JAN26000CE", name="NIFTY", exchange="NFO", expiry="2027-01-26", strike=26000, tick_size=0.05, lot_size=65, instrument_type="CE", segment="NFO-OPT"))
if "instruments" in a:
    json.dump(ins, open(a[a.index("--out") + 1], "w"), indent=2); print("{{}}")
elif "quote" in a or "ltp" in a:
    out = {{}}
    for s in a:
        for x in ins:
            if s == x["exchange"] + ":" + x["tradingsymbol"]:
                out[s] = dict(instrument_token=x["instrument_token"], last_price=110.0, ohlc=dict(open=100, high=111, low=99, close=100.0), volume=5, last_trade_time=now.strftime("%Y-%m-%d %H:%M:%S"))
    print(json.dumps(out))
elif "candles" in a:
    f, t = (dt.datetime.strptime(a[a.index(k) + 1][:10], "%Y-%m-%d").replace(tzinfo=IST) for k in ("--from", "--to"))
    rows, d = [], f
    while d <= t:
        if d.weekday() < 5:
            if a[a.index("--interval") + 1] == "day": rows.append([d.isoformat(), 100, 111, 99, 110, 5])
            else: rows += [[(d + dt.timedelta(hours=9, minutes=15 + 60 * k)).isoformat(), 100, 111, 99, 110, 5] for k in range(6)]
        d += dt.timedelta(days=1)
    print(json.dumps(dict(candles=rows)))
elif "stream" in a:
    toks = [int(a[i + 1]) for i, x in enumerate(a) if x == "--token"]; p = 100
    while True:
        p += 1
        for t in toks: print(json.dumps(dict(instrument_token=t, last_price=p, volume=p, open=100, high=p, low=99, close=100, last_trade_time=int(time.time()))), flush=True)
        time.sleep(0.05)
'''


@pytest.fixture()
def kite(tmp_path, monkeypatch):
    exe, flag = tmp_path / "kite", tmp_path / "expired"
    exe.write_text(textwrap.dedent(STAND_IN).format(py=sys.executable, flag=str(flag)))
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("ANUMAAN_KITE", str(exe))
    monkeypatch.setattr(KT.tempfile, "tempdir", str(tmp_path))
    monkeypatch.setattr(KT, "LINK", KT.Link())
    monkeypatch.setattr(KT, "FEED", KT.Feed())
    KT._KEPT.clear()
    KT.LAST.clear()
    assert KT.on(wait=20), KT.LINK.why
    yield flag
    KT.FEED.stop()
    KT._KEPT.clear()
    KT.LAST.clear()


def test_without_kite_nothing_is_asked_of_it(monkeypatch):
    monkeypatch.setenv("ANUMAAN_KITE", "off")
    monkeypatch.setattr(KT, "LINK", KT.Link())
    monkeypatch.setattr(KT, "run", lambda *a, **k: pytest.fail("kite was run"))
    assert not KT.on(wait=1) and D.watchlist() is D.WATCHLIST
    assert D.from_kite("INFY.NS", "D") is None and KT.quotes(["INFY.NS"]) == {} and KT.search("gold") == []
    with pytest.raises(LookupError, match="your own computer"):
        D.from_kite("MCX:GOLD1!", "D")
    assert "GOLD (COMEX gold futures)" in D.hint("GOLD1!") and "your own computer" in D.hint("MCX:LEAD1!")


@pytest.mark.parametrize("typed_, ticker", [
    ("GOLD1!", "MCX:GOLD1!"), ("MCX:GOLD", "MCX:GOLD1!"), ("mcx:gold1!", "MCX:GOLD1!"), ("NSE:NIFTY1!", "NFO:NIFTY1!"), ("BANKNIFTY1!", "NFO:BANKNIFTY1!"),
    ("MCX:GOLD27FEBFUT", "MCX:GOLD27FEBFUT"), ("NFO:NIFTY27JAN26000CE", "NFO:NIFTY27JAN26000CE"), ("GOLD", "GC=F"), ("ES1!", "ES=F"), ("NSE:INFY", "INFY.NS")])
def test_symbols_are_read_as_tradingview_writes_them(typed_, ticker):
    assert D.resolve(typed_)[1] == ticker


def test_the_nearest_contract_is_the_first_not_expired(kite):
    assert KT.instrument("MCX:GOLD1!")["token"] == 700 and KT.instrument("MCX:GOLD2!")["token"] == 701 and KT.instrument("MCX:GOLD3!") is None
    assert KT.instrument("^NSEI")["token"] == 256265 and KT.instrument("AAPL") is None and "NFO:NIFTY27JAN26000CE" not in KT.LINK.insts
    assert ("GOLD1!", "MCX:GOLD1!") in [w[:2] for w in D.watchlist()] and D.decimals_of("MCX:GOLD1!", 138000.0) == 0


def test_bars_and_quotes_are_kites(kite):
    df, meta = D.from_kite("MCX:GOLD1!", "D")
    assert meta["source"] == "Kite" and list(df.columns) == ["open", "high", "low", "close", "volume"] and df.index.is_monotonic_increasing and len(df) > 1000
    assert str(df.index.tz) == "Asia/Kolkata" and D.availability("MCX:GOLD1!") == {k: "" for k in D.TIMEFRAMES}
    week = D.from_kite("INFY.NS", "W")[0]
    assert (week.index.dayofweek == 0).all()
    four = D.from_kite("INFY.NS", "4h")[0]
    assert set(four.index.hour) <= {8, 12}
    assert D.quotes(["INFY.NS", "MCX:GOLD1!"]) == {"INFY.NS": (110.0, 10.0, pytest.approx(10.0)), "MCX:GOLD1!": (110.0, 10.0, pytest.approx(10.0))}


def test_one_stream_carries_what_is_watched(kite):
    heard = []
    KT.FEED.hands.append(lambda t, q: heard.append((t, q["p"])))
    KT.FEED.watch({700})
    for _ in range(100):
        time.sleep(0.05)
        if heard:
            break
    first = KT.FEED.proc
    KT.FEED.watch({700, 408065})
    for _ in range(140):
        time.sleep(0.05)
        if {t for t, _ in heard} == {700, 408065} and KT.FEED.on == {700, 408065}:
            break
    assert KT.FEED.on == {700, 408065} and first.poll() is not None and KT.FEED.flowing()


def test_when_kite_is_lost_its_own_symbols_stand_and_the_rest_are_yahoos(kite):
    D.from_kite("MCX:GOLD1!", "D")
    D.quotes(["MCX:GOLD1!"])
    told = []
    KT.LINK.hands.append(lambda: told.append(1))
    kite.write_text("")
    with pytest.raises(KT.KiteError):
        KT.run("market", "ltp", "NSE:INFY")
    assert KT.LINK.state == "signed out" and told == [1]
    assert D.from_kite("INFY.NS", "D") is None
    assert len(D.from_kite("MCX:GOLD1!", "D")[0]) > 1000 and D.quotes(["MCX:GOLD1!"])["MCX:GOLD1!"][0] == 110.0
    assert D.availability("MCX:GOLD1!")["D"] == "" and D.availability("MCX:GOLD1!")["5m"]


def test_a_request_that_times_out_leaves_the_bars_that_are_here(kite, monkeypatch):
    """1.38.1: one connection that did not open took the header down with bars in hand."""
    x = KT.instrument("MCX:GOLD1!")
    had, real, asked = KT.candles(x, "D"), KT.subprocess.run, []

    def down(args, **k):
        asked.append(args)
        return KT.subprocess.CompletedProcess(args, 1, json.dumps(dict(ok=False, error=dict(type="Http", message="request failed: error sending request: client error (Connect): operation timed out"))).encode(), b"")
    monkeypatch.setattr(KT.subprocess, "run", down)
    key = next(iter(KT._KEPT))
    KT._KEPT[key][1] -= 60                                    # a minute old: the newest bars are asked for
    assert KT.candles(x, "D").equals(had) and len(asked) == 1 and KT.LINK.state == "on"
    assert KT.candles(x, "D").equals(had) and len(asked) == 1        # and not asked again at once
    assert len(D.from_kite("MCX:GOLD1!", "D", days=D.YEAR)[0]) >= len(had)
    KT._KEPT[key][1] -= 60
    with pytest.raises(KT.KiteUnreachable):                   # a live reading is told, and asks again itself
        KT.candles(x, "D", fresh=1.0)
    KT._KEPT.clear()
    asked.clear()
    with pytest.raises(KT.KiteUnreachable):                   # nothing here: said, after a second try, and no single contract instead
        KT.candles({**x, "cont": True}, "D", days=300)
    assert len(asked) == 2 and not KT._KEPT
    monkeypatch.setattr(KT.subprocess, "run", lambda args, **k: down(args, **k) if len(asked) < 3 else real(args, **k))
    assert len(KT.candles(x, "D", days=300)) > 100            # one failure, then an answer


def test_a_stream_that_keeps_ending_is_not_hurried(kite, monkeypatch):
    """1.29.1: one that ended at once was started again every two seconds."""
    started = []
    real = KT.subprocess.Popen

    def popen(args, **k):
        if "stream" in args:
            started.append(time.monotonic())
            args = [sys.executable, "-c", "raise SystemExit(1)"]
        return real(args, **k)
    monkeypatch.setattr(KT.subprocess, "Popen", popen)
    KT.FEED.watch({700})
    time.sleep(9)
    assert 2 <= len(started) <= 3 and KT.FEED.fails == len(started) and KT.FEED.proc is None


def test_the_morning_before_the_open_makes_no_bar(kite, monkeypatch):
    """1.29.1: before 09:15 Kite gives yesterday's prices with this morning's time."""
    df = KT.candles(KT.instrument("INFY.NS"), "D")
    day = df.index[-1] + pd.offsets.BDay(1)
    q = dict(p=110.0, o=100, h=111, l=99, c=100.0, v=5, got=time.monotonic())
    for at, more in (("08:50", 0), ("09:16", 1)):
        KT.LAST[408065] = dict(q, at=int((day + pd.Timedelta(f"{at}:00")).timestamp()))
        assert len(KT.bars("INFY.NS", "D", 1e9)[0]) == len(df) + more


def test_a_contract_moves_in_its_own_steps(kite):
    df, meta = KT.bars("MCX:GOLD1!", "D")
    assert D.mintick_of(meta, df) == 1.0 and D.mintick_of(KT.bars("INFY.NS", "D")[1], df) == 0.01


def test_a_compared_line_comes_with_the_reading(kite, monkeypatch):
    from ui import live as LV
    from engine import anumaan as P
    monkeypatch.setattr(LV.D, "fetch", lambda t, tf: (KT.bars("INFY.NS", "D")[0], {}))
    LV._YAHOO.clear()
    text = json.dumps(dict(t="MCX:GOLD1!", tf="D", inputs=P.Inputs().as_dict(), dark=False, app=False, vol=True, cmp=["AAPL", "INFY.NS"]))
    packed, seen, more = LV.read_again(text)
    assert packed and set(more) == {"AAPL", "INFY.NS"} and len(more["AAPL"]) == min(P.CALC_BARS, len(KT.bars("MCX:GOLD1!", "D")[0]))


def test_on_expiry_the_next_contract_is_watched(kite):
    """1.29.2: a page left open over the expiry of its contract."""
    from ui import live as LV
    line = LV.Line()
    line.pages["page"] = dict(sess="a", sub=("MCX:GOLD1!",))
    line.watch()
    assert line.tickers == {700: ("MCX:GOLD1!",)}
    KT.LINK.fronts["MCX:GOLD"][1]["expiry"] = "2020-02-05"          # the near one has run out
    line.watch()
    assert line.tickers == {701: ("MCX:GOLD1!",)} and KT.FEED.want == {701}


def test_the_quick_search_has_indias_futures(kite):
    n = KT.names()
    gold = next(x for x in n if x[0] == "MCX:GOLD1!")
    assert gold[:4] == ["MCX:GOLD1!", "GOLD1!", KT.describe("MCX:GOLD1!"), "MCX"]
    assert [c[0] for c in gold[4]] == ["GOLD27FUT", "GOLD28FUT"]                       # its contracts, without the one that has run out


@pytest.fixture()
def listed(monkeypatch):
    """A list of futures that does not move with the calendar."""
    monkeypatch.setattr(KT.LINK, "state", "on")
    fronts = {}
    for ex, nm, days in (("MCX", "GOLD", ("2099-02-05", "2099-04-05")), ("MCX", "GOLDM", ("2099-02-05", "2099-03-05")), ("MCX", "CRUDEOIL", ("2099-02-19",)),
                         ("MCX", "CRUDEOILM", ("2020-01-19", "2099-02-19", "2099-04-19", "2100-02-19")), ("NFO", "BANKNIFTY", ("2099-01-28",))):
        fronts[f"{ex}:{nm}"] = [dict(ex=ex, sym=f"{nm}{d[2:4]}{KT.MONTHS[int(d[5:7]) - 1]}FUT", expiry=d) for d in days]
    monkeypatch.setattr(KT.LINK, "fronts", fronts)
    monkeypatch.setattr(KT, "instrument", lambda t: t if any(t == f"{x['ex']}:{x['sym']}" for v in fronts.values() for x in v) else None)


@pytest.mark.parametrize("text, found", [("crude oil mini feb", "MCX:CRUDEOILM99FEBFUT"), ("Crude Oil Mini February 00", "MCX:CRUDEOILM00FEBFUT"), ("crude mini apr", "MCX:CRUDEOILM99APRFUT"),
                                         ("CRUDEOILM FEB", "MCX:CRUDEOILM99FEBFUT"), ("crudeoilmfeb", "MCX:CRUDEOILM99FEBFUT"), ("crude feb", "MCX:CRUDEOIL99FEBFUT"),
                                         ("gold apr futures", "MCX:GOLD99APRFUT"), ("gold mini mar", "MCX:GOLDM99MARFUT"), ("MCX:GOLDM feb 99", "MCX:GOLDM99FEBFUT"),
                                         ("bank nifty jan", "NFO:BANKNIFTY99JANFUT"), ("CRUDEOILM99APRFUT", "MCX:CRUDEOILM99APRFUT"), ("CRUDEOILM98APRFUT", None),
                                         ("crude oil mini", None), ("apple feb", None), ("feb", None), ("mar", None), ("gold", None)])
def test_a_contract_is_found_by_its_name_and_month(listed, text, found):
    assert KT.contract(text) == found


def test_a_month_that_is_not_listed_is_said_and_no_other_opened(listed):
    from engine import formula as F
    for text in ("crude oil mini jul", "gold + crude oil mini jul"):
        with pytest.raises(F.FormulaError, match="Crude Oil Mini has no July contract. It has Feb 2099, Apr 2099, Feb 2100"):
            D.typed(text)
    assert D.typed("gold mini feb - crude oil mini apr") == "MCX:GOLDM99FEBFUT - MCX:CRUDEOILM99APRFUT"
    assert D.formula_name("=(MCX:GOLDM99FEBFUT - MCX:CRUDEOILM99APRFUT)") == "Gold Mini Feb 2099 \u2212 Crude Oil Mini Apr 2099"


@pytest.mark.parametrize("ticker, whose", [("MCX:GOLDM1!", "GC=F"), ("MCX:CRUDEOIL27FEBFUT", "CL=F"), ("MCX:NATGASMINI1!", "NG=F"), ("NFO:NIFTY1!", "^NSEI"),
                                           ("NFO:BANKNIFTY1!", "^NSEBANK"), ("NFO:RELIANCE1!", "RELIANCE.NS"), ("MCX:MENTHAOIL1!", "MCX:MENTHAOIL1!"), ("AAPL", "AAPL")])
def test_news_of_a_future_is_what_it_is_of(ticker, whose):
    assert D.news_of(ticker) == whose and "=F" not in D.news_name(ticker) and bool(D.news_name(ticker)) == (whose != ticker)


def test_only_reading_commands_are_ever_run():
    import ast
    src = (ROOT / "engine" / "kite.py").read_text(encoding="utf-8")
    first = {n.args[0].value for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "run" and n.args and isinstance(n.args[0], ast.Constant)}
    assert first == {"market", "historical"}


def test_mcx_keeps_new_yorks_clock():
    end = [KT.hours("MCX", pd.Timestamp(d, tz="Asia/Kolkata"))[1].strftime("%H:%M") for d in ("2026-07-01", "2026-12-29")]
    assert end == ["23:30", "23:55"]


@pytest.mark.parametrize("x, day, end", [
    (dict(ex="NSE", name="RELIANCE"), "2026-12-29", "15:30"), (dict(ex="NFO", name="RELIANCE", expiry="2026-12-29"), "2026-12-29", "15:45"),
    (dict(ex="NFO", name="NIFTY", expiry="2026-12-29"), "2026-12-29", "15:30"), (dict(ex="NFO", name="NIFTY", expiry="2027-01-28"), "2026-12-29", "15:45"),
    (dict(ex="BFO", name="SENSEX", expiry="2026-12-31"), "2026-12-07", "15:45"), (dict(ex="NFO", name="NIFTY", expiry="2026-12-29"), "2026-12-04", "15:40"),
    (dict(ex="NFO", name="NIFTY", expiry="2026-07-28"), "2026-07-31", "15:30"), (dict(ex="CDS", name="USDINR"), "2026-12-29", "17:00"),
    (dict(ex="MCX", name="GOLD"), "2026-12-29", "23:55"), (dict(ex="MCX", name="COTTONCNDY"), "2026-12-29", "21:00"), (dict(ex="MCX", name="MENTHAOIL"), "2026-12-29", "17:00")])
def test_each_market_closes_when_it_closes(x, day, end):
    """1.29.3: every Indian future stood still from 15:30, though they trade to 15:45 since 7 December 2026."""
    assert KT.hours(x, pd.Timestamp(day, tz="Asia/Kolkata"))[1].strftime("%H:%M") == end


def test_the_closing_auction_is_a_share_with_futures(kite, monkeypatch):
    at = lambda s: pd.Timestamp(s, tz="Asia/Kolkata")      # noqa: E731
    monkeypatch.setitem(KT.LINK.fronts, "NFO:INFY", [])
    assert KT.auction("INFY.NS", at("2026-12-29 15:35")) and not KT.auction("INFY.NS", at("2026-12-29 15:29")) and not KT.auction("INFY.NS", at("2026-12-29 15:45"))
    assert not KT.auction("MCX:GOLD1!", at("2026-12-29 15:35")) and not KT.auction("INFY.NS", at("2026-12-04 15:35"))


def test_a_page_needs_the_key(kite):
    import asyncio
    import tornado.websocket
    from ui import live as LV
    line = LV.Line()
    os.environ["ANUMAAN_LIVE_PORT"] = "0"
    try:
        import socket
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            os.environ["ANUMAAN_LIVE_PORT"] = str(s.getsockname()[1])
        assert line.start()

        async def go():
            with pytest.raises(Exception, match="403"):
                await tornado.websocket.websocket_connect(f"ws://127.0.0.1:{line.port}/live?k=wrong")
            c = await tornado.websocket.websocket_connect(f"ws://127.0.0.1:{line.port}/live?k={line.key}&s=a")
            await c.write_message(json.dumps({"sub": ["MCX:GOLD1!"]}))
            for _ in range(20):
                m = json.loads(await asyncio.wait_for(c.read_message(), 10))
                if m.get("k"):
                    break
            assert m["k"][0][0] == "MCX:GOLD1!" and m["k"][0][7] == 100
            await c.write_message(json.dumps({"tail": "MCX:GOLD1!", "tf": "D", "since": 0, "id": "x"}))
            while "id" not in m:
                m = json.loads(await asyncio.wait_for(c.read_message(), 10))
            assert len(m["b"]) > 1000 and len(m["b"][0]) == 6
        asyncio.run(go())
    finally:
        os.environ.pop("ANUMAAN_LIVE_PORT", None)
        line.stop()


def test_a_long_formula_asks_little_of_kite_and_only_once(kite, monkeypatch):
    """Thirty symbols: one request each, and the second look within a minute makes none. Kite answers three a second."""
    asked = []
    legs = [f"MCX:X{k}99FEBFUT" for k in range(30)]
    monkeypatch.setattr(KT, "instrument", lambda t: dict(token=9000 + legs.index(t), ex="MCX", sym=t[4:], kind="FUT", expiry="2099-02-05", tick=1.0, lot=1, cont=False))

    def ask(token, interval, a, b, cont, ahead=False):
        asked.append((token, interval, (b - a).days))
        ix = pd.date_range(b.normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=10), periods=60, freq="1min")
        return KT._frame([[i.isoformat(), 100, 101, 99, 100, 1] for i in ix])
    monkeypatch.setattr(KT, "_ask", ask)
    monkeypatch.setattr(KT, "facts", lambda t, d: dict(currency="INR", priceHint=2, exchangeName="MCX", tick=1.0))
    t = "=(" + " + ".join(legs) + ")"
    df, _ = D.formula_kite(t, "5m", 20.0)
    assert len(asked) == 30 and float(df.close.iloc[-1]) == 3000
    monkeypatch.setattr(KT.time, "monotonic", lambda at=KT.time.monotonic() + 40: at)
    D.formula_kite(t, "5m", 20.0)
    assert len(asked) == 30
