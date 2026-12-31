"""The data, the scores and the states, shared by the parts."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
sys.path.append(os.path.join(HERE, "..", "signal"))
from base import excess, nw                     # noqa: E402
u, T, LAD, PRK, RM, MAD, D200, D50, DV = range(9)
NAMES = ("Histogram", "Trend", "Ladder", "Risk", "Risk momentum", "SMA 50 over 200", "Close over SMA 200", "Close over SMA 50", "Close over VWAP")
ORDER = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")


class Data:
    def __init__(self, path=None):
        z = np.load(path or os.environ["RAIL_DATA"])
        self.F, self.r, self.dates = z["F"], z["r"], z["dates"]; self.G = {k: z[k] for k in "ABC"}
        self.year = self.dates.astype("datetime64[Y]").astype(int) + 1970
        self.lc = np.cumsum(np.log1p(np.nan_to_num(self.r)), axis=0); self.traded = np.isfinite(self.r); self.ready = np.isfinite(self.F[0])

    def fwd(self, h):
        o = np.full(self.r.shape, np.nan, np.float32); o[:-1 - h] = np.expm1(self.lc[1 + h:] - self.lc[1:-h]); o[:-1 - h][~self.traded[1:-h]] = np.nan
        return o

    def years(self, a, b):
        return ((self.year >= a) & (self.year <= b))[:, None]


def blocks(x):
    return x[..., [T, MAD, D200]].mean(-1), x[..., [u, LAD, D50, DV]].mean(-1), x[..., [PRK, RM]].mean(-1)


def fast(x):
    return np.concatenate([x, np.stack([x[..., T] * x[..., u], x[..., T] * x[..., PRK], x[..., T] * x[..., RM], x[..., MAD] * x[..., D50], x[..., T] * x[..., DV]], -1)], -1)


def score(kind, x, w=None):
    """x: (..., 9) readings over their standard deviations."""
    tr, st, rk = blocks(x)
    return {"L0": lambda: x[..., T], "L1": lambda: x[..., MAD], "L2": lambda: tr, "L3": lambda: tr - st / 2 - rk / 2,
            "L4": lambda: np.where(tr * x[..., u] < 0, tr / 2, tr), "L5": lambda: x @ np.asarray(w), "L6": lambda: fast(x) @ np.asarray(w)}[kind]()


def ridge(Z, y, d, lam=0.01):
    """Within dates, every date counting the same."""
    n = np.maximum(np.bincount(d), 1); out = lambda v: v - (np.bincount(d, v) / n)[d]      # noqa: E731
    Zc = np.stack([out(Z[:, k].astype(float)) for k in range(Z.shape[1])], 1); g = 1 / n[d]; g /= g.sum(); sd = np.sqrt(g @ (Zc * Zc)); Zc /= sd
    return np.linalg.solve((Zc * g[:, None]).T @ Zc + lam * np.eye(Z.shape[1]), (Zc * g[:, None]).T @ out(y)) / sd


def mean_by(d, y, m, n):
    k = m & np.isfinite(y); c = np.bincount(d[k], minlength=n)
    return np.where(c > 0, np.bincount(d[k], y[k], minlength=n) / np.maximum(c, 1), np.nan)


def table():
    return json.load(open(f"{OUT}/logic.json"))
