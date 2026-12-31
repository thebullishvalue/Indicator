"""The one phase that passed: the level, the confirming groups, and starts, years and cut-offs.   RAIL_DATA=eight.npz python3 stress.py"""
import numpy as np, pandas as pd
from logic import *
D = Data(); J = table(); c = np.array(J["cuts"]["L0"]) * J["sd"][T]; nT, nS = D.ready.shape; X = D.F[T]
print("trend cuts", c.round(2))
st = np.zeros((nT, nS), np.int8); s = np.zeros(nS, np.int8)
for i in range(nT):                         # sessions a share did not trade keep its state, as its own chart does
    v = X[i]; tr = D.traded[i]; n = s.copy(); n[(s == 1) & (v < c[2])] = 0; n[(s == -1) & (v > c[1])] = 0; n[v >= c[3]] = 1; n[v <= c[0]] = -1; n[np.isnan(v)] = 0
    s = np.where(tr, n, s).astype(np.int8); st[i] = np.where(tr, s, 0)
def by(x, m):
    k = m & np.isfinite(x); n = k.sum(1); return np.where(n > 0, np.where(k, x, 0).sum(1) / np.maximum(n, 1), np.nan)
f = lambda v, h: f"{np.nanmean(v) * 100:+.2f} ({nw(v, h):.1f})"      # noqa: E731
rows = []; pct = (D.F[PRK] + 1) * 50
for g, a, b in (("A", 2007, 2016), ("B", 2007, 2016), ("B", 2017, 2026), ("B", 2007, 2026), ("A", 2017, 2026), ("C", 2017, 2026)):
    for h in (21, 63):
        E = excess(D.fwd(h), D.G[g] & D.ready); m = D.G[g] & D.ready & D.years(a, b)
        for side, nm in ((1, "stronger"), (-1, "weaker")):
            on = m & (st == side); r = dict(sample=f"{g} {a % 100:02d}-{b % 100}", h=h, side=nm)
            for lab, k in (("calm", pct < 100 / 3), ("mid", (pct >= 100 / 3) & (pct <= 200 / 3)), ("stressed", pct > 200 / 3)): r[lab] = f(by(E, on & k), h)
            r["stressed - rest"] = f(by(E, on & (pct > 200 / 3)) - by(E, on & (pct <= 200 / 3)), h)
            for q in (60, 75, 80): r[f">{q}"] = f(by(E, on & (pct > q)) - by(E, on & (pct <= q)), h)
            r["share"] = round((on & (pct > 200 / 3)).sum() / on.sum(), 2); rows.append(r)
o = pd.DataFrame(rows); o.to_csv(f"{OUT}/stress.csv", index=False); pd.options.display.width = 300; print(o.to_string())
