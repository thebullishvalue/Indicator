import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import data as D  # noqa: E402


@pytest.mark.parametrize("text,want", [
    ("RELIANCE", "NSE:RELIANCE"), ("reliance", "NSE:RELIANCE"), ("nifty", "NIFTY"), ("NSE:TCS", "NSE:TCS"), ("gc=f", "GC=F"),
    ("infosys", "NSE:INFY"), ("AAPL", "AAPL"), ("M&M", "NSE:M&M"), ("BTC-USD", "BTC-USD"), ("NYSE:INFY", "NYSE:INFY"),
    ("RELIANCE.NS", "RELIANCE.NS"), ("apple inc", "AAPL"), ("hdfc", "NSE:HDFCBANK"), ("tata", "NSE:TATASTEEL"), ("zzzz", None), ("  ", None)])
def test_what_a_trader_types_opens(text, want):
    hits = {"apple inc": [{"symbol": "AAPL"}]}
    assert D.typed(text, quote_of=lambda t: (1, 0, 0) if t == "AAPL" else None, search_of=lambda q: hits.get(q, [])) == want


def bars(close=100.0):
    i = pd.DatetimeIndex(["2026-12-23", "2026-12-24"], tz="Asia/Kolkata")
    return pd.DataFrame(dict(open=99.0, high=101.0, low=98.0, close=[99.0, close], volume=1.0), index=i)


def test_the_last_bar_closes_at_the_official_price():
    t = pd.Timestamp("2026-12-24 15:42", tz="Asia/Kolkata")
    src = bars()
    d = D._official(src, t, 97.5)
    assert d.close.iloc[-1] == 97.5 and d.low.iloc[-1] == 97.5 and d.close.iloc[0] == 99 and src.close.iloc[-1] == 100


@pytest.mark.parametrize("when,px", [("2026-12-25 15:42", 97.5), ("2026-12-24 15:42", 60.0), ("2026-12-24 15:42", None)])
def test_another_days_or_an_impossible_price_is_not_taken(when, px):
    assert D._official(bars(), pd.Timestamp(when, tz="Asia/Kolkata"), px).close.iloc[-1] == 100


# ── bars Yahoo printed on another scale ──
def _bars(closes, spread=0.01):
    c = pd.Series(closes, dtype=float, index=pd.bdate_range("2019-12-02", periods=len(closes), tz="Asia/Kolkata"))
    return pd.DataFrame(dict(open=c, high=c * (1 + spread), low=c * (1 - spread), close=c, volume=1.0))


def test_a_misprinted_run_is_left_out():
    split_twice = _bars([120, 121, 122, 12.2, 12.3, 122, 123])            # NIFTYBEES, 19 and 20 Dec 2019
    assert D.misprints(split_twice) == [3, 4]
    assert D.misprints(_bars([50, 51, 510, 52, 53])) == [2]               # EICHERMOT, 28 Jul 2005
    meta = {}
    out = D.without_misprints(split_twice, meta)
    assert len(out) == 5 and len(meta["misprints"]) == 2 and out.close.pct_change().abs().max() < 0.02


def test_real_spikes_crashes_and_splits_are_kept():
    assert D.misprints(_bars([100, 101, 40, 41, 42, 43])) == []           # a fall that stays
    assert D.misprints(_bars([17, 37, 30, 25, 22, 20])) == []             # a volatility index: up at once, down in steps
    assert D.misprints(_bars([148, 347, 193, 325, 225])) == []            # GameStop: comes back elsewhere
    assert D.misprints(_bars([100, 100, 100, 1000])) == []                # the last bar cannot be judged yet
    traded = _bars([100, 100, 190, 100, 100])                             # up and back, but through the prices between
    traded.iloc[2, traded.columns.get_loc("low")] = 101.0
    assert D.misprints(traded) == []


def test_kept_history_is_cleaned_and_kept_raw(monkeypatch):
    raw = _bars([100.0] * 80 + [10.0, 10.0] + [100.0] * 20)
    monkeypatch.setattr(D, "daily", lambda t, period="max": (raw.copy(), {}))
    out, meta, keep, how = D.daily_from("X", None)
    assert how == "full" and len(out) == 100 and len(keep) == 102 and len(meta["misprints"]) == 2


def test_a_step_and_nses_funds():
    at, move = D.price_step(_bars([100, 101, 35, 36]))
    assert round(move, 2) == -0.65 and at.day == 4 and D.price_step(_bars([100, 90, 95])) is None
    assert "NIFTYBEES.NS" in D.nse_funds() and "RELIANCE.NS" not in D.nse_funds()


# ── sessions Yahoo dropped from NSE's funds ──
def _hourly(days, closes):
    at = [d + pd.Timedelta(hours=9 + k, minutes=15) for d in days for k in range(6)]
    c = pd.Series([x for x in closes for _ in range(6)], dtype=float, index=pd.DatetimeIndex(at))
    return pd.DataFrame(dict(open=c, high=c * 1.005, low=c * 0.995, close=c, volume=1.0))


def test_a_dropped_session_and_a_close_that_never_traded_come_from_the_hourly_bars():
    days = pd.bdate_range("2026-12-14", "2026-12-24", tz="Asia/Kolkata")
    true = [297.0, 294, 292, 291.6, 292, 290.5, 287.8, 282.4, 283.5]
    full = pd.DataFrame({k: true for k in ("open", "high", "low", "close")} | {"volume": 1.0}, index=days)
    yahoo = full.drop(days[4])                                              # MON100: no 18 Dec, and 252.05 on 21 Dec
    yahoo.loc[days[5], ["open", "low", "close"]] = 252.05
    assert D.doubtful(yahoo, 30) and not D.doubtful(full, 30)
    meta = {}
    out = D.from_hourly(yahoo, _hourly(days, true), meta)
    assert list(out.close) == true and meta["filled"] == [days[4], days[5]]
    meta = {}
    assert D.from_hourly(full, _hourly(days, true), meta) is full and not meta


def test_a_weekday_missing_before_the_markets_day_is_noticed():
    s = lambda *ds: [int(pd.Timestamp(d, tz="Asia/Kolkata").timestamp()) + 33300 for d in ds]
    r = lambda *ds: dict(meta=dict(regularMarketTime=s("2026-12-22")[0], gmtoffset=19800), timestamp=s(*ds))
    assert D._lost_session(r("2026-12-17", "2026-12-22")) and not D._lost_session(r("2026-12-21", "2026-12-22"))
    monday = dict(meta=dict(regularMarketTime=s("2026-12-21")[0], gmtoffset=19800), timestamp=s("2026-12-18", "2026-12-21"))
    assert not D._lost_session(monday)                                      # a weekend is not a lost session


def test_a_lender_is_known_by_what_it_files():
    from ui.desk import lender
    s = lambda *v: pd.Series(v, dtype=float)
    none = s(float("nan"), float("nan"))
    assert lender(none, none, s(150, 140), s(3100, 2900), s(5260, 5000))            # HDFC Bank
    assert not lender(none, none, s(-0.2, 1), s(2.8, 2.7), s(391, 380))             # HDFC Life
    assert not lender(s(121, 112), s(270, 242), s(-11, -10), none, s(2178, 1950))   # Reliance


def test_a_price_has_one_number_of_decimals():
    """The header, the lists, the alerts and the chart all ask this; each used to decide for itself."""
    import pandas as pd
    from engine import data as D
    assert D.decimals_of("^INDIAVIX", 12.655) == 4 and D.decimals_of("^NSEI", 25280.4) == 2
    assert D.decimals_of("IDEA.NS", 7.31) == 2 and D.decimals_of("F", 9.8) == 2 and D.decimals_of("PENNY", 0.42) == 4
    assert D.decimals_of("EURUSD=X", 1.0845) == 5 and D.decimals_of("EURPLN=X", 4.25) == 4 and D.decimals_of("ADA-USD", 0.35) == 4
    assert f"{3.22e-06:.{D.decimals_of('SHIB-USD', 3.22e-06)}f}" == "0.000003220"
    assert D.decimals_of("X", None) == 4 and D.decimals_of("X", float("nan")) == 4
    tiny = pd.DataFrame({"close": [3.1e-06, 3.2e-06]})
    assert D.mintick_of({"priceHint": 5}, tiny) < 1e-08          # Yahoo's hint is three times the price
    assert D.mintick_of({"priceHint": 2}, pd.DataFrame({"close": [1228.8]})) == 0.01


def test_a_share_is_known_by_its_name():
    from engine import data as D
    assert D.name_of("RELIANCE.NS")[0] == "RELIANCE" and "Reliance" in D.name_of("RELIANCE.NS")[1]
    assert D.name_of("AAPL") == ("AAPL", "AAPL") and D.name_of("NOSUCH.NS") == ("NOSUCH", "NOSUCH")


@pytest.mark.parametrize("typed_, ticker", [
    ("NSE:TCS", "TCS.NS"), ("BSE:TCS", "TCS.BO"), ("LSE:VOD", "VOD.L"), ("HKEX:700", "0700.HK"), ("TSX:RY", "RY.TO"), ("NASDAQ:AAPL", "AAPL"),
    ("NYSE:BRK.B", "BRK-B"), ("CRYPTO:BTC", "BTC-USD"), ("BINANCE:SOLUSDT", "SOL-USD"), ("FX:EURINR", "EURINR=X"), ("NSE:NIFTY", "^NSEI"),
    ("TVC:GOLD", "GC=F"), ("FOO:ABC", "FOO:ABC"), ("OANDA:XAUUSD", "OANDA:XAUUSD")])
def test_an_exchange_prefix_opens_that_exchanges_listing(typed_, ticker):
    """LSE:VOD opened the New York listing, in dollars, under London's name; CRYPTO:BTC a fund at $22."""
    assert D.resolve(typed_)[1] == ticker


def test_an_unknown_exchange_is_named():
    assert "FOO" in D.hint("FOO:ABC") and "XAUUSD" not in D.hint("OANDA:XAUUSD") and "Spot gold" in D.hint("OANDA:XAUUSD")


class _Yahoo:
    """yfinance's Ticker on three daily bars, with the market's time in one of the forms its versions give."""
    def __init__(self, rmt):
        ix = pd.date_range("2026-12-28", periods=3, tz="America/New_York")
        self.df = pd.DataFrame(dict(Open=100.0, High=103.0, Low=99.0, Close=[100.0, 101.0, 102.0], Volume=1.0), index=ix)
        self.history_metadata = dict(exchangeTimezoneName="America/New_York", regularMarketPrice=105.0, regularMarketTime=rmt,
                                     currentTradingPeriod=dict(regular=dict(start=1798727400, end=1798750800)))

    def history(self, interval="1d", **k):
        return self.df if interval == "1d" else self.df.iloc[:0]


@pytest.mark.parametrize("form", [lambda t: t, lambda t: int(t.timestamp()), lambda t: float(t.timestamp()), lambda t: t.tz_convert("UTC").tz_localize(None), lambda t: None, lambda t: "soon"])
def test_a_futures_new_session_is_quoted_before_its_daily_bar(monkeypatch, form):
    """1.38.1: with no hourly bars either, the watchlist showed the last session's price. 1.38.2: the market's time came as bare
    seconds from another yfinance, and one symbol took the whole watchlist down."""
    import yfinance as yf
    t = pd.Timestamp("2026-12-31 05:00", tz="America/New_York")
    known = isinstance(D._when(form(t), None), pd.Timestamp)
    monkeypatch.setattr(yf, "Ticker", lambda s: _Yahoo(form(t)))
    assert D.quote("GC=F")[:2] == ((105.0, 3.0) if known else (102.0, 1.0)) and D.quote("AAPL")[:2] == (102.0, 1.0)
    got = D.daily("GC=F", "1mo")[1]
    assert got["regularMarketTime"] == (t if known else None) and got["currentTradingPeriod"]["regular"]["start"].tzinfo is not None


def test_one_symbol_that_cannot_be_read_does_not_take_the_others(monkeypatch):
    monkeypatch.setattr(D, "daily", lambda s, *a, **k: (None, None) if s == "GC=F" else (_Yahoo(None).df.rename(columns=str.lower), {}))
    assert D.quote("GC=F") is None and D.quote("SI=F")[0] == 102.0
