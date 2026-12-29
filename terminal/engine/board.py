"""One instrument's row on the Board: its returns and the script's reading of its last daily bar, from the same bars and
the same functions as its own chart, so the two cannot differ."""
from __future__ import annotations

import math

import pandas as pd

from engine import anumaan as P
from engine.table import words


def since(c: pd.Series, at: pd.Timestamp, points: bool = False) -> float | None:
    """The change from the last close at or before a date: the one way a window's return is measured, on every page. points: in price, not percent."""
    ref = c[c.index <= at]
    if points and len(ref):
        return float(c.iloc[-1]) - float(ref.iloc[-1])
    if ref.empty or not float(ref.iloc[-1]):
        return None
    return (float(c.iloc[-1]) - float(ref.iloc[-1])) / abs(float(ref.iloc[-1]))         # a formula's price can be under zero


def window(c: pd.Series, ytd: bool = False, points: bool = False, **ago) -> float | None:
    """since(), counted back from the last bar: days=7, months=1, or the year so far."""
    t = c.index[-1]
    return since(c, pd.Timestamp(year=t.year, month=1, day=1, tz=c.index.tz) - pd.Timedelta(seconds=1) if ytd else t - pd.DateOffset(**ago), points)


def at_price(r: dict, last: float | None) -> dict:
    """A row's returns and its place in the range at the price shown beside them. The bars are read every few minutes and the
    quote is newer: with the market open, 1D came from one price and 1W, 1M and YTD from another."""
    c = r.get("close")
    if not c or not last or last == c or min(c, last) <= 0 or abs(last / c - 1) > 0.25:
        return r
    out = dict(r, **{k: ((1 + r[k] / 100) * last / c - 1) * 100 for k in ("w1", "m1", "ytd") if r.get(k) is not None})
    lo, hi = min(r["lo"], last), max(r["hi"], last)
    if hi > lo:
        out["pos"] = (last - lo) / (hi - lo) * 100
    return out


def row(daily: pd.DataFrame, inputs: P.Inputs) -> dict:
    """trend, ladder, risk, exposure (with N to sort by and C for the tone), w1, m1, ytd (%), pos (0-100 in the 52-week range),
    and the close, lo and hi they were read at.
    None where there is no reading yet."""
    d = daily.iloc[-P.CALC_BARS:]
    c = d["close"].astype(float).dropna()
    out = dict.fromkeys(("w1", "m1", "ytd", "pos", "trend", "trendN", "trendC", "ladder", "ladderN", "ladderC", "risk", "riskN", "riskC", "exp"))
    if len(c) < 2:
        return out
    pct = lambda v: None if v is None else v * 100      # noqa: E731
    out.update(w1=pct(window(c, days=7)), m1=pct(window(c, months=1)), ytd=pct(window(c, ytd=True)))
    out["close"] = float(c.iloc[-1])
    yr = d[d.index > d.index[-1] - pd.DateOffset(years=1)]
    lo, hi = float(yr.low.min()), float(yr.high.max())
    out.update(lo=lo, hi=hi)
    if hi > lo:
        out["pos"] = min(100.0, max(0.0, (float(c.iloc[-1]) - lo) / (hi - lo) * 100))
    if len(d) < 30:
        return out
    e = P.run(d, inputs)
    s, t = e["series"], e["n"] - 1
    ok = lambda x: x is not None and not (isinstance(x, float) and math.isnan(x)) and x == x      # noqa: E731
    if not ok(s["sig"][t]):
        return out
    W = words(e, t)
    if ok(s["T"][t]):
        out.update(trend=W["trTxt"].replace("−0.0", "0.0").replace("+0.0", "0.0"), trendN=float(s["T"][t]), trendC={2: "up", 0: "down"}.get(int(s["trRaw"][t]), ""))
    if s["ladOk"][t]:
        up, dn = int(s["ladUp"][t]), int(s["ladDn"][t])
        out.update(ladder=W["ladShort"], ladderN=up - dn, ladderC="up" if up > dn else "down" if dn > up else "")
    if s["regOk"][t]:
        moving = "" if s["rmS"][t] == 1 or not ok(s["rMom"][t]) else f" · {W['rmWord']}"
        out.update(risk=W["regTxt"] + moving, riskN=int(s["regRaw"][t]) * 10 + (int(s["rmS"][t]) if ok(s["rmS"][t]) else 1),
                   riskC="warn" if s["regRaw"][t] == 2 or s["rmS"][t] == 2 else "")
    for k in ("trend", "ladder", "risk"):               # too short a history for this one yet
        out[k] = out[k] or "too few bars"
    if ok(s["E"][t]):
        out["exp"] = float(s["E"][t]) * 100
    return out
