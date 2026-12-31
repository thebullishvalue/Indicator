"""Part 1 on group A 2007-16 alone.   RAIL_DATA=eight.npz python3 choose.py -> out/choice.csv, out/logic.json, out/correlation.csv, out/ic.csv"""
import numpy as np, pandas as pd
from logic import *
D = Data(); M = D.G["A"] & D.ready; m = M & D.years(2007, 2016); d = np.where(m)[0]
x = np.moveaxis(D.F, 0, -1)[m]; sd = x.std(0); x = (x / sd).astype(np.float32); nD = len(D.dates)
Y = {h: excess(D.fwd(h), M)[m].astype(float) for h in (21, 63)}; yr = D.year[d]
pd.DataFrame(pd.DataFrame(x[::5]).rank().corr().to_numpy(), NAMES, NAMES).round(3).to_csv(f"{OUT}/correlation.csv")
target = lambda k: np.nan_to_num(np.clip(Y[21][k], -.5, .5) / np.nanstd(Y[21]) + np.clip(Y[63][k], -.8, .8) / np.nanstd(Y[63]))      # noqa: E731
fin = np.isfinite(Y[21]) & np.isfinite(Y[63]); every = d % 5 == 0
# each reading's own rank correlation with what followed, by date
ic = []
for h in (21, 63):
    R = []
    for t in np.unique(d[fin])[::1]:
        k = np.where((d == t) & fin)[0] if False else slice(*np.searchsorted(d, [t, t + 1])); y = Y[h][k]; g = np.isfinite(y)
        if g.sum() < 100: continue
        q = x[k][g].argsort(0).argsort(0).astype(float); q -= q.mean(0); q /= np.sqrt((q * q).sum(0)); z = y[g].argsort().argsort().astype(float); z -= z.mean(); R.append(q.T @ z / np.sqrt(z @ z))
    R = np.array(R); ic += [dict(h=h, reading=n, ic=R[:, i].mean(), t=nw(R[:, i], h)) for i, n in enumerate(NAMES)]
ic = pd.DataFrame(ic); ic.to_csv(f"{OUT}/ic.csv", index=False); print(ic.pivot(index="reading", columns="h", values=["ic", "t"]).round(3).loc[list(NAMES)].to_string(), flush=True)
from sklearn.ensemble import HistGradientBoostingRegressor as GB
S = {k: score(k, x) for k in ORDER[:5]}; cut = {}
S |= {k: np.full(len(d), np.nan) for k in ("L5", "L6", "X")}; Q = {}
for y0 in np.unique(yr):
    te = yr == y0; lo, hi = d[te].min(), d[te].max(); tr = ((d < lo - 63) | (d > hi + 63)) & fin & every
    for k, f in (("L5", lambda v: v), ("L6", fast)):
        w = ridge(f(x[tr]), target(tr), d[tr]); S[k][te] = f(x[te]) @ w; q = np.quantile(f(x[tr]) @ w, [.2, .8]); S[k][te] = np.where(S[k][te] >= q[1], 1, np.where(S[k][te] <= q[0], -1, 0))
    n = np.maximum(np.bincount(d[tr]), 1); mo = GB(max_iter=80, learning_rate=.07, max_leaf_nodes=16, min_samples_leaf=2000, random_state=0).fit(x[tr], target(tr), sample_weight=1 / n[d[tr]])
    q = np.quantile(mo.predict(x[tr]), [.2, .8]); p = mo.predict(x[te]); S["X"][te] = np.where(p >= q[1], 1, np.where(p <= q[0], -1, 0))
res = []
for k, s in S.items():
    if k in ORDER[:5]: q = np.quantile(s, [.2, .8]); s = np.where(s >= q[1], 1, np.where(s <= q[0], -1, 0))
    r = dict(score=k)
    for h in (21, 63):
        a, b = mean_by(d, Y[h], s == 1, nD), mean_by(d, Y[h], s == -1, nD); r |= {f"up{h}": np.nanmean(a) * 100, f"down{h}": np.nanmean(b) * 100, f"gap{h}": np.nanmean(a - b) * 100, f"t{h}": nw(a - b, h)}
    r["mean_t"] = (r["t21"] + r["t63"]) / 2; res.append(r)
R = pd.DataFrame(res).set_index("score"); R.to_csv(f"{OUT}/choice.csv"); print(R.round(2).to_string())
c = R.loc[list(ORDER)].mean_t.sort_values(ascending=False); picks = [c.index[0]] + ([c.index[1]] if c.iloc[0] - c.iloc[1] <= .3 else []); print("to the judge:", picks)
W = {"L5": ridge(x[fin & every], target(fin & every), d[fin & every]).tolist(), "L6": ridge(fast(x[fin & every]), target(fin & every), d[fin & every]).tolist()}
json.dump(dict(sd=sd.tolist(), picks=picks, w=W, cuts={k: np.quantile(score(k, x, W.get(k)), [.2, .4, .6, .8]).tolist() for k in ORDER}, stretch_top=float(np.quantile(np.abs(blocks(x)[1]), 2 / 3))), open(f"{OUT}/logic.json", "w"), indent=1)
print("weights", dict(zip(NAMES, np.round(W["L5"], 3))))
