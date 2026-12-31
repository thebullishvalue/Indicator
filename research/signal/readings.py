"""The five readings of anumaan.pine on every share of groups A and C.   SANKET_STORE=<v35 store>/splits SANKET=<checkout> python3 readings.py <out.npz>"""
import multiprocessing as mp, os, sys, time
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..", "terminal"), os.environ["SANKET"]]
import ranks as RK                              # noqa: E402  (Sanket's engine: the point-in-time groups)
from engine import anumaan as AN                # noqa: E402
AN.CALC_BARS = 10 ** 6
KEYS = ("u", "T", "ladX", "ladUp", "ladDn", "prk", "rMom", "band")


class Third500(RK.Engine):
    def _members(self, i):
        ok = (self.nh[i] >= RK.HIST_MIN) & (self.P.cl[i] >= RK.PRICE_MIN) & np.isfinite(self.medv[i])
        x = np.where(ok)[0]
        return x[np.argsort(-self.medv[i, x])][2 * RK.U500:3 * RK.U500]


def five(d):
    """{name: per-bar array} of the readings on bars d; NaN until all five are ready."""
    s = AN.run(d)["series"]
    f = dict(u=s["u"], T=s["T"], ladX=s["ladX"], ladUp=s["ladUp"].astype(float), ladDn=s["ladDn"].astype(float), prk=s["prk"], rMom=s["rMom"],
             band=np.where(s["mU"], 1.0, np.where(s["mD"], -1.0, 0.0)))
    ok = s["ladOk"] & s["regOk"] & s["settled"] & np.isfinite(np.stack([f[k] for k in ("u", "T", "ladX", "prk", "rMom")])).all(0)
    return np.stack([np.where(ok, f[k], np.nan) for k in KEYS]).astype(np.float32)


def load(store):
    g = lambda n: pd.read_parquet(os.path.join(store, f"panel_{n}.parquet"))      # noqa: E731
    R = g("ret")
    X = {k: g(k + "r").reindex(columns=R.columns).fillna(1.0).to_numpy(np.float64) for k in ("open", "high", "low")}
    r = R.to_numpy(np.float64)
    val, cl = (g(k).reindex(index=R.index, columns=R.columns).to_numpy(np.float64) for k in ("value", "close"))
    names = g("names")["symbol"].reindex(R.columns).fillna("")
    return R, r, X, RK.Panel(R.index, R.columns, r, val, cl, np.zeros(R.shape[1]), names)


def groups(P, T, N):
    out = {}
    for k, E in (("A", RK.Engine(P, from_listing=True)), ("C", Third500(P, from_listing=True))):
        M, ends = np.zeros((T, N), bool), list(E.month_ends)
        for n, i in enumerate(ends):
            M[i + 1:(ends[n + 1] if n + 1 < len(ends) else T - 1) + 1, E.members[i]] = True
        out[k] = M
    return out


def one(j):
    rows = np.where(np.isfinite(r[:, j]))[0]
    if len(rows) < 800:                          # the risk rank alone needs 752
        return j, None, None
    c = np.exp(C[rows, j])
    d = pd.DataFrame({k: c * X[k][rows, j] for k in ("open", "high", "low")} | dict(close=c, volume=1.0), index=R.index[rows])
    d["high"], d["low"] = d[["high", "open", "close"]].max(axis=1), d[["low", "open", "close"]].min(axis=1)
    return j, rows, five(d)


if __name__ == "__main__":
    t0 = time.time()
    R, r, X, P = load(os.environ["SANKET_STORE"])
    C = np.cumsum(np.log1p(np.nan_to_num(r)), axis=0)
    G = groups(P, *r.shape)
    ever = np.where((G["A"] | G["C"]).any(0))[0]
    print(len(ever), "shares", {k: int(m.sum(1).max()) for k, m in G.items()}, f"[{time.time() - t0:.0f}s]", flush=True)
    F = np.full((len(KEYS), len(r), len(ever)), np.nan, np.float32)
    at = {j: k for k, j in enumerate(ever)}
    with mp.get_context("fork").Pool(4) as pool:
        for n, (j, rows, f) in enumerate(pool.imap_unordered(one, ever, chunksize=8)):
            if rows is not None:
                F[:, rows, at[j]] = f
            if n % 500 == 0:
                print(n, f"[{time.time() - t0:.0f}s]", flush=True)
    np.savez(sys.argv[1], F=F, r=r[:, ever], A=G["A"][:, ever], C=G["C"][:, ever], dates=R.index.to_numpy(), cols=np.array(R.columns[ever], str),
             names=np.array(P.names if hasattr(P, "names") else R.columns)[ever].astype(str))
    print(f"written [{time.time() - t0:.0f}s]")
