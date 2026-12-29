"""What the bottom tabs claim, tested: is the cone better than a plain one, is the dial better than holding less, did
anything follow a signal, and is a miss of the target more than chance. Pure functions of the engine's output.

Why the cone's own hit rate is not enough: the script moves each band after every miss until the misses run at their
target (online quantile tracking), so its long-run rate comes out near 80% whatever its skill. Width has to be paid for
as well, which is what the interval score does (Gneiting and Raftery, 2007): width, plus 2/alpha times any overshoot.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

NAN = float("nan")
PLAIN = 1000          # the plain range: the same share of this chart's last 1,000 moves of that length
LOUD = 2.9            # |z| for one of twelve signals to stand out: 5% shared among twelve looks (Bonferroni)


def off_target(rate: float, target: float, n: int, h: int, tol: float = 0.03) -> bool:
    """More than `tol` from the target and more than two standard errors, counting overlapping h-bar forecasts as n / h."""
    if rate != rate or not n:
        return False
    return abs(rate - target) > max(tol, 2.0 * math.sqrt(target * (1.0 - target) / max(n / h, 1.0)))


def cone_skill(e: dict, close: np.ndarray, i: int, h: int) -> dict:
    """Horizon i's cone against the plain range of the last PLAIN moves, both as they stood at each bar. skill: how much
    lower the cone's interval score is (above 0: better). na until there are 20 separate horizons to judge. Kept with the
    reading it judges: the Forecast, the Plan and the Audit all ask."""
    kept = e.setdefault("cone_skill", {})
    if (i, h) not in kept:
        kept[(i, h)] = _cone_skill(e, close, i, h)
    return dict(kept[(i, h)])


def _cone_skill(e: dict, close: np.ndarray, i: int, h: int) -> dict:
    s = e["series"]
    alpha = 1.0 - e["inputs"].cover / 100.0
    lc = np.log(np.asarray(close, float)[-e["n"]:])
    n = len(lc)
    out = dict(skill=NAN, held=NAN, plain=NAN, n=0)
    if n < PLAIN + 21 * h:
        return out
    past, fut = np.full(n, NAN), np.full(n, NAN)
    past[h:] = lc[h:] - lc[:-h]
    fut[:-h] = past[h:]
    w = s["sig"] * math.sqrt(h)
    roll = pd.Series(past).rolling(PLAIN)
    ranges = ((-s[f"qD{i}"] * w, s[f"qU{i}"] * w), (roll.quantile(alpha / 2).to_numpy(), roll.quantile(1 - alpha / 2).to_numpy()))
    ok = np.isfinite(fut) & np.all([np.isfinite(x) for r in ranges for x in r], axis=0)
    if ok.sum() < 20 * h:
        return out
    y = fut[ok]
    score, held = [], []
    for lo, hi in ranges:
        lo, hi = lo[ok], hi[ok]
        score.append(float(np.mean((hi - lo) + 2 / alpha * (np.maximum(lo - y, 0) + np.maximum(y - hi, 0)))))
        held.append(float(np.mean((y >= lo) & (y <= hi))))
    return dict(skill=1 - score[0] / score[1] if score[1] > 0 else NAN, held=held[0], plain=held[1], n=int(ok.sum()))


def dial_record(e: dict) -> dict | None:
    """Following the dial, holding a constant share of the same average size, and buy and hold. The constant share is
    the fair rival: any smaller position falls less, so only the difference from it is the dial's timing.
    t: the difference in Sharpe from buy and hold, in standard errors."""
    s, L = e["series"], e["last"]
    ok = np.isfinite(s["pF"]) & np.isfinite(s["pH"])
    if ok.sum() < 250 or not L["bpy"] == L["bpy"]:
        return None
    f, h = s["pF"][ok], s["pH"][ok]
    held = np.r_[NAN, NAN, s["E"][:-2]][ok]
    avg = float(np.mean(held))

    def row(r):
        eq = np.cumprod(1 + r)
        sd = r.std()
        return dict(cagr=float(eq[-1] ** (1 / L["yrs"]) - 1) if eq[-1] > 0 and L["yrs"] > 0 else NAN, vol=float(sd * math.sqrt(L["bpy"])),
                    sharpe=float(r.mean() / sd * math.sqrt(L["bpy"])) if sd > 0 else NAN,
                    dd=float((eq / np.maximum(np.maximum.accumulate(eq), 1.0) - 1).min()))
    if not (f.std() > 0 and h.std() > 0):
        return None
    d = f / f.std() - h / h.std()
    return dict(dial=row(f), same=row(avg * h), hold=row(h), avg=avg, t=float(d.mean() / d.std() * math.sqrt(len(d))) if d.std() > 0 else 0.0)


def after_signals(e: dict, last: int | None = None) -> list[dict]:
    """For each alert: how often it fired, when last, and the next H bars after it (from the next open, in σ) against
    every bar's. Visits count as independent at least H bars apart. last: the last finished bar's position."""
    y, H, n = e["series"]["yOut"], int(e["inputs"].H), e["n"]
    last = n - 1 if last is None else last
    allv = y[np.isfinite(y)]
    mu, sd = (float(allv.mean()), float(allv.std())) if len(allv) else (NAN, NAN)
    out = []
    for name, arr in e["alerts"].items():
        at = np.flatnonzero(np.asarray(arr, bool)[:last + 1])
        done = at[at + H < n]
        done = done[np.isfinite(y[done + H])]
        ind, prev = 0, -10 ** 9
        for i in done:
            if i - prev >= H:
                ind, prev = ind + 1, i
        v = y[done + H]
        edge = float(v.mean()) - mu if len(v) else NAN
        z = edge / (sd / math.sqrt(ind)) if ind >= 5 and sd > 0 else NAN
        out.append(dict(name=name, fired=len(at), last=int(at[-1]) if len(at) else None, independent=ind, edge=edge, z=z,
                        higher=float((v > 0).mean()) if len(v) else NAN,
                        verdict="never fired" if not len(at) else "too few" if z != z else "stands out" if abs(z) >= LOUD else "within chance"))
    return out


def by_period(e: dict, parts: int = 5) -> list[dict]:
    """The cone and the stops in equal stretches of the chart's history: a rate held on average can hide a bad stretch."""
    s = e["series"]
    at = np.flatnonzero(s["settled"].astype(bool))
    if len(at) < parts * 10 * e["inputs"].H:
        return []
    miss = s["mU"] | s["mD"]
    return [dict(a=int(b[0]), b=int(b[-1]), n=len(b), held=float(1 - miss[b].mean()), long=float(s["mS"][b].mean()),
                 short=float(s["mR"][b].mean())) for b in np.array_split(at, parts)]


# ── when a horizon ends ──
def always_open(idx: pd.DatetimeIndex) -> bool:
    return bool((idx[-400:].dayofweek == 5).any()) and bool((idx[-400:].dayofweek == 6).any())


def horizon_end(idx: pd.DatetimeIndex, h: int, tf: str, sec: int) -> str:
    """When h bars from the last one will be, as a trader would say it: a date (holidays unknown, so "about"), or how
    many sessions for an intraday chart of a market that closes."""
    t = idx[-1]
    if tf == "M":
        return f"{t + pd.DateOffset(months=h):%b %Y}"
    if tf == "W":
        return f"{t + pd.Timedelta(days=7 * h):%d %b %Y}"
    if tf == "D":
        return f"{t + pd.Timedelta(days=h) if always_open(idx) else pd.Timestamp(np.busday_offset(t.date(), h, roll='forward')):%d %b %Y}"
    if always_open(idx):
        return f"{t + pd.Timedelta(seconds=sec * h):%d %b %H:%M}"
    per = pd.Series(1, index=idx[-1500:].normalize()).groupby(level=0).sum().median()
    x = h / per if per else NAN
    return "—" if x != x else f"{x:.1f} sessions" if round(x, 1) != 1 else "1 session"


def bars_until(idx: pd.DatetimeIndex, when: pd.Timestamp, tf: str) -> int | None:
    """Bars from the last one to a date, on a daily or weekly chart."""
    if when is None or tf not in ("D", "W"):
        return None
    a, b = idx[-1].date(), when.tz_convert(idx.tz).date() if idx.tz is not None and when.tzinfo is not None else when.date()
    if b <= a:
        return None
    return int(np.busday_count(a, b)) if tf == "D" else max(1, math.ceil((b - a).days / 7))


def reach(e: dict, df: pd.DataFrame, price: float, h: int, upto: int | None = None) -> dict:
    """How often this chart covered the distance to `price` within h bars. The distance is counted in the risk forecast's own
    moves, so a bar from a calm month and one from a wild one are asked the same question. touched: any high or low got
    there; beyond: the close h bars later was past it. n: separate h-bar stretches. upto: judge the history before a bar."""
    n = e["n"]
    c, hi, lo = (df[k].to_numpy(float)[-n:] for k in ("close", "high", "low"))
    t = n - 1 if upto is None else upto
    sig = e["series"]["sig"]
    out = dict(touched=NAN, beyond=NAN, n=0)
    if not (price > 0 and sig[t] == sig[t]) or price == c[t]:
        return out
    d = math.log(price / c[t]) / (sig[t] * math.sqrt(h))              # signed, in h-bar moves
    end = t - h                                                       # the last bar whose h bars are complete at t
    if end < 20 * h:
        return out
    # the furthest high (or low) of the h bars after each bar
    ext = pd.Series(hi if d > 0 else lo)[::-1].rolling(h).agg("max" if d > 0 else "min")[::-1].shift(-1).to_numpy()[:end + 1]
    w = sig[:end + 1] * math.sqrt(h)
    far, fin = np.log(ext / c[:end + 1]) / w, np.log(c[h:end + h + 1] / c[:end + 1]) / w
    ok = np.isfinite(far) & np.isfinite(fin)
    if ok.sum() < 20 * h:
        return out
    s = 1.0 if d > 0 else -1.0
    return dict(touched=float(np.mean(s * far[ok] >= s * d)), beyond=float(np.mean(s * fin[ok] >= s * d)), n=int(ok.sum() // h))
