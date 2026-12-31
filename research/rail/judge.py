"""The bar, once: B in both decades, A and C 2017-26 beside it.   RAIL_DATA=eight.npz python3 judge.py"""
import sys
import numpy as np, pandas as pd, multiprocessing as mp
from logic import *
D = Data(); J = table(); sd = np.array(J["sd"], np.float32); nT, nS = D.ready.shape
Xs = np.moveaxis(D.F, 0, -1) / sd
RAW = {h: D.fwd(h) for h in (21, 63)}


def walk(s, cuts, early=None):
    lo, lo2, hi2, hi = cuts; st = 0; out = np.zeros(len(s), np.int8)
    for i in range(len(s)):
        v = s[i]
        if v != v: st = 0
        elif early is None:
            if v >= hi: st = 1
            elif v <= lo: st = -1
            elif (st == 1 and v < hi2) or (st == -1 and v > lo2): st = 0
        else:
            if st * v <= 0: st = 0
            if st == 0 and early[i] and (v >= hi2 or v <= lo2): st = early[i]
        out[i] = st
    return out


def states(a):
    kind, early = a; st, age, done = np.zeros((nT, nS), np.int8), np.zeros((nT, nS), np.int32), np.full((nT, nS), np.nan, np.float32)
    s = score(kind, Xs, J["w"].get(kind))
    for j in range(nS):
        k = np.where(D.traded[:, j])[0]
        if not len(k): continue
        e = None
        if early:
            f = D.F[:, k, j]; calm = f[PRK] < 1 / 3; e = np.where((f[MAD] > 0) & (f[D50] > 0) & calm, 1, np.where((f[MAD] < 0) & (f[D50] < 0) & calm, -1, 0))
            up = s[k, j] > 0; e = np.where(up == (e > 0), e, 0)
        q = walk(s[k, j], J["cuts"][kind], e); st[k, j] = q; n = len(k); new = np.r_[True, q[1:] != q[:-1]]; at = np.maximum.accumulate(np.where(new, np.arange(n), 0)); age[k, j] = np.arange(n) - at + 1
        c = D.lc[k, j]
        for a, z in zip(np.flatnonzero(new), np.r_[np.flatnonzero(new)[1:], n]):
            if q[a] and a >= 126:
                w = c[a:z] * q[a]; lo = (c[a - 126:a + 1] * q[a]).min(); done[k[a], j] = (c[a] * q[a] - lo) / max(w.max() - lo, 1e-9)
    return st, age, done


def by(x, m):
    k = m & np.isfinite(x); n = k.sum(1); return np.where(n > 0, np.where(k, x, 0).sum(1) / np.maximum(n, 1), np.nan)


jobs = [("L0", False)] + [(k, e) for k in J["picks"] for e in (False, True)] + [("L0", True)]
with mp.get_context("fork").Pool(4) as p: R = dict(zip(jobs, p.map(states, jobs)))
SAM = {"A 07-16": ("A", 2007, 2016), "B 07-16": ("B", 2007, 2016), "B 17-26": ("B", 2017, 2026), "B all": ("B", 2007, 2026), "A 17-26": ("A", 2017, 2026), "C 17-26": ("C", 2017, 2026)}
EX = {(g, h): excess(RAW[h], D.G[g] & D.ready) for g in "ABC" for h in RAW}
rows, gap = [], {}
f = lambda s, h: f"{np.nanmean(s) * 100:+.2f} ({nw(s, h):.1f})"      # noqa: E731
for (k, e), (st, age, done) in R.items():
    for n, (g, a, b) in SAM.items():
        m = D.G[g] & D.ready & D.years(a, b); r = dict(rail=k + (" early" if e else ""), sample=n)
        for h in (21, 63):
            U, V = by(EX[g, h], m & (st == 1)), by(EX[g, h], m & (st == -1)); gap[k, e, n, h] = U - V
            r |= {f"up{h}": f(U, h), f"down{h}": f(V, h), f"gap{h}": f(U - V, h), f"less L0 {h}": f((U - V) - gap["L0", False, n, h], h)}
        s = m & (age == 1); r["first63 up"], r["first63 down"] = f(by(EX[g, 63], s & (st == 1)), 63), f(by(EX[g, 63], s & (st == -1)), 63)
        d = by(EX[g, 63], s & (st == 1)), by(EX[g, 63], s & (st == -1)); r["starts/yr"] = round((s & (st != 0)).sum() / m.sum() * 250, 2); r["on"] = round((st[m] != 0).mean(), 2); r["move done"] = round(float(np.nanmedian(done[s & (st != 0)])), 2); rows.append(r)
o = pd.DataFrame(rows); o.to_csv(f"{OUT}/judge.csv", index=False); pd.options.display.width = 330; print(o.to_string())
print("\nMATURITY: what follows inside the state, less the rest of the state, in the rail's direction (63 sessions)"); mat = []
tr, sr, rk = blocks(Xs)
for k in ["L0"] + J["picks"]:
    st, age, _ = R[k, False]
    for nm, c in (("stretched", sr * st >= J["stretch_top"]), ("risk stressed", D.F[PRK] > 1 / 3), ("over 126 bars", age > 126), ("histogram against", D.F[u] * st < 0), ("below its trend's half: ending", np.abs(score(k, Xs)) < J["cuts"][k][3])):
        for n in ("A 07-16", "B 07-16", "B 17-26", "B all"):
            g, a, b = SAM[n]; m = D.G[g] & D.ready & D.years(a, b); q = {}
            for side in (1, -1): q[side] = (by(EX[g, 63], m & (st == side) & c) - by(EX[g, 63], m & (st == side) & ~c)) * side
            mat.append(dict(rail=k, phase=nm, sample=n, stronger=f(q[1], 63), weaker=f(q[-1], 63)))
mat = pd.DataFrame(mat); mat.to_csv(f"{OUT}/maturity.csv", index=False); print(mat.set_index(["rail", "phase", "sample"]).unstack("sample").to_string())
