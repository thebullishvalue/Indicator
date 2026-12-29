"""Arithmetic of symbols: how a formula is read, and what its bars, quotes, money and decimals are (engine/formula.py, engine/data.py)."""
import re
import numpy as np
import pandas as pd
import pytest

from engine import anumaan as P, board as BD, data as D, formula as F, kite as KT

NOTHING = dict(quote_of=lambda t: None, search_of=lambda q: [])
IST = "Asia/Kolkata"


def typed(s: str, **kw):
    return D.typed(s, **{**NOTHING, **kw})


def bars(times, closes, tz=IST, spread=1.0):
    c = np.array(closes, float)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(open=o, high=np.maximum(o, c) + spread, low=np.minimum(o, c) - spread, close=c, volume=10.0), index=pd.DatetimeIndex(times).tz_localize(tz).as_unit("ns"))


# ── reading ──────────────────────────────────────────────────────────────────
def test_the_owners_own_line_opens_the_three_mcx_futures():
    sym = typed("GOLDM + siLVERM - CRuDEOILM")
    name, ticker, exchange, words = D.resolve(sym)
    assert ticker == "=(MCX:GOLDM1! + MCX:SILVERM1! - MCX:CRUDEOILM1!)"
    assert name == "GOLDM1! + SILVERM1! \u2212 CRUDEOILM1!" and words == "Gold Mini + Silver Mini \u2212 Crude Oil Mini"
    assert D.resolve(ticker)[:2] == (name, ticker) and D.resolve(sym)[1] == ticker      # a link, a list and a drawing hold any of them


@pytest.mark.parametrize("text", ["BAJAJ-AUTO", "BTC-USD", "AAPL/MSFT", "Coca-Cola", "^NSEI", "GC=F", "M&M", "NSE:RELIANCE", "BRK-B"])
def test_a_sign_inside_a_name_is_part_of_it(text):
    assert D.formula_in(D.clean_symbol(text)) is None


@pytest.mark.parametrize("text", ["TCS-INFY", "TCS - INFY", "TCS \u2212 INFY", "(TCS-INFY)", " tcs -infy "])
def test_the_same_difference_however_it_is_typed(text):
    assert D.resolve(typed(text))[1] == "=(TCS.NS - INFY.NS)"


def test_times_come_before_plus_and_brackets_before_both():
    v = lambda s: F.value(F.parse(s), dict(A=10.0, B=4.0, C=2.0))      # noqa: E731
    assert v("A - B * C") == 2 and v("(A - B) * C") == 12 and v("A - B - C") == 4 and v("A / B / C") == 1.25 and v("-A + B") == -6 and v("A \u00d7 2") == 20
    for s in ("A - B * C", "(A - B) * C", "A - (B - C)", "A / (B / C)", "-A + B", "2 * (A + B) / 3"):
        t = F.parse(s)
        assert F.tree(F.ticker(t)) == t, s


@pytest.mark.parametrize("text, why", [("GOLDM + * SILVERM", "missing before"), ("(GOLDM + SILVERM", "not closed"), ("GOLDM + SILVERM)", "not opened"), ("5 + 3", "no symbol"),
                                       ("GOLDM / 0", "zero"), ("GOLDM / (2 - 2)", "zero"), (" + ".join(f"SYM{k}" for k in range(31)), "31 symbols, and 30 is the most"), ("GOLDM + ZZQXW", "nothing is found for ZZQXW")])
def test_what_cannot_be_read_says_why(text, why):
    with pytest.raises(F.FormulaError, match=why):
        typed(text)


def test_two_symbols_of_one_name_are_told_apart():
    assert D.resolve("NSE:INFY - NYSE:INFY * USDINR")[0] == "NSE:INFY \u2212 US:INFY \u00d7 USDINR"


# ── bars ─────────────────────────────────────────────────────────────────────
def test_a_high_is_not_the_sum_of_the_highs():
    """Minute by minute, as TradingView makes a spread: A peaks in the first minute and B in the last, so A + B never saw both."""
    t = pd.date_range("2026-12-29 09:15", periods=5, freq="1min")
    a, b = bars(t, [110, 100, 100, 100, 100], spread=0), bars(t, [50, 50, 50, 50, 60], spread=0)
    a["open"] = b["open"] = np.nan
    a["open"], b["open"] = a.close, b.close
    a["high"] = a["low"] = a.close
    b["high"] = b["low"] = b.close
    got = D._formula_of("=(A + B)", "5m", dict(A=a, B=b), (33300, 55800))
    assert len(got) == 1 and got.iloc[0][["open", "high", "low", "close"]].tolist() == [160, 160, 150, 160]
    assert a.high.max() + b.high.max() == 170


def test_a_minute_without_a_trade_takes_the_last_price_and_no_day_the_one_before():
    t = pd.DatetimeIndex(["2026-12-28 09:15", "2026-12-28 09:16", "2026-12-28 09:17", "2026-12-29 09:15", "2026-12-29 09:16"])
    a, b = bars(t, [10, 11, 12, 13, 14]), bars(t[[0, 2, 4]], [1, 2, 3])
    got = D._formula_of("=(A - B)", "1m", dict(A=a, B=b), (33300, 55800))
    assert [f"{x:%d %H:%M}" for x in got.index] == ["28 09:15", "28 09:16", "28 09:17", "29 09:16"]       # 29 Dec 09:15: B had not traded that day
    assert got.close.tolist() == [9, 10, 10, 11]


def test_only_the_hours_both_are_open():
    t = pd.date_range("2026-12-29 09:00", "2026-12-29 23:29", freq="1min")
    n = pd.date_range("2026-12-29 09:15", "2026-12-29 15:29", freq="1min")
    a, b = bars(t, np.linspace(100, 200, len(t))), bars(n, np.linspace(10, 20, len(n)))
    got = D._formula_of("=(A / B)", "15m", dict(A=a, B=b), (33300, 55800))
    assert f"{got.index[0]:%H:%M}" == "09:15" and f"{got.index[-1]:%H:%M}" == "15:15" and len(got) == 25
    assert ((got.high >= got[["open", "close"]].max(axis=1)) & (got.low <= got[["open", "close"]].min(axis=1))).all()


def test_days_are_joined_by_date_and_weeks_made_of_them():
    a, b = bars(pd.date_range("2026-11-02", periods=40, freq="B"), np.arange(40.) + 100), bars(pd.date_range("2026-11-02", periods=40, freq="B").delete(5), np.arange(39.) + 50, tz="America/New_York")
    d = D._formula_of("=(A - B)", "D", dict(A=a, B=b))
    assert len(d) == 39 and str(d.index.tz) == IST and d.close.iloc[-1] == 139 - 88
    w = D._formula_of("=(A - B)", "W", dict(A=a, B=b))
    assert w.close.iloc[-1] == d.close.iloc[-1] and len(w) == 8


# ── prices, money, readings ──────────────────────────────────────────────────
def test_a_quote_is_of_the_formula_now_against_its_previous_close():
    q = {"A": (110.0, 10.0, 10.0), "B": (105.0, 5.0, 5.0), "C": (120.0, -10.0, -7.7)}
    assert D.formula_quote("=(A - B)", q) == (5.0, 5.0, 0.0)                                  # from nothing: no percent
    now, ch, pct = D.formula_quote("=(A - C)", q)
    assert (now, ch) == (-10.0, 20.0) and pct == pytest.approx(66.667, abs=.001)             # -30 to -10 is up
    assert D.formula_quote("=(A - Z)", q) is None
    parts = D.formula_parts("=(A - 2 * C)", q)
    assert [p["moves"] for p in parts] == [10.0, 20.0] and sum(p["moves"] for p in parts) == D.formula_quote("=(A - 2 * C)", q)[1]


def test_money_and_decimals():
    t = lambda s: F.parse(s)      # noqa: E731
    assert F.unit(t("A - B"), dict(A="INR", B="INR")) == ("INR", False) and F.unit(t("A / B"), dict(A="INR", B="INR")) == ("", False)
    assert F.unit(t("A - B"), dict(A="INR", B="USD"))[1] is True and F.unit(t("A * R"), dict(A="USD", R=("INR", "USD"))) == ("INR", False)
    assert D.decimals_of("=(^NSEI - TCS.NS)", 100.0) == 2 and D.decimals_of("=(^NSEI / TCS.NS)", 0.6) == 4


def _walk(n=400, at=100.0):
    r = np.random.default_rng(5)
    return bars(pd.date_range("2025-01-01", periods=n, freq="B"), at + np.cumsum(r.normal(0, 1, n)))


def test_no_reading_of_a_price_that_reaches_zero_or_is_a_sliver_of_its_parts():
    df = _walk(at=100.0)
    assert not P.run(df)["zero"] and np.isfinite(P.run(df)["series"]["sig"][-1])
    for d in (df - 100, df.assign(low=lambda x: np.where(np.arange(len(x)) == 5, 0.0, x.low))):
        e = P.run(d.assign(volume=0.0))
        assert e["zero"] and np.isnan(e["series"]["sig"]).all()
    thin = D._formula_of("=(A - B)", "D", dict(A=df + 26000, B=df * 0 + 26000))             # a future less its index: positive, but a 250th of either
    assert thin.close.min() > 0 and thin.attrs["left"] < P.THIN and P.run(thin.iloc[-300:])["zero"]
    wide = D._formula_of("=(A + B)", "D", dict(A=df, B=df))
    assert wide.attrs["left"] == pytest.approx(1.0) and not P.run(wide)["zero"]


def test_a_window_is_measured_against_the_size_of_a_price_under_zero():
    c = pd.Series([-30.0, -10.0], index=pd.DatetimeIndex(["2026-12-01", "2026-12-29"]))
    assert BD.window(c, days=7) == pytest.approx(2 / 3) and BD.window(c, days=7, points=True) == 20.0


# ── Kite ─────────────────────────────────────────────────────────────────────
@pytest.fixture
def exchange(monkeypatch):
    xs = {f"MCX:{n}1!": dict(token=i, ex="MCX", sym=n, name=n, kind="FUT", seg="MCX-FUT", expiry="2027-02-05", tick=1.0, lot=1, cont=True) for i, n in enumerate(("GOLDM", "SILVERM", "CRUDEOILM"), 1)}
    monkeypatch.setattr(KT, "instrument", xs.get)
    monkeypatch.setattr(KT.LINK, "state", "on")
    monkeypatch.setattr(KT, "LAST", {1: dict(p=101.0, c=100.0, o=100.0, h=103.0, l=99.0, v=5, at=1000, got=1.0), 2: dict(p=202.0, c=200.0, o=200.0, h=205.0, l=199.0, v=5, at=1003, got=1.0),
                                    3: dict(p=50.0, c=50.0, o=50.0, h=52.0, l=49.0, v=5, at=999, got=1.0)})
    return xs


def test_a_formula_is_live_where_every_symbol_in_it_is(exchange):
    t = "=(MCX:GOLDM1! + MCX:SILVERM1! - MCX:CRUDEOILM1!)"
    assert KT.serves(t) and KT.only(t) and not KT.serves("=(MCX:GOLDM1! / ^GSPC)") and KT.only("=(MCX:GOLDM1! / ^GSPC)") and not KT.only("=(^NSEI / ^GSPC)")
    q = KT.last_of(t)
    assert (q["p"], q["c"], q["v"], q["at"]) == (253.0, 250.0, 0, 1003) and q["l"] <= min(q["o"], q["p"]) <= max(q["o"], q["p"]) <= q["h"]
    from ui.live import _tick
    assert _tick(t, q)[0] == t and _tick(t, q)[1] == 253.0
    KT.LAST.pop(3)
    assert KT.last_of(t) is None                                     # one symbol has not traded: no price, not a wrong one


def test_every_page_waits_for_the_first_answer(monkeypatch):
    """Two tabs that open as the server starts: the second did not wait, and an MCX chart in it fell back to NIFTY."""
    import threading
    import time
    link = KT.Link()
    monkeypatch.setattr(KT, "program", lambda: "kite")

    def check():
        time.sleep(0.3)
        link.state, link.day, link.at, link.busy = "on", KT._master_day(), time.monotonic(), False
    monkeypatch.setattr(link, "_check", check)
    got = []
    ts = [threading.Thread(target=lambda: got.append(link.look(3))) for _ in range(3)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert got == ["on"] * 3
    link.at -= 1000                                                  # the check every five minutes goes on beside the page
    t0 = time.monotonic()
    assert link.look(3) == "on" and time.monotonic() - t0 < 0.1


def test_a_click_does_not_wait_behind_its_own_hover():
    import threading
    import time
    pace, clicked, done = KT._Pace(3), threading.Event(), []
    pace.first = 1                                                   # somebody else is waiting all the while
    t = threading.Thread(target=lambda: (pace.wait(lambda: not clicked.is_set()), done.append(1)), daemon=True)
    t.start()
    time.sleep(0.15)
    assert not done
    clicked.set()
    t.join(1)
    assert done


def test_drawings_on_a_future_and_on_a_formula_are_kept():
    from engine import store as SX
    assert SX.syncable("anumaan.draw.v1.MCX:GOLD1!") and SX.syncable("anumaan.draw.v1.=(MCX:GOLDM1! + MCX:SILVERM1! - 2 * (INFY.NS / TCS.NS))")
    assert not SX.syncable("anumaan.draw.v1.<b>") and not SX.syncable('anumaan.draw.v1."x"') and not SX.syncable("other.GOLD1!")


def test_thirty_symbols_fit_everywhere():
    """The longest names Kite has, thirty of them: the formula comes through whole, and so does what is kept about its chart."""
    from engine import store
    legs = [f"MCX:CRUDEOILM{y}{m}FUT" for y in (27, 28, 29) for m in KT.MONTHS[:10]]
    t = F.ticker(F.parse(" + ".join(legs)))
    assert len(F.legs(t)) == F.MOST == 30 and D.clean_symbol(t) == t and F.legs(D.resolve(t)[1]) == tuple(legs)
    assert re.match(store.KEY_RE, f"anumaan.chart.{t}.5m")


@pytest.mark.parametrize("text", ["crude oil mini feb", "GOLDM apr 27", "gold + crude oil mini feb"])
def test_a_contract_without_kite_says_what_it_needs(text, monkeypatch):
    monkeypatch.setattr(KT.LINK, "state", "off")
    with pytest.raises(F.FormulaError, match="one contract of .* Kite"):
        typed(text)
