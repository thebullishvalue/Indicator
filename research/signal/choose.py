"""Part 2: the scores, fitted and chosen on group A 2007-16 alone.   python3 choose.py -> out/choice.csv, out/score.json"""
import itertools, json, os
import numpy as np, pandas as pd
from base import DATA, READ, WORDS, Data, excess, numbers, nw, words
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
SIZES = [len(WORDS[n]) for n in READ]
PAIRS = list(itertools.combinations(range(5), 2))
ORDER = ("S1", "S4", "S2", "S5", "S3")


def dummies(w, drop=(1, 2, 1, 1, 1)):
    """One column a word, but for the plain word of each reading (points 0): below zero, flat, inside, normal, steady."""
    return np.stack([(w[..., k] == i) for k in range(5) for i in range(SIZES[k]) if i != drop[k]], -1).astype(float)


def design(kind, x, w):
    if kind == "S1": return x[..., 1:2]
    if kind == "S2": return x
    if kind == "S3": return np.concatenate([x, x * x, np.stack([x[..., a] * x[..., b] for a, b in PAIRS], -1)], -1)
    if kind == "S4": return dummies(w)


def solve(Z, y, d):
    """Least squares within the dates (each reading and the return less their date's average), every date counting the same."""
    n = np.bincount(d); g = 1.0 / n[d]
    out = lambda v: v - (np.bincount(d, v) / np.maximum(n, 1))[d]      # noqa: E731
    Zc, yc = np.stack([out(Z[:, k]) for k in range(Z.shape[1])], 1), out(y)
    g /= g.sum(); sd = np.sqrt(g @ (Zc * Zc)) + 1e-12; Zc /= sd
    return np.linalg.solve((Zc * g[:, None]).T @ Zc + 1e-4 * np.eye(Z.shape[1]), (Zc * g[:, None]).T @ yc) / sd


def points(b):
    """The score card's points: whole numbers, the largest 4."""
    return np.rint(b / np.abs(b).max() * 4)


def fit(kind, x, w, y, d):
    if kind == "S5":
        p = points(solve(dummies(w), y, d)); s4 = dummies(w) @ p
        slope = solve(s4[:, None], y, d)[0]
        c = w[:, 1] * 12 + w[:, 0] * 3 + w[:, 3]; T = np.zeros(60)
        for q in range(60):
            m = c == q; base = slope * s4[m].mean() if m.any() else 0.0
            if m.sum() < 200: T[q] = base; continue
            n = np.bincount(d[m]); s = np.bincount(d[m], y[m])[n > 0] / n[n > 0]; se = abs(s.mean() / (nw(s, 5) or 1)) if len(s) >= 30 else 1.0
            k = 0.005 ** 2 / (0.005 ** 2 + se ** 2); T[q] = k * s.mean() + (1 - k) * base
        return dict(kind=kind, table=T.tolist())
    b = solve(design(kind, x, w), y, d)
    return dict(kind=kind, b=(np.array([1.0]) if kind == "S1" else points(b) if kind == "S4" else b).tolist())


def score(f, x, w):
    if f["kind"] == "S5": return np.array(f["table"])[w[..., 1] * 12 + w[..., 0] * 3 + w[..., 3]]
    return design(f["kind"], x, w) @ np.array(f["b"])


if __name__ == "__main__":
    D = Data(DATA)
    m = D.A & D.ready & ((D.year >= 2007) & (D.year <= 2016))[:, None]
    X21 = excess(D.fwd(21), D.A)[m]; t = np.where(m)[0]; x, w = numbers(D.F)[m].astype(float), words(D.F)[m]
    g = np.isfinite(X21); X21, t, x, w = X21[g], t[g], x[g], w[g]; y = np.clip(X21, -.5, .5); yr = D.year[t]
    years = np.unique(yr); res = []; by = {}
    try:
        from sklearn.ensemble import HistGradientBoostingRegressor as GB
    except ImportError: GB = None
    for kind in ("S1", "S2", "S3", "S4", "S5", "X"):
        if kind == "X" and GB is None: continue
        U, V, turn = [], [], []
        for Y in years:
            te = yr == Y; lo, hi = t[te].min(), t[te].max(); tr = ((t < lo - 63) | (t > hi + 63)) & (t % 5 == 0)
            if kind == "X":
                n = np.bincount(t[tr]); mo = GB(max_iter=150, learning_rate=.05, max_leaf_nodes=16, min_samples_leaf=2000, random_state=0).fit(x[tr], y[tr], sample_weight=1 / n[t[tr]])
                a, b = mo.predict(x[tr]), mo.predict(x[te])
            else:
                f = fit(kind, x[tr], w[tr], y[tr], t[tr]); a, b = score(f, x[tr], w[tr]), score(f, x[te], w[te])
            lo5, hi5 = np.quantile(a, [.2, .8]); T = t[te]; y0 = X21[te]
            for q, L in ((b >= hi5, U), (b <= lo5, V)):
                n = np.bincount(T[q], minlength=len(D.dates)); L.append(np.where(n > 0, np.bincount(T[q], y0[q], minlength=len(D.dates)) / np.maximum(n, 1), np.nan))
        u, v = np.nansum(U, 0) + np.where(np.isfinite(U).any(0), 0, np.nan), np.nansum(V, 0) + np.where(np.isfinite(V).any(0), 0, np.nan)
        s = u - v; k = np.isfinite(s); by[kind] = s
        r = dict(score=kind, up=np.nanmean(u), down=np.nanmean(v), spread=s[k].mean(), t=nw(s[k], 21), se=abs(s[k].mean() / nw(s[k], 21)), years_above_zero=int(sum(np.nanmean(s[D.year == Y]) > 0 for Y in years)), of=len(years)); res.append(r); print(r, flush=True)
    G = pd.DataFrame(res).set_index("score"); G.to_csv(f"{OUT}/choice.csv")
    C = G.loc[[k for k in ORDER]]; best = C.spread.idxmax(); chosen = next(k for k in ORDER if G.spread[k] >= G.spread[best] - G.se[best])
    out = dict(best=best, chosen=chosen)
    for kind in ORDER:
        tr = t % 5 == 0; f = fit(kind, x[tr], w[tr], y[tr], t[tr]); q = np.quantile(score(f, x, w), [.2, .4, .6, .8]); out[kind] = f | dict(cuts=q.tolist())
    json.dump(out, open(f"{OUT}/score.json", "w"), indent=1); print("best", best, "| chosen", chosen)
    names = [f"{READ[k]}: {WORDS[READ[k]][i]}" for k in range(5) for i in range(SIZES[k]) if i != (1, 2, 1, 1, 1)[k]]
    print("points", dict(zip(names, out["S4"]["b"])), "cuts", {k: np.round(out[k]["cuts"], 4).tolist() for k in ORDER}); print("weights", dict(zip(READ, np.round(out["S2"]["b"], 5))))
