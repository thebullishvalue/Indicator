"""Before anything: the known pull-back mark comes out as published, and the returns are Vyapti's.   python3 check.py <vyapti-data>"""
import glob, sys
import numpy as np, pandas as pd
from base import DATA, Data, by_date, excess, nw
D = Data(DATA)
u, T = D.F[0], D.F[1]
up = np.full_like(u, np.nan); 
for j in range(u.shape[1]):
    k = np.where(D.traded[:, j])[0]; up[k[1:], j] = u[k[:-1], j]
P = (T >= 1) & (u < 0) & (up >= 0) & D.A
X = excess(D.fwd(21), D.A)
for n, m in (("2007-16", (D.year >= 2007) & (D.year <= 2016)), ("2017-26", D.year >= 2017)):
    a, c = by_date(X, P & m[:, None]); print(f"pull-back, 21 sessions, {n}: {np.nanmean(a):+.2%} (t {nw(a, 21):.1f}), {c.sum():,} marks; published +1.49% / +0.88%")
V = pd.concat([pd.read_parquet(f, columns=["isin", "series", "close", "prev_close", "date"]) for f in sorted(glob.glob(sys.argv[1] + "/archive/sessions_v2/*.parquet"))])
V = V[V.series == "EQ"].drop_duplicates(["date", "isin"]); V["ret"] = V.close / V.prev_close - 1
v = V.pivot(index="date", columns="isin", values="ret"); v.index = pd.to_datetime(v.index)
mine = pd.DataFrame(D.r, index=pd.to_datetime(D.dates), columns=D.cols); G = pd.DataFrame(D.A | D.C, index=mine.index, columns=D.cols)
c = v.columns.intersection(mine.columns); i = v.index.intersection(mine.index)
a, b = v.loc[i, c].to_numpy(), mine.loc[i, c].to_numpy(); m = np.isfinite(a) & np.isfinite(b) & G.loc[i, c].to_numpy()
print(f"Vyapti: {len(i)} sessions, {len(c)} shares, {m.sum():,} share-days in both; the same to 0.01%: {(np.abs(a - b)[m] < 1e-4).mean():.3%}; apart by over 1%: {(np.abs(a - b)[m] > .01).sum()} (bonus and split days)")
for g, n in ((D.A, "A"), (D.C, "C")): print(n, "share-days ready:", int((g & D.ready & (D.year >= 2007)[:, None]).sum()), "first ready", str(D.dates[(g & D.ready).any(1)][0])[:10])
