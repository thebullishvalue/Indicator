"""What the study's parts share: the panel, forward returns, dates' averages and their t, the words of the readings."""
import os
import numpy as np

HS = (5, 10, 21, 42, 63)
READ = ("Histogram", "Trend", "Ladder", "Risk", "Risk momentum")
WORDS = dict(Histogram=("below the band", "below zero", "above zero", "above the band"), Trend=("strong down", "down", "flat", "up", "strong up"),
             Ladder=("rungs below", "inside", "rungs above"), Risk=("calm", "normal", "stressed"), **{"Risk momentum": ("falling", "steady", "rising")})
CLIP = (3.5, 3.0, 3.0, None, 0.7)


def nw(x, lags):
    """Newey-West t of the mean of x."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 30:
        return np.nan
    e = x - x.mean()
    s = e @ e / n
    for k in range(1, min(lags, n - 1) + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return x.mean() / np.sqrt(s / n) if s > 0 else np.nan


class Data:
    def __init__(self, path):
        z = np.load(path)
        self.F, self.r, self.A, self.C, self.dates, self.cols, self.names = (z[k] for k in ("F", "r", "A", "C", "dates", "cols", "names"))
        self.year = self.dates.astype("datetime64[Y]").astype(int) + 1970
        self.lc = np.cumsum(np.log1p(np.nan_to_num(self.r)), axis=0)
        self.traded = np.isfinite(self.r)
        self.ready = np.isfinite(self.F[0])

    def fwd(self, h):
        """Plain return from the next session's close to h sessions after it; nan where the share did not trade then."""
        o = np.full(self.r.shape, np.nan, np.float32)
        o[:-1 - h] = np.expm1(self.lc[1 + h:] - self.lc[1:-h])
        o[:-1 - h][~self.traded[1:-h]] = np.nan
        return o


def excess(F, G):
    """F less the group's equal-weight average of the date."""
    m = G & np.isfinite(F)
    return F - (np.where(m, F, 0).sum(1) / np.maximum(m.sum(1), 1))[:, None]


def numbers(F):
    """The five readings as clipped numbers: (..., 5). Risk runs -1 to 1."""
    u, T, lad, _, _, prk, rm, _ = F
    return np.stack([np.clip(u, -3.5, 3.5), np.clip(T, -3, 3), np.clip(lad, -3, 3), prk / 50 - 1, np.clip(rm, -0.7, 0.7)], -1)


def words(F):
    """The five readings as the numbers of their words, -1 where not ready."""
    u, T, lad, up, dn, prk, rm, band = F
    with np.errstate(invalid="ignore"):
        w = np.stack([np.where(band < 0, 0, np.where(band > 0, 3, np.where(u < 0, 1, 2))), np.select([T <= -1.5, T < -0.5, T <= 0.5, T < 1.5], [0, 1, 2, 3], 4),
                      np.where((lad < 0) & (dn > 0), 0, np.where((lad >= 0) & (up > 0), 2, 1)), np.select([prk < 100 / 3, prk < 200 / 3], [0, 1], 2),
                      np.where(rm > 0.1, 2, np.where(rm < -0.1, 0, 1))], -1).astype(np.int8)
    w[~np.isfinite(u)] = -1
    return w


def by_date(X, M):
    """The date's average of X over M; nan on dates without one."""
    m = M & np.isfinite(X)
    n = m.sum(1)
    return np.where(n > 0, np.where(m, X, 0).sum(1) / np.maximum(n, 1), np.nan), n


DATA = os.environ.get("SIGNAL_DATA", "five.npz")
