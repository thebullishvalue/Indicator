"""The chart's own indicators (ui/static/studies.js) against a second, independent writing of each formula as TradingView
documents it (Pine's reference). They run in node on the same made-up bars."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

JS = (Path(__file__).resolve().parents[1] / "ui" / "static" / "studies.js").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs node")


@pytest.fixture(scope="module")
def bars():
    r = np.random.default_rng(7)
    c = 1000 * np.exp(np.cumsum(r.normal(0, 0.015, 900)))
    o = np.r_[c[0], c[:-1]] * np.exp(r.normal(0, 0.004, 900))
    return pd.DataFrame(dict(o=o, h=np.maximum(o, c) * (1 + r.exponential(0.005, 900)), l=np.minimum(o, c) * (1 - r.exponential(0.005, 900)),
                             c=c, v=r.integers(1, 9_999, 900).astype(float)))


@pytest.fixture(scope="module")
def js(bars):
    """{indicator: {line: values}} from the chart's code, on its default inputs."""
    a, b = JS.index("  // ── math, with Pine"), JS.index("  const ORDER =")
    code = ("const B=JSON.parse(require('fs').readFileSync(0,'utf8'));const p={times:B.c,bars:B.c.map((c,i)=>({open:B.o[i],high:B.h[i],low:B.l[i],close:c})),vols:B.v.map(value=>({value}))};"
            + JS[JS.index("  let N, O, H"):JS.index("  load();\n") + 10] + JS[a:b]
            + ";const R={};for(const k in DEF)R[k]=DEF[k].calc(Object.fromEntries(DEF[k].inputs.map(i=>[i[0],i[2]])));console.log(JSON.stringify(R))")
    out = subprocess.run(["node", "-e", code], input=json.dumps({k: bars[k].tolist() for k in bars}), capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def rma(x: pd.Series, n: int) -> pd.Series:
    """Wilder's average, seeded with the first n values' mean."""
    v, out = x.to_numpy(float), np.full(len(x), np.nan)
    i = int(np.flatnonzero(~np.isnan(v))[0]) + n - 1
    out[i] = v[i - n + 1:i + 1].mean()
    for k in range(i + 1, len(v)):
        out[k] = (out[k - 1] * (n - 1) + v[k]) / n
    return pd.Series(out)


def tr(b):
    return pd.concat([b.h - b.l, (b.h - b.c.shift()).abs(), (b.l - b.c.shift()).abs()], axis=1).max(axis=1)


def same(got, want, skip=300):
    g, w = np.array(got, float)[skip:], np.asarray(want, float)[skip:]
    assert np.isfinite(w).any()
    np.testing.assert_allclose(g, w, rtol=1e-7, atol=1e-7)


def test_averages_and_bands(js, bars):
    b, c = bars, bars.c
    ema = lambda x, n: x.ewm(span=n, adjust=False).mean()  # noqa: E731
    same(js["ma"]["v"], ema(c, 20))
    m, s = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    same(js["bb"]["u"], m + 2 * s)
    same(js["bb"]["d"], m - 2 * s)
    same(js["donchian"]["u"], b.h.rolling(20).max())
    same(js["donchian"]["d"], b.l.rolling(20).min())
    same(js["keltner"]["u"], ema(c, 20) + 2 * rma(tr(b), 10))
    macd = ema(c, 12) - ema(c, 26)
    same(js["macd"]["m"], macd)
    same(js["macd"]["s"], ema(macd, 9))


def test_oscillators(js, bars):
    b, d = bars, bars.c.diff()
    same(js["rsi"]["v"], 100 - 100 / (1 + rma(d.clip(lower=0), 14) / rma((-d).clip(lower=0), 14)))
    same(js["atr"]["v"], rma(tr(b), 14))
    hh, ll = b.h.rolling(14).max(), b.l.rolling(14).min()
    k = 100 * (b.c - ll) / (hh - ll)
    same(js["stoch"]["k"], k)
    same(js["stoch"]["d"], k.rolling(3).mean())
    tp = (b.h + b.l + b.c) / 3
    same(js["cci"]["v"], (tp - tp.rolling(20).mean()) / (0.015 * tp.rolling(20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)))
    same(js["obv"]["v"], (np.sign(d).fillna(0) * b.v).cumsum())
    up, dn = b.h.diff(), -b.l.diff()
    r = rma(tr(b).where(b.index > 0), 14)
    p = 100 * rma(up.where((up > dn) & (up > 0), 0).where(b.index > 0), 14) / r
    m = 100 * rma(dn.where((dn > up) & (dn > 0), 0).where(b.index > 0), 14) / r
    same(js["adx"]["p"], p)
    same(js["adx"]["adx"], rma(100 * (p - m).abs() / (p + m), 14))


def test_supertrend(js, bars):
    b, a = bars, rma(tr(bars), 10)
    out, pu, pl, pst = np.full(len(b), np.nan), None, None, None
    for k in range(9, len(b)):
        mid = (b.h[k] + b.l[k]) / 2
        u, lo = mid + 3 * a[k], mid - 3 * a[k]
        if pu is not None:
            lo = lo if lo > pl or b.c[k - 1] < pl else pl
            u = u if u < pu or b.c[k - 1] > pu else pu
        down = True if pu is None else b.c[k] <= u if pst == pu else b.c[k] < lo
        out[k] = u if down else lo
        pu, pl, pst = u, lo, out[k]
    same([x if x is not None else y for x, y in zip(js["supertrend"]["up"], js["supertrend"]["dn"])], out)


def test_parabolic_sar(js, bars):
    """Pine's reference, pine_sar: the turn is judged before the clamp to the last two bars, and may land on this bar's own extreme."""
    h, lo, c = (bars[k].to_numpy() for k in "hlc")
    out, res, mm, acc, below = np.full(len(c), np.nan), 0.0, 0.0, 0.0, False
    for k in range(1, len(c)):
        first = False
        if k == 1:
            below = c[1] > c[0]
            mm, res = (h[1], lo[0]) if below else (lo[1], h[0])
            first, acc = True, 0.02
        res += acc * (mm - res)
        if below and res > lo[k]:
            first, below, res, mm, acc = True, False, max(h[k], mm), lo[k], 0.02
        elif not below and res < h[k]:
            first, below, res, mm, acc = True, True, min(lo[k], mm), h[k], 0.02
        if not first and (h[k] > mm if below else lo[k] < mm):
            mm, acc = (h[k] if below else lo[k]), min(acc + 0.02, 0.2)
        i = max(0, k - 2)
        res = min(res, lo[i:k].min()) if below else max(res, h[i:k].max())
        out[k] = res
    same(js["sar"]["v"], out, skip=1)
