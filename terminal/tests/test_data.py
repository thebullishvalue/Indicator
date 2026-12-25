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
