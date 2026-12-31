"""Part 1: the map of the five readings on group A.   python3 map.py -> out/map_*.csv"""
import itertools, os
import numpy as np, pandas as pd
from base import DATA, HS, READ, WORDS, Data, by_date, excess, numbers, nw, words
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
D = Data(DATA)
PER = {"2007-16": (D.year >= 2007) & (D.year <= 2016), "2017-26": D.year >= 2017}
ok = D.A & D.ready
N, W = numbers(D.F), words(D.F)
X = {h: excess(D.fwd(h), D.A) for h in HS}
RAW = D.fwd(21)
save = lambda rows, n: pd.DataFrame(rows).to_csv(f"{OUT}/map_{n}.csv", index=False)      # noqa: E731


def rank_rows(m):
    """Ranks within each date, centred to unit length, date by date: (list of (rows x 5) arrays, list of column masks)."""
    for t in np.where(m.sum(1) >= 100)[0]:
        j = np.where(m[t])[0]
        q = N[t, j].argsort(0).argsort(0).astype(np.float64)
        q -= q.mean(0)
        yield t, j, q / np.sqrt((q * q).sum(0))


cor, part, ic, icp = [], [], [], []
for p, mask in PER.items():
    m = ok & mask[:, None]
    v = N[m][::7]
    q = pd.DataFrame(v).rank().to_numpy(); Cp = np.corrcoef(q.T)
    I = np.linalg.inv(Cp); Pp = -I / np.sqrt(np.outer(np.diag(I), np.diag(I)))
    Cs, ics, bs, ts = [], {h: [] for h in HS}, [], []
    for t, j, q in rank_rows(m):
        c = q.T @ q; Cs.append(c); ts.append(t)
        for h in HS:
            y = X[h][t, j]; g = np.isfinite(y)
            if g.sum() < 100: ics[h].append(np.full(5, np.nan)); continue
            z = y[g].argsort().argsort().astype(float); z -= z.mean(); z /= np.sqrt(z @ z)
            k = q[g] - q[g].mean(0); k /= np.sqrt((k * k).sum(0)); ics[h].append(k.T @ z)
            if h == 21: bs.append(np.linalg.solve(k.T @ k, k.T @ z))
    Cd = np.mean(Cs, 0)
    for a, b in itertools.combinations(range(5), 2):
        cor.append(dict(period=p, a=READ[a], b=READ[b], pooled=Cp[a, b], within_date=Cd[a, b], partial=Pp[a, b]))
    for h in HS:
        for k in range(5): s = np.array(ics[h])[:, k]; ic.append(dict(period=p, h=h, reading=READ[k], ic=np.nanmean(s), t=nw(s, h)))
    for k in range(5): s = np.array(bs)[:, k]; icp.append(dict(period=p, reading=READ[k], partial_ic=s.mean(), t=nw(s, 21)))
save(cor, "correlation"); save(ic, "ic"); save(icp, "ic_partial")

# lead and lag, and how long each lasts: pooled correlation of reading a now with b k of the share's sessions later (calendar rows, near enough: shares trade nearly every day)
lead = []
base = N - np.nanmean(np.where(ok[..., None], N, np.nan), axis=(0, 1))
for a, b, k in itertools.product(range(5), range(5), (0, 1, 5, 10, 21, 63)):
    m = ok[:len(ok) - k] & ok[k:]
    x, y = N[:len(ok) - k, :, a][m][::11], N[k:, :, b][m][::11]
    lead.append(dict(now=READ[a], later=READ[b], sessions=k, corr=np.corrcoef(x, y)[0, 1]))
save(lead, "lead")


Rows, Cols = np.where(ok)                        # one line per share-day: the matrices are averages over subsets of these
Lx, Lraw, Lw = {h: X[h][ok] for h in (10, 21, 63)}, RAW[ok], W[ok]
Ln, Per = N[ok], {p: v[Rows] for p, v in PER.items()}


def cell(m, p):
    """Averages over the lines m: each date's first, then the dates'."""
    at, r = Rows[m], dict(period=p, days=int(m.sum()))
    for h in (10, 21, 63):
        y = Lx[h][m]; g = np.isfinite(y); n = np.bincount(at[g], minlength=len(D.dates))
        s = np.bincount(at[g], y[g], minlength=len(D.dates))[n > 0] / n[n > 0]
        r[f"x{h}"], r[f"t{h}"] = s.mean() if len(s) else np.nan, nw(s, h)
    y = Lraw[m]; g = np.isfinite(y); n = np.bincount(at[g], minlength=len(D.dates)); s = np.bincount(at[g], y[g], minlength=len(D.dates))
    z = Lx[21][m]; r["own21"], r["beat"] = (s[n > 0] / n[n > 0]).mean() if g.any() else np.nan, (z[np.isfinite(z)] > 0).mean() if g.any() else np.nan
    return r


tenth, single, pair, combo = [], [], [], []
for p, m in Per.items():
    allr = cell(m, p); single.append(dict(reading="every day", word="", **allr))
    for k, n in enumerate(READ):
        cut = np.quantile(Ln[Per["2007-16"]][:, k], np.arange(.1, 1, .1)); dec = np.searchsorted(cut, Ln[:, k], side="right")
        for q in range(10): tenth.append(dict(reading=n, tenth=q + 1, lo=cut[q - 1] if q else np.nan, **cell(m & (dec == q), p)))
        for i, w in enumerate(WORDS[n]): single.append(dict(reading=n, word=w, share=(Lw[m, k] == i).mean(), **cell(m & (Lw[:, k] == i), p)))
    for a, b in itertools.combinations(range(5), 2):
        for i, j in itertools.product(range(len(WORDS[READ[a]])), range(len(WORDS[READ[b]]))):
            pair.append(dict(a=READ[a], wa=WORDS[READ[a]][i], b=READ[b], wb=WORDS[READ[b]][j], **cell(m & (Lw[:, a] == i) & (Lw[:, b] == j), p)))
save(tenth, "tenths"); save(single, "words"); save(pair, "pairs")
code = Lw[:, 0].astype(int)
for k, n in enumerate(READ[1:], 1): code = code * len(WORDS[n]) + Lw[:, k]
for p, m in Per.items():
    c = np.where(m, code, -1); cnt = np.bincount(code[m], minlength=540)
    for q in np.where(cnt >= 1500)[0]:
        z, k = [], q
        for n in READ[:0:-1]: k, i = divmod(k, len(WORDS[n])); z.append(WORDS[n][i])
        combo.append(dict(zip(READ, [WORDS["Histogram"][k]] + z[::-1])) | cell(c == q, p))
save(combo, "combinations")
print("combinations of words seen:", {p: int(len(np.unique(code[m]))) for p, m in Per.items()}, "of 540")
