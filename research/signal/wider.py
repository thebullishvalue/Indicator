"""Reported beside the verdict: other markets (W), the script's weekly chart, and how many shares each sample had.   python3 wider.py <folder with data/ from ../fetch.py>"""
import glob, json, multiprocessing as mp, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "..", "terminal"))
from engine import anumaan as AN                # noqa: E402
from base import DATA, Data, by_date, excess, nw  # noqa: E402
from judge import state                         # noqa: E402
AN.CALC_BARS = 10 ** 6
CUTS = json.load(open(f"{HERE}/out/score.json"))["S1"]["cuts"]


def market(fn):
    d = pd.read_csv(fn, index_col=0, parse_dates=True); k = d.adj / d.close; d = pd.DataFrame({c: d[c] * k for c in ("open", "high", "low", "close")} | dict(volume=1.0)).dropna()
    d = d[(d > 0).all(axis=1)]; d["high"], d["low"] = d[["high", "open", "close"]].max(axis=1), d[["low", "open", "close"]].min(axis=1)
    if len(d) < 800: return None
    T = AN.run(d)["series"]["T"]; c = d.close.to_numpy(); y = np.full(len(c), np.nan); y[:-22] = c[22:] / c[1:-21] - 1
    g = np.isfinite(T) & np.isfinite(y); return fn.split("/")[-2], pd.DataFrame(dict(x=y - y[g].mean(), s=state(T, CUTS)), index=d.index)[g]


def weekly(j):
    k = np.where(D.traded[:, j])[0]
    if len(k) < 1400: return j, None
    s = pd.Series(np.exp(D.lc[k, j]), pd.to_datetime(D.dates[k])); g = s.groupby(s.index.to_period("W-FRI")); w = g.last(); end = np.array([k[i[-1]] for i in g.indices.values()])
    T = AN.run(pd.DataFrame(dict(open=w, high=w, low=w, close=w, volume=1.0)))["series"]["T"]; q = state(T, CUTS)
    out = np.zeros(len(D.dates), np.int8); at = np.searchsorted(end, np.arange(len(out)), side="right") - 1; ok = (at >= 0) & (np.arange(len(out)) <= k[-1]); out[ok] = q[at[ok]]
    has = np.zeros(len(out), bool); has[ok] = np.isfinite(T)[at[ok]]; return j, np.where(has, out, 9)


if __name__ == "__main__":
    fs = [f for f in glob.glob(sys.argv[1] + "/data/*/*.csv") if "/nse/" not in f and not os.path.basename(f).startswith(("_NSE",))]
    D = Data(DATA)
    with mp.get_context("fork").Pool(4) as pool:
        M = [x for x in pool.imap_unordered(market, fs, 4) if x]; W = np.full(D.ready.shape, 9, np.int8)
        for j, v in pool.imap_unordered(weekly, np.where(D.A.any(0))[0], 16):
            if v is not None: W[:, j] = v
    res = []
    for c in ["all"] + sorted({a for a, _ in M}):
        Z = pd.concat([z for a, z in M if c in ("all", a)]); r = dict(markets=c, n=sum(c in ("all", a) for a, _ in M))
        for n, v in (("up", 1), ("down", -1)): s = Z[Z.s == v].groupby(level=0).x.mean(); r |= {n: s.mean() * 100, n + "_t": nw(s, 21)}
        res.append(r)
    res = pd.DataFrame(res); res.to_csv(f"{HERE}/out/world.csv", index=False); print(res.round(2).to_string())
    res = []
    for h in (21, 63):
        raw = D.fwd(h); m0 = D.A & (W != 9); e = excess(raw, m0)
        for n, a, b in (("2007-16", 2007, 2016), ("2017-26", 2017, 2026)):
            m = m0 & ((D.year >= a) & (D.year <= b))[:, None]; u, d = (by_date(e, m & (W == v))[0] for v in (1, -1)); res.append(dict(weekly=n, h=h, up=np.nanmean(u) * 100, up_t=nw(u, h), down=np.nanmean(d) * 100, down_t=nw(d, h), spread_t=nw(u - d, h)))
    res = pd.DataFrame(res); res.to_csv(f"{HERE}/out/weekly.csv", index=False); print(res.round(2).to_string())
    print(pd.DataFrame({k: pd.Series((G & D.ready).sum(1)).groupby(D.year).mean().round(0) for k, G in (("A", D.A), ("C", D.C))}).T.to_string())
