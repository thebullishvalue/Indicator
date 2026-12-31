"""The eight readings on every share of groups A, B and C.   SANKET_STORE=<v35 store>/splits SANKET=<checkout> python3 readings.py <out.npz>"""
import importlib.util, multiprocessing as mp, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("signal_readings", os.path.join(HERE, "..", "signal", "readings.py"))
S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
RK, AN = S.RK, S.AN
KEYS = ("u", "T", "lad", "prk", "rm", "mad", "d200", "d50", "dv")


class Tier(RK.Engine):
    tier = 0

    def _members(self, i):
        ok = (self.nh[i] >= RK.HIST_MIN) & (self.P.cl[i] >= RK.PRICE_MIN) & np.isfinite(self.medv[i])
        x = np.where(ok)[0]
        return x[np.argsort(-self.medv[i, x])][self.tier * RK.U500:(self.tier + 1) * RK.U500]


def members(P, tier, T, N):
    E = type("E", (Tier,), dict(tier=tier))(P, from_listing=True)
    M, ends = np.zeros((T, N), bool), list(E.month_ends)
    for n, i in enumerate(ends):
        M[i + 1:(ends[n + 1] if n + 1 < len(ends) else T - 1) + 1, E.members[i]] = True
    return M


def one(j):
    rows = np.where(np.isfinite(r[:, j]))[0]
    if len(rows) < 800:
        return j, None, None
    c = np.exp(C[rows, j])
    d = pd.DataFrame({k: c * X[k][rows, j] for k in ("open", "high", "low")} | dict(close=c, volume=1.0), index=R.index[rows])
    d["high"], d["low"] = d[["high", "open", "close"]].max(axis=1), d[["low", "open", "close"]].min(axis=1)
    s = AN.run(d)["series"]
    lc, sig = np.log(c), s["sig"]
    ma = {n: np.log(pd.Series(c).rolling(n).mean().to_numpy()) for n in (50, 200)}
    h3 = ((d.high + d.low + d.close) / 3).to_numpy(); v = np.nan_to_num(P.v[rows, j]) / h3
    wk = d.index.to_period("W-SUN"); pv, vv = pd.Series(h3 * v).groupby(np.asarray(wk)).cumsum().to_numpy(), pd.Series(v).groupby(np.asarray(wk)).cumsum().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        vw = np.where(vv > 0, pv / vv, np.nan)
        f = np.stack([np.clip(s["u"], -3.5, 3.5), np.clip(s["T"], -3, 3), np.clip(s["ladX"], -3, 3), s["prk"] / 50 - 1, np.clip(s["rMom"], -.7, .7),
                      np.clip((ma[50] - ma[200]) / (sig * 50 ** .5), -3, 3), np.clip((lc - ma[200]) / (sig * (200 / 3) ** .5), -3, 3),
                      np.clip((lc - ma[50]) / (sig * (50 / 3) ** .5), -3, 3), np.clip((lc - np.log(vw)) / (sig * (5 / 3) ** .5), -3, 3)])
    ok = s["ladOk"] & s["regOk"] & s["settled"] & np.isfinite(f).all(0)
    return j, rows, np.where(ok, f, np.nan).astype(np.float32)


if __name__ == "__main__":
    t0 = time.time()
    R, r, X, P = S.load(os.environ["SANKET_STORE"])
    C = np.cumsum(np.log1p(np.nan_to_num(r)), axis=0)
    G = {k: members(P, n, *r.shape) for n, k in enumerate("ABC")}
    ever = np.where(G["A"].any(0) | G["B"].any(0) | G["C"].any(0))[0]; at = {j: k for k, j in enumerate(ever)}
    F = np.full((len(KEYS), len(r), len(ever)), np.nan, np.float32)
    with mp.get_context("fork").Pool(4) as pool:
        for j, rows, f in pool.imap_unordered(one, ever, chunksize=8):
            if rows is not None:
                F[:, rows, at[j]] = f
    np.savez(sys.argv[1], F=F, r=r[:, ever], dates=R.index.to_numpy(), cols=np.array(R.columns[ever], str), **{k: m[:, ever] for k, m in G.items()})
    y = R.index.year.to_numpy()
    print(len(ever), {k: {p: round(float((m[:, ever] & np.isfinite(F[0]))[q].sum(1).mean())) for p, q in (("07-16", (y >= 2007) & (y <= 2016)), ("17-26", y >= 2017))} for k, m in G.items()}, f"{time.time() - t0:.0f}s")
