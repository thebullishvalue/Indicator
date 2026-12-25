import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import anumaan as A, data as D, evidence as EV  # noqa: E402


@pytest.fixture(scope="module")
def chart():
    rng = np.random.default_rng(7)
    n = 2600
    r = rng.standard_t(5, n) * 0.008
    c = 100 * np.exp(np.cumsum(r))
    o = np.r_[100, c[:-1]] * np.exp(rng.normal(0, 0.002, n))
    df = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.003, low=np.minimum(o, c) * 0.997, close=c, volume=1.0),
                      index=pd.bdate_range("2016-01-01", periods=n, tz="Asia/Kolkata"))
    return A.run(df), df


def test_a_miss_counts_only_past_chance():
    assert not EV.off_target(0.75, 0.80, 250, 10)       # 25 separate forecasts: five points is noise
    assert EV.off_target(0.75, 0.80, 20000, 10)
    assert not EV.off_target(0.79, 0.80, 10 ** 7, 10)   # beyond chance, but too small to matter
    assert not EV.off_target(float("nan"), 0.8, 100, 10)


def test_the_cone_is_judged_against_a_plain_range(chart):
    e, df = chart
    k = EV.cone_skill(e, df.close.to_numpy(float), 1, 10)
    assert k["n"] > 1000 and abs(k["skill"]) < 0.25 and 0.6 < k["plain"] < 0.95
    assert EV.cone_skill(e, df.close.to_numpy(float), 3, 2000)["n"] == 0


def test_the_dial_is_judged_against_the_same_size_held(chart):
    r = EV.dial_record(chart[0])
    assert 0 < r["avg"] <= 1 and r["same"]["vol"] == pytest.approx(r["avg"] * r["hold"]["vol"])
    assert r["same"]["sharpe"] == pytest.approx(r["hold"]["sharpe"]) and r["same"]["dd"] >= r["hold"]["dd"]


def test_signals_leave_out_the_bar_still_forming(chart):
    e, _ = chart
    name = next(iter(e["alerts"]))
    full = EV.after_signals(e)
    cut = EV.after_signals(e, e["n"] - 2)
    arr = np.asarray(e["alerts"][name], bool)
    assert full[0]["fired"] == arr.sum() and cut[0]["fired"] == arr[:-1].sum()
    assert all(x["independent"] <= x["fired"] for x in full)


def test_reach_is_monotone_and_never_reads_ahead(chart):
    e, df = chart
    c = float(df.close.iloc[-1])
    near, far = EV.reach(e, df, c * 1.01, 10), EV.reach(e, df, c * 1.08, 10)
    assert 1 >= near["touched"] > far["touched"] >= 0 and near["touched"] >= near["beyond"]
    assert EV.reach(e, df, c * 1.01, 40)["touched"] > near["touched"]
    t = 2000
    p = float(df.close.iloc[t]) * 0.98
    before = EV.reach(e, df, p, 10, upto=t)
    df2 = df.copy()
    df2.iloc[t + 1:, :4] *= 3
    assert EV.reach(e, df2, p, 10, upto=t) == before


def test_when_a_horizon_ends():
    d = pd.bdate_range(end="2026-12-24", periods=500, tz="Asia/Kolkata")
    assert EV.horizon_end(d, 10, "D", 86400) == "07 Jan 2027"
    coin = pd.date_range(end="2026-12-24", periods=500, tz="UTC")
    assert EV.horizon_end(coin, 10, "D", 86400) == "03 Jan 2027"
    assert EV.bars_until(d, pd.Timestamp("2027-01-15", tz="UTC"), "D") == 16
    assert EV.bars_until(d, pd.Timestamp("2027-01-15", tz="UTC"), "1h") is None


def test_lots_and_money():
    assert D.future_lot("^NSEI") and D.future_lot("RELIANCE.NS") and D.future_lot("GC=F") == 100 and D.future_lot("AAPL") is None
    assert D.money_unit("USX") == ("USD", 0.01) and D.money_unit("GBp") == ("GBP", 0.01) and D.money_unit("INR") == ("INR", 1.0)
