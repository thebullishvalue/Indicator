"""The chart: Anumaan drawn on TradingView's open-source Lightweight Charts library (Apache-2.0).

`payload()` turns the engine's output into what the chart draws - every plot, colour, marker and drawing of
anumaan.pine, in its own z-order - and `html()` returns the self-contained component. Drawings the library has no
series for (profile rows, level lines and their tags, the forward cone, the tapes' labels) are custom primitives
positioned in bar indices and prices, exactly as the script positions them.
"""
from __future__ import annotations

import base64
import functools
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from engine.palette import (A_FAINT, A_FIRM, A_QUIET, A_SOLID, A_WARM, ramp, rgba)
from engine.table import words

STATIC = Path(__file__).parent / "static"
CLIP, TAPE_Y, TAPE_H, OUT_Y, OUT_H = 3.5, 4.3, 0.40, 5.15, 0.22
RAIL_Y, RAIL_H = 3.58, 0.07                    # the signal's rail, a gap below the trend tape: 3.51 - 3.65


def _num(x):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else float(x)


def _times(index: pd.DatetimeIndex) -> list[int]:
    """Bar times as the chart shows them: the exchange's wall clock, encoded as UTC seconds."""
    if index.tz is not None:
        local = index.tz_localize(None)
    else:
        local = index
    return (local.asi8 // 10 ** 9).astype(int).tolist()


def payload(df: pd.DataFrame, e: dict, vp: dict, meta: dict, pal: dict, dark: bool, tokens: dict, tf_sec: int,
            decimals: int, mintick: float, show_volume: bool = True, table_rows: list | None = None) -> dict:
    s, inp = e["series"], e["inputs"]
    s = {k: x.tolist() if isinstance(x, np.ndarray) else x for k, x in s.items()}       # read value by value below: a list is several times quicker than an array
    vp = {**vp, "vwap": np.asarray(vp["vwap"]).tolist() if vp.get("vwap") is not None else None}
    n = len(df)
    H = inp.H
    times = _times(df.index)
    step = tf_sec if tf_sec < 86400 else 86400 * (1 if tf_sec < 604800 else 7 if tf_sec < 2600000 else 30)
    future = [times[-1] + step * k for k in range(1, 80)] if n else []
    o, h, l, c, v = (df[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    vSur, vPrf = inp.pane == "Surprise", inp.pane == "Proof"

    # Each series is (values, colours or None), one of each a bar, None where nothing is drawn: the browser puts the times back (chart.js, unpack).
    vols = ([_num(x) or 0.0 for x in v.tolist()], [tokens["vol_up"] if up else tokens["vol_down"] for up in (c >= o).tolist()])
    none = ([None] * n, None)

    def line(arr, on=True, shift=0):
        return ([None] * min(shift, n) + [_num(x) for x in arr[:max(0, n - shift)]], None) if on else none

    # ── 8 · THE PANE: columns, band, tapes ────────────────────────────────────
    u, T, trRaw, settled, mU, mD = s["u"], s["T"], s["trRaw"], s["settled"], s["mU"], s["mD"]
    nan, UP, DN, NEUT, GOLD = math.isnan, pal["UP"], pal["DN"], pal["NEUT"], pal["GOLD"]
    warm, faint = rgba(NEUT, A_WARM), rgba(NEUT, A_FAINT)

    def column(i):
        ui = u[i]
        if not settled[i]:
            return warm
        with_ = (not nan(ui)) and ((ui >= 0 and trRaw[i] == 2) or (ui < 0 and trRaw[i] == 0))
        hue = (UP if ui >= 0 else DN) if with_ else NEUT
        if mU[i] or mD[i]:
            return rgba(hue if with_ else pal["TEXT"], A_SOLID)
        return rgba(hue, A_QUIET if with_ else A_FAINT)
    on = [vSur and not nan(x) for x in u]
    cols = ([max(-CLIP, min(CLIP, x)) if k else None for x, k in zip(u, on)], [column(i) if k else None for i, k in enumerate(on)])
    bandU = ([min(x, CLIP) if vSur and not nan(x) else None for x in s["bU"]], None)
    bandD = ([max(-x, -CLIP) if vSur and not nan(x) else None for x in s["bD"]], None)
    tT = tL = tR = tM = tS = none
    if vSur and inp.tapes:
        soft = {k: ramp(0.0, 0.5, (pal[k], A_WARM), (pal[k], A_QUIET)) for k in ("UPD", "DND")}
        firm = {k: ramp(0.5, 1.5, (pal[k], 30), (pal[k], A_SOLID)) for k in ("UPD", "DND")}
        rung = {k: ramp(0.0, 1.0, (k, A_WARM), (k, 82)) for k in (UP, DN)}
        hot, mid_, cool = (ramp(200 / 3, 100.0, (GOLD, A_FIRM), (GOLD, A_SOLID)), ramp(100 / 3, 200 / 3, (GOLD, A_QUIET), (GOLD, 55)),
                           ramp(0.0, 100 / 3, (GOLD, 95), (GOLD, 86)))
        rise, fall = ramp(0.10, 0.40, (GOLD, A_QUIET), (GOLD, A_FIRM)), ramp(0.10, 0.40, (NEUT, A_QUIET), (NEUT, 50))

        def trend(x):
            return warm if nan(x) else (soft if abs(x) < 0.5 else firm)["UPD" if x >= 0 else "DND"](abs(x))

        def ladder(ok, x, k):
            hue = UP if (not nan(x) and x >= 0) else DN
            return warm if not ok else rgba(hue, A_SOLID) if k >= 3 else rgba(hue, 72) if k >= 1 else rung[hue](abs(x))
        tT = ([TAPE_Y + TAPE_H] * n, [trend(x) for x in T])
        if inp.call:                                    # v2.10: the trend tape's state, for as long as it lasts; v2.11: faint while its risk is stressed
            tS = ([RAIL_Y + RAIL_H if d else None for d in s["dirS"]], [None if not d else rgba(pal["UPD"], A_QUIET) if w else pal["UPD" if d > 0 else "DND"] for d, w in zip(s["dirS"], s["dirWary"])])
        tL = ([OUT_Y + OUT_H] * n, [ladder(*x) for x in zip(s["ladOk"], s["ladX"], s["ladN"])])
        tR = ([-TAPE_Y + TAPE_H] * n, [warm if not ok else (hot if r == 2 else mid_ if r == 1 else cool)(k) for ok, r, k in zip(s["regOk"], s["regRaw"], s["prk"])])
        tM = ([-OUT_Y + OUT_H] * n, [warm if nan(x) else rise(abs(x)) if k == 2 else fall(abs(x)) if k == 0 else faint for x, k in zip(s["rMom"], s["rmS"])])

    proof = vPrf and e["last"]["nP"] > 0
    proofF = ([100.0 * math.log(x) for x in s["eqF"]], None) if proof else none
    proofH = ([100.0 * math.log(x) for x in s["eqH"]], None) if proof else none

    # ── on the price chart ──────────────────────────────────────────────
    landU = line(s["upper"], inp.land, shift=H)
    landD = line(s["lower"], inp.land, shift=H)
    stopLh = line(s["stopL"], inp.trail)
    stopSh = line(s["stopS"], inp.trail)
    midl = line(s["midL"], inp.mid)
    sma50, sma200 = line(s["sma50"], inp.sma50), line(s["sma200"], inp.sma200)
    vwap = line(vp["vwap"], inp.vp and inp.vp_vwap)
    trails = {}
    if inp.vp_trail and inp.vp:
        for k in ("vah", "val", "poc"):
            trails[k] = line(vp["trail"][k])

    markers = []
    for i in range(n):
        if inp.mid and inp.mid_marks and s["midUp"][i]:
            markers.append(dict(time=times[i], position="belowBar", shape="circle", color=rgba(pal["UP"], 45), size=0.6))
        if inp.mid and inp.mid_marks and s["midDn"][i]:
            markers.append(dict(time=times[i], position="aboveBar", shape="circle", color=rgba(pal["DN"], 45), size=0.6))
        if inp.marks and s["pullUp"][i]:                # v2.8: a pull-back in a strong trend
            markers.append(dict(time=times[i], position="belowBar", shape="arrowUp", color=rgba(pal["UP"], 45), size=0.6))

    # the forward cone, the stops, the scale anchors
    t = n - 1
    cone = dict(on=False)
    if inp.cone and n and bool(s["coneOk"][t]):
        sig, qU, qD, cl_ = s["sig"][t], s["qU"][t], s["qD"][t], c[t]
        segs = []
        for i in range(1, H + 1):
            w0, w1 = sig * math.sqrt(i - 1), sig * math.sqrt(i)
            segs.append([t + i - 1, cl_ * math.exp(qU * w0), t + i, cl_ * math.exp(qU * w1)])
            segs.append([t + i - 1, cl_ * math.exp(-qD * w0), t + i, cl_ * math.exp(-qD * w1)])
        stopL, stopS = s["stopL"][t], s["stopS"][t]
        topY, botY = max(stopS, s["upper"][t]), min(stopL, s["lower"][t])
        vc = min(H, 10)
        cone = dict(on=True, segs=segs, color=rgba(pal["CONE"], 55), stopL=stopL, stopS=stopS, x0=t, x1=t + H,
                    stopLc=rgba(pal["DN"], 50), stopSc=rgba(pal["UP"], 50), topY=topY, botY=botY, tagX=t + vc,
                    tagC=rgba(pal["CONE"], 25), topTxt=f"short stop {stopS:.{decimals}f}", botTxt=f"long stop {stopL:.{decimals}f}")

    # the cone at every bar, for replay: what the script would have drawn standing on that bar (it is causal, so the
    # cone at bar k uses bars up to k only)
    cone_series = None
    if inp.cone and n:
        def few(arr, k):
            return [None if (y := _num(x)) is None else round(y, k) for x in arr]
        d_ = max(5, decimals + 3)
        cone_series = dict(sig=few(s["sig"], 7), qU=few(s["qU"], 6), qD=few(s["qD"], 6), stopL=few(s["stopL"], d_), stopS=few(s["stopS"], d_),
                           upper=few(s["upper"], d_), lower=few(s["lower"], d_),
                           ok=[bool(x) for x in s["coneOk"]], H=H, color=cone["color"] if cone.get("on") else rgba(pal["CONE"], 55),
                           stopLc=rgba(pal["DN"], 50), stopSc=rgba(pal["UP"], 50), tagC=rgba(pal["CONE"], 25))

    W = words(e, t) if n else {}
    tape_tags = []
    if vSur and inp.tapes and n:
        ink = tokens                  # words in the page's inks: the script's own greys are for marks, and read at 4.7:1
        tInk = ink["textUp"] if trRaw[t] == 2 and not math.isnan(T[t]) else ink["textDown"] if trRaw[t] == 0 and not math.isnan(T[t]) else ink["axis"]
        rInk = ("#F0C766" if dark else "#664A00") if (s["regRaw"][t] == 2 or s["rmS"][t] == 2) else ink["axis"]
        # one label a tape, at the tape's own height, as in the script
        tape_tags = [dict(x=t + 1, y=y, text=text, color=c) for y, text, c in (
            (OUT_Y, f"LADDER {W['ladShort']}", tInk), (TAPE_Y, f"TREND {W['trWord']}", tInk),
            (RAIL_Y, f"{'STRONGER' if s['dirS'][t] == 1 else 'WEAKER'} {s['dirN'][t]}" if inp.call and s["dirS"][t] else "", tInk),
            (-TAPE_Y, f"RISK {W['regTxt']}", rInk), (-OUT_Y, f"MOMENTUM {W['rmWord']}", rInk)) if text]

    status_col = (cols[1][-1] or warm) if n else None
    colours: dict[str, int] = {}

    nd = max(3, decimals + 1)            # one digit more than is shown; the rest was weight on the wire

    def pack(series):
        """(values, colours) -> {"v": [...], "c": [...]} with colours as indices into one shared list."""
        v, c = series
        v = [None if x is None else round(x, nd) for x in v]
        if c is None or not any(c):
            return dict(v=v)
        for x in dict.fromkeys(c):
            if x is not None:
                colours.setdefault(x, len(colours))
        return dict(v=v, c=[None if x is None else colours[x] for x in c])
    status = dict(value=_num(u[t]) if n else None, color=status_col)
    packed = {k: pack(x) for k, x in dict(cols=cols, bandU=bandU, bandD=bandD, tT=tT, tL=tL, tR=tR, tM=tM, tS=tS, proofF=proofF, proofH=proofH,
                                         landU=landU, landD=landD, stopLh=stopLh, stopSh=stopSh, midl=midl, vwap=vwap, sma50=sma50, sma200=sma200).items()}
    packed["trails"] = {k: pack(x) for k, x in trails.items()}
    packed["vols"] = pack(vols)
    return dict(
        nd=nd, lag=H, times=times, o=o.round(nd).tolist(), h=h.round(nd).tolist(), l=l.round(nd).tolist(), c=c.round(nd).tolist(), future=future, showVolume=show_volume,
        decimals=decimals, mintick=mintick, intraday=tf_sec < 86400, pane=inp.pane, tapes=vSur and inp.tapes,
        tapeBase=dict(tT=TAPE_Y - TAPE_H, tL=OUT_Y - OUT_H, tR=-TAPE_Y - TAPE_H, tM=-OUT_Y - OUT_H, tS=RAIL_Y - RAIL_H), markers=markers,
        landColor=rgba(pal["CONE"], 80), midColor=rgba(pal["CONE"], 50), stopLhColor=rgba(pal["DN"], 50), stopShColor=rgba(pal["UP"], 50),
        sma50Color=pal["SMA50"], sma200Color=pal["SMA200"], vwapColor=rgba(pal["VWAP"], 0), trailVA=rgba(pal["VA"], 75), trailPOC=rgba(pal["POC"], 65),
        bandColor=rgba(pal["CONE"], 40), zeroColor=rgba(pal["NEUT"], 55), proofFColor=rgba(pal["TEXT"], 0), proofHColor=rgba(pal["NEUT"], 20),
        profile=vp["draw"] if inp.vp else dict(boxes=[], lines=[], tags=[]), cone=cone, coneSeries=cone_series, tapeTags=tape_tags, tapeY=TAPE_Y, status=status,
        table=table_rows or [], tablePos=inp.table_pos, tableOn=inp.table, uRaw=[None if (y := _num(x)) is None else round(y, 2) for x in u],           # as the legend shows it: rounded twice, it read a hundredth off the tabs
        colours=list(colours), **packed,
    )


NAN_ = float("nan")


CODE = ("lightweight-charts.standalone.production.js", "chart.js", "tools.js", "studies.js", "replay.js", "chart.css")
BASE = "component/ui.components.anumaan_chart/"        # where Streamlit serves ui/static (components.py declares it)


def _ints(v: list, d: int):
    """v as whole numbers of 10**-d with where they are, or None if that would not give back each value exactly as it is."""
    a = np.array([math.nan if x is None else x for x in v], dtype=float)
    at = np.isfinite(a)
    k = np.rint(a[at] * 10.0 ** d)
    if len(k) and (np.abs(k).max() > 2 ** 50 or not np.array_equal(k / 10.0 ** d, a[at])):
        return None
    return k.astype(np.int64), at


def _placed(k, at) -> list:
    if at.all():
        return k.tolist()
    out = np.full(len(at), None, dtype=object)
    out[at] = k.tolist()
    return out.tolist()


def steps(p: dict) -> dict:
    """The payload with each long row of numbers written as its steps from one bar to the next, in whole numbers of the last digit:
    what a row of prices holds that the one before did not. gzip finds next to nothing in the prices themselves. p["steps"] says
    how each was written (BOOT, widen, reads it back): [where, digits, how], how being
      1 the change since the last value, 2 the change of that change (a line as smooth as VWAP),
      -k the change of its distance from the close k-1 bars before (a band drawn round a close), "o" open, "h" high and "l" low.
    A row that would not come back exactly as it was is left as it is."""
    n, d = len(p["times"]), p.get("nd")
    if n < 2 or d is None:
        return p
    q, how = dict(p), []
    bars = {k: _ints(p[k], d) for k in "cohl"}
    C = bars["c"][0] if all(b is not None and b[1].all() for b in bars.values()) else None
    if C is not None:
        O, H, L = (bars[k][0] for k in "ohl")
        q["o"], q["h"], q["l"] = (O - np.r_[C[0], C[:-1]]).tolist(), (H - np.maximum(O, C)).tolist(), (np.minimum(O, C) - L).tolist()
        q["c"] = np.diff(C, prepend=0).tolist()
        how += [[["c"], d, 1], [["o"], d, "o"], [["h"], d, "h"], [["l"], d, "l"]]

    def row(where: list, digits: int, kind: int) -> None:
        box = q
        for k in where[:-1]:
            if k not in box:
                return
            box[k] = dict(box[k])
            box = box[k]
        v = box.get(where[-1])
        if not isinstance(v, list) or len(v) != n or (got := _ints(v, digits)) is None:
            return
        k, at = got
        if kind < 0:
            if C is None:
                kind = 1
            else:
                k = k - C[np.maximum(np.flatnonzero(at) + kind + 1, 0)]
        k = np.diff(k, prepend=0)
        box[where[-1]] = _placed(np.diff(k, prepend=0) if kind == 2 else k, at)
        how.append([where, digits, kind])
    row(["times"], 0, 2)
    row(["uRaw"], 2, 1)
    near = -(p.get("lag") or 0) - 1
    for k in ("landU", "landD", "midl"):
        row([k, "v"], d, near)
    for k in ("vwap", "vols", "cols", "bandU", "bandD", "stopLh", "stopSh", "proofF", "proofH", "sma50", "sma200"):
        row([k, "v"], d, 2 if k.startswith("sma") or k == "vwap" and p.get("intraday") else 1)
    for k in p.get("trails") or {}:
        row(["trails", k, "v"], d, 1)
    if p.get("coneSeries"):
        for k, digits in (("sig", 7), ("qU", 6), ("qD", 6), *((x, max(5, d + 2)) for x in ("stopL", "stopS", "upper", "lower"))):
            row(["coneSeries", k], digits, 1)
    q["steps"] = how
    return q


def pack(p: dict) -> str:
    """The payload as gzip in base64: a third of its size on the line, and a tenth of it in the server's memory. The same payload
    gives the same text, so a chart that has not changed is not loaded again."""
    p = steps(p) if "times" in p else p
    put = lambda x: json.dumps(x, allow_nan=False, default=_json_default, separators=(",", ":"))      # noqa: E731
    try:
        text = put(p)
    except ValueError:                 # a NaN among them: written as null, which takes a walk through every value
        text = put(_clean(p))
    return base64.b64encode(gzip.compress(text.encode(), 4, mtime=0)).decode()


@functools.lru_cache(maxsize=2)
def _version(stamps: tuple) -> str:
    return hashlib.sha256(b"".join((STATIC / n).read_bytes() for n in CODE)).hexdigest()[:12]


# The chart's program is fetched once and kept in the page, not sent again with every share. The prices come packed (pack above).
BOOT = """(async () => {
  const A = window.ANUMAAN, P = (() => { try { window.parent.document; return window.parent; } catch (e) { return window; } })();
  const get = async (u, n = 0) => {
    try { const r = await fetch(u); if (!r.ok) throw new Error(r.status); return await r.text(); }
    catch (e) { if (n > 4) throw e; await new Promise(ok => setTimeout(ok, 700 * (n + 1))); return get(u, n + 1); }
  };
  // the numbers as they were, from their steps (chart.py, steps)
  const widen = (p) => {
    let C = null;
    for (const [where, d, how] of p.steps || []) {
      const box = where.slice(0, -1).reduce((o, k) => o[k], p), k = where[where.length - 1], a = box[k], m = Number('1e' + d), n = a.length;
      if (typeof how === 'string') {
        const O = how === 'o' ? null : p.o;
        for (let i = 0; i < n; i++) a[i] = how === 'o' ? (a[i] + C[i ? i - 1 : 0]) / m : how === 'h' ? (Math.max(Math.round(O[i] * m), C[i]) + a[i]) / m : (Math.min(Math.round(O[i] * m), C[i]) - a[i]) / m;
        continue;
      }
      let s = 0, t = 0; const keep = k === 'c' ? (C = new Array(n)) : null;
      for (let i = 0; i < n; i++) {
        if (a[i] === null) continue;
        if (how === 2) { t += a[i]; s += t; } else s += a[i];
        if (keep) keep[i] = s;
        a[i] = (how < 0 ? s + C[Math.max(0, i + how + 1)] : s) / m;
      }
    }
    delete p.steps; return p;
  };
  const bytes = (s) => { const t = atob(s), a = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) a[i] = t.charCodeAt(i); return a; };
  A.open = async (s) => widen(JSON.parse(await new Response(new Blob([bytes(s)]).stream().pipeThrough(new DecompressionStream('gzip'))).text()));
  // kept as text, not as a promise: a promise belongs to the frame that made it and never answers once that frame is gone
  const kept = P.__anumaanCode && P.__anumaanCode.v === A.v ? P.__anumaanCode.text : null;
  const program = kept || Promise.all(A.code.map(n => get(new URL(A.base + n + '?v=' + A.v, document.baseURI).href)));
  try {
    const [code, p, c] = await Promise.all([program, A.open(A.pack), A.cmp ? A.open(A.cmp) : { compare: [] }]);
    if (!kept) P.__anumaanCode = { v: A.v, text: code.slice() };
    A.p = Object.assign(p, c); delete A.pack; delete A.cmp;
    code.forEach((t, i) => { const css = A.code[i].endsWith('.css'); if (!css) return; const e = document.createElement('style'); e.textContent = t; document.head.appendChild(e); });
    code.forEach((t, i) => { if (A.code[i].endsWith('.css')) return; const e = document.createElement('script'); e.textContent = t + '\\n//# sourceURL=' + A.code[i]; document.body.appendChild(e); });
    addEventListener('pagehide', () => { try { P.__anumaanDesk.hold(window); } catch (e) { /* no picture: the frame is blank until the next chart */ } });
    // painted: the picture of the last chart comes off (bridge/palette.js, hold). A page in the background paints nothing until it is looked at.
    let k = 0; const on = () => { if (++k < 4) return requestAnimationFrame(on); try { P.__anumaanDesk.painted(window); } catch (e) { /* no page */ } }; on();      // the chart settles its price scale's width in its first two frames
  } catch (e) {
    try { P.__anumaanDesk.painted(window); } catch (e_) { /* no page */ }
    const d = document.createElement('div'); d.className = 'nochart';
    d.textContent = typeof DecompressionStream === 'undefined' ? 'This browser is too old to draw the chart: it needs one from 2023 or later.' : 'The chart could not be loaded. ';
    if (typeof DecompressionStream !== 'undefined') { const b = document.createElement('button'); b.textContent = 'Try again'; b.onclick = () => P.location.reload(); d.appendChild(b); }
    document.body.appendChild(d); console.error(e);
  }
})();"""


def html(packed: str, compare: list, tokens: dict, title: dict, height: int = 796, ws: dict | None = None) -> str:
    """packed: pack(payload). ws: the workspace's copies of what this chart reads from the browser's storage, where they are newer
    (chart.js LS)."""
    v = _version(tuple((STATIC / n).stat().st_mtime_ns for n in CODE))
    cmp_ = pack(dict(compare=[{**x, "c": [None if v_ is None else float(f"{v_:.8g}") for v_ in x["c"]]} for x in compare])) if compare else ""
    data = json.dumps(_clean(dict(pack=packed, cmp=cmp_, tokens=tokens, title=title, height=height, ws=ws or {}, v=v, base=BASE, code=CODE)),
                      allow_nan=False, default=_json_default)
    # A note, a symbol or a workspace's value can hold "</script>": inside the page's script it is written as an escape.
    data = data.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    root = (f":root{{--axis:{tokens['axis']};--ink:{tokens['ink']};--mono:{tokens['monoFont']};--sans:{tokens['font']};"
            f"--panel:{tokens['panel']};--panel-edge:{tokens['panelEdge']};--accent:{tokens['accent']};"
            f"--accent-fill:{tokens['accentFill']};--hover:{tokens['hover']};--menu-bg:{tokens['menuBg']};--bg:{tokens['bg']};"
            f"--border:{tokens['border']};--accent-ink:{tokens['accentInk']};}}"
            f" body{{background:{tokens['bg']};margin:0}} .nochart{{position:fixed;inset:0;display:grid;place-content:center;font:13px var(--sans);color:var(--ink)}}")
    fonts = ("<link rel='preconnect' href='https://fonts.googleapis.com'><link rel='stylesheet' "
             "href='https://fonts.googleapis.com/css2?family=Inter:wght@400..700&family=JetBrains+Mono:wght@400..700&display=swap' "
             "media='print' onload=\"this.media='all'\">")
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Chart</title>{fonts}<style>{root}</style></head><body>"
            f"<div id='frame'><div id='strip'></div><div id='body'><div id='rail'></div>"
            f"<div id='wrap'><div id='chart'></div></div></div></div>"
            f"<script>window.ANUMAAN={data};</script><script>{BOOT}</script></body></html>")


def _clean(o):
    """NaN and infinities become null, recursively - JSON has no NaN."""
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (float, np.floating)):
        return None if (math.isnan(o) or math.isinf(o)) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if (math.isnan(o) or math.isinf(o)) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))


def tokens(dark: bool) -> dict:
    """The chart's colours: the design system's Graphite / Paper surfaces, with TradingView's candle colours."""
    if dark:
        return dict(bg="#1C2025", grid="rgba(255,255,255,0.045)", axis="#B0B9C6", ink="#E1E7F0", border="rgba(255,255,255,0.14)",
                    crosshair="#B0B9C6", crosshairLabel="#30363E", separator="#30363E", separatorHover="rgba(157,189,249,0.25)",
                    candle_up="#089981", candle_down="#F23645", candleUp="#089981", candleDown="#F23645",
                    textUp="#5CDDBB", textDown="#F4A39C",
                    vol_up="rgba(8,153,129,0.45)", vol_down="rgba(242,54,69,0.45)", watermark="rgba(225,231,240,0.045)",
                    panel="rgba(28,32,37,0.94)", panelEdge="rgba(255,255,255,0.24)",
                    accent="#9DBDF9", accentInk="#9DBDF9", accentFill="rgba(157,189,249,0.08)", hover="rgba(255,255,255,0.06)", menuBg="#262B32",
                    font="Inter, -apple-system, 'Segoe UI', system-ui, sans-serif", monoFont="'JetBrains Mono', ui-monospace, Menlo, monospace")
    return dict(bg="#FFFFFF", grid="rgba(15,23,42,0.055)", axis="#444E5B", ink="#141920", border="rgba(15,23,42,0.18)",
                crosshair="#444E5B", crosshairLabel="#2C3643", separator="#DCE1E8", separatorHover="rgba(17,76,140,0.25)",
                candle_up="#089981", candle_down="#F23645", candleUp="#089981", candleDown="#F23645",
                textUp="#07594A", textDown="#8A1F3B",
                vol_up="rgba(8,153,129,0.40)", vol_down="rgba(242,54,69,0.40)", watermark="rgba(20,25,32,0.05)",
                panel="rgba(255,255,255,0.94)", panelEdge="rgba(15,23,42,0.12)",
                accent="#114C8C", accentInk="#114C8C", accentFill="rgba(17,76,140,0.10)", hover="rgba(15,23,42,0.05)", menuBg="#FFFFFF",
                font="Inter, -apple-system, 'Segoe UI', system-ui, sans-serif", monoFont="'JetBrains Mono', ui-monospace, Menlo, monospace")
