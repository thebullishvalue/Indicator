"""Part 3: the signal, once, on the samples it was not chosen on.   python3 judge.py -> out/judge.csv, out/judge_other.csv"""
import json, os, sys
import numpy as np, pandas as pd
from base import DATA, HS, Data, by_date, excess, numbers, nw, words
from choose import score
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
f = json.load(open(f"{OUT}/score.json"))


def state(s, cuts):
    """1 UP, -1 DOWN, 0 nothing, along one share's own bars: starts beyond an outer cut-off, lasts to the inner one."""
    lo, lo2, hi2, hi = cuts; out = np.zeros(len(s), np.int8); st = 0
    for i, v in enumerate(s):
        if np.isnan(v): st = 0
        elif v >= hi: st = 1
        elif v <= lo: st = -1
        elif (st == 1 and v < hi2) or (st == -1 and v > lo2): st = 0
        out[i] = st
    return out


def states(D, kind):
    x, w = numbers(D.F), words(D.F); s = np.full(D.ready.shape, np.nan); s[D.ready] = score(f[kind], x[D.ready].astype(float), w[D.ready])
    S = np.zeros(s.shape, np.int8); start = np.zeros(s.shape, bool)
    for j in range(s.shape[1]):
        k = np.where(D.traded[:, j])[0]; q = state(s[k, j], f[kind]["cuts"]); S[k, j] = q; start[k[1:], j] = (q[1:] != q[:-1]) & (q[1:] != 0)
    return S, start


if __name__ == "__main__":
    D = Data(DATA); S, start = states(D, f["chosen"])
    Y = lambda a, b: ((D.year >= a) & (D.year <= b))[:, None]                 # noqa: E731
    SAM = {"A 2007-16 (chosen on)": (D.A, Y(2007, 2016)), "A 2017-26": (D.A, Y(2017, 2026)), "C 2007-16": (D.C, Y(2007, 2016)), "C 2017-26": (D.C, Y(2017, 2026))}
    for g, G in (("A", D.A), ("C", D.C)):
        for a, b in ((2007, 2011), (2012, 2016), (2017, 2021), (2022, 2026)): SAM[f"{g} {a}-{b % 100}"] = (G, Y(a, b))
    rows, keep = [], {}
    for h in HS:
        raw = D.fwd(h); E = {k: excess(raw, G & D.ready) for k, G in (("A", D.A), ("C", D.C))}
        for n, (G, y) in SAM.items():
            m = G & D.ready & y; e = E[n[0]]; r = dict(sample=n, h=h)
            for k, v in (("up", 1), ("none", 0), ("down", -1)):
                s, c = by_date(e, m & (S == v)); o, _ = by_date(raw, m & (S == v)); z = e[m & (S == v)]; w = raw[m & (S == v)]
                r |= {k: np.nanmean(s), f"{k}_t": nw(s, h), f"{k}_own": np.nanmean(o), f"{k}_beat": (z[np.isfinite(z)] > 0).mean(), f"{k}_rose": (w[np.isfinite(w)] > 0).mean(), f"{k}_share": (S[m] == v).mean()}
                keep[k] = s
            d = keep["up"] - keep["down"]; r |= dict(spread=np.nanmean(d), spread_t=nw(d, h), all_own=np.nanmean(by_date(raw, m)[0]))
            for k, v in (("up", 1), ("down", -1)): s, c = by_date(e, m & start & (S == v)); r |= {f"{k}_start": np.nanmean(s), f"{k}_start_t": nw(s, h), f"{k}_marks": int(c.sum()), f"{k}_marks_year": c.sum() / m.sum() * 250}
            rows.append(r)
    J = pd.DataFrame(rows); J.to_csv(f"{OUT}/judge.csv", index=False); pd.options.display.width = 250
    show = J.copy(); 
    for c in show.columns[2:]:
        if not (c.endswith("_t") or "marks" in c): show[c] = (show[c] * 100).round(2)
    print(show[show.h == 21].round(2).T.to_string()); print(show[["sample", "h", "spread", "spread_t", "up", "up_t", "down", "down_t"]][:0 or None].query("sample in ['A 2017-26','C 2007-16','C 2017-26']").round(2).to_string())
    q = J[J.h == 21].set_index("sample"); T = ["A 2017-26", "C 2007-16", "C 2017-26"]; L = T[::2]
    print("1 spread:", all(q.spread[k] > 0 and q.spread_t[k] >= 3 for k in T)); print("2 UP:", all(q.up_t[k] >= 2 for k in L), "DOWN:", all(q.down_t[k] <= -2 for k in L))
    print("4 own:", all(q.up_own[k] > q.all_own[k] > q.down_own[k] for k in T))
    raw = D.fwd(21); o = []
    for kind in ("S1", "S2", "S3", "S4", "S5"):                                # described only: what the other readings would have added
        S2, _ = states(D, kind) if kind != "S1" else (S, 0)
        for n in T:
            G, y = SAM[n]; m = G & D.ready & y; e = excess(raw, G & D.ready); d = by_date(e, m & (S2 == 1))[0] - by_date(e, m & (S2 == -1))[0]; o.append(dict(score=kind, sample=n, spread=np.nanmean(d) * 100, t=nw(d, 21)))
    o = pd.DataFrame(o); o.to_csv(f"{OUT}/judge_other.csv", index=False); print(o.pivot(index="score", columns="sample", values=["spread", "t"]).round(2).to_string())
