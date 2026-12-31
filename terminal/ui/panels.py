"""The bottom panel, arranged by the three questions a trader brings to this chart:

    Plan      what do I do now?          a ticket after VAAYDO (side, next-open entry, trailing stop, size, range in R),
                                         its paths at today's risk, its record here, risk and exposure, every level
    Forecast  how far can it go?         the four horizons as a fan and a term structure, and what followed this state
    Audit     has it been honest here?   calibration by horizon, regime and trend, surprises in band widths,
                                         the exposure's proof, the ledger
    Signals   what changed, and when?    every alert condition as it fired, filterable
    Overview  what is this instrument?   performance, key statistics, profile, technicals

The security's own tabs (Financials, Risk, News, Data) are in desk.py.
"""
from __future__ import annotations

import contextlib
import functools
import html as _html
import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from engine import anumaan as P, data as D, evidence as EV
from engine.board import window
from engine.table import f_pct, fmt, st_name, words
from ui import components as K, say

ALERT_TEXT = {
    "Landing band · close above": "Closed above the range forecast for it. A miss.",
    "Landing band · close below": "Closed below the range forecast for it. A miss.",
    "Stretch ladder · 3+ rungs above": "Above the ranges of three or four horizons at once.",
    "Stretch ladder · 3+ rungs below": "Below the ranges of three or four horizons at once.",
    "Risk · stressed": "Risk entered the top third of its last 500 bars.",
    "Risk · rising": "Risk up over 10% in one horizon. It usually fades.",
    "Midline · close above": "Crossed above the middle of the range forecast for it.",
    "Midline · close below": "Crossed below the middle of the range forecast for it.",
    "Exposure · changed": "The share of a full position to hold changed.",
    "Trend · pull-back in a strong trend": "A strong trend whose last horizon just turned negative.",
    "Trend · signal up": "The trend tape reached +1.06: stronger than the market.",
    "Trend · signal down": "The trend tape reached -0.55: weaker than the market.",
    "Ledger · proven state, positive": "Entered a state this chart's history marks positive.",
    "Ledger · proven state, negative": "Entered a state this chart's history marks negative.",
}
CATEGORY = {"Landing band": "Misses", "Stretch ladder": "Ladder", "Risk": "Risk", "Midline": "Midline", "Exposure": "Exposure",
            "Trend": "Trend", "Ledger": "Ledger"}


# Every panel's height is arithmetic, so side-by-side panels can be made equal: a panel is 2px of border and a 42px header,
# a table is a 34px header row and 34px rows (terminal.css fixes both), a plotly chart is exactly its height (no padding),
# rows of panels are 12px apart. Prose lives behind each header's (i), not in the body.
PANEL, HDR, ROW, GAP, PLOT_PAD, INPUTS, KV, TICKET_ACT = 44, 34, 34, 12, 0, 88, 30, 58
EQUITY = {"INR": 1_000_000.0, "JPY": 10_000_000.0}      # a ticket's first equity, where the viewer has set none


def _table_h(rows: int) -> int:
    return HDR + rows * ROW


def _na(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def _stamp(ts, intraday: bool) -> str:
    return ts.strftime(_date_fmt(intraday))


def _unsigned_zero(s: str) -> str:
    """A figure that rounds to zero carries no sign: "−0.0%" reads "0.0%", as the family's tables and hovers print it."""
    return s[1:] if s[:1] in ("+", "-", "−") and not any(c in "123456789" for c in s) else s


def _px(x, dec):
    # the typographic minus here as well as at the markdown layer: chart hovers (customdata) do not pass through it
    return "—" if _na(x) else _unsigned_zero(f"{x:,.{dec}f}".replace("-", "−"))


def _sg(x, spec: str = ".2f") -> str:
    """A signed number as the family prints one: +1.23 or −0.64 (a typographic minus); zero carries no sign."""
    if _na(x):
        return "—"
    out = format(x, "+" + spec)
    return out[1:] if float(out.rstrip("%").replace(",", "")) == 0 else out.replace("-", "−")


def _signed_pct(x, dec: int = 2) -> str:
    return "—" if _na(x) else _sg(100 * x, f".{dec}f") + "%"


def _fig(tok: dict, height: int) -> dict:
    # The hover is the family's: the panel's own surface, the data face, every series' name in full (Plotly cut
    # "Following exposure" to "Following ex..."), and the numbers formatted here in Python (see _bins).
    return dict(height=height, margin=dict(l=16, r=16, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="JetBrains Mono, monospace", size=12, color=tok["axis"]), hovermode="x unified",
                hoverlabel=dict(bgcolor=tok["bg"], bordercolor=tok["border"], align="left", namelength=-1,
                                font=dict(family="JetBrains Mono, monospace", size=14, color=tok["ink"])),
                # the legend's colour is named: Streamlit's Plotly template paints it from its own dark base, near-white
                # (250, 250, 250) on Paper, over the layout's font. It stands on the figure's top edge (yref="container"),
                # so Plotly keeps room above the plot for every row it wraps to. At y=1.08 of the plot, inside an 8px
                # margin, it was clamped down over the plot: one row over its top on a desktop, three on a phone.
                legend=dict(orientation="h", yref="container", y=1, yanchor="top", x=0, bgcolor="rgba(0,0,0,0)",
                            font=dict(family="JetBrains Mono, monospace", size=12, color=tok["axis"])))


def _edge(v: float) -> str:
    """A bin edge in σ or band widths: as few places as it needs, signed."""
    out = _sg(v, ".3f")
    return out.rstrip("0").rstrip(".") if "." in out else out


def _bins(v: np.ndarray, start: float, end: float, size: float):
    """A probability histogram drawn as bars, so its hover can say what a bin is ("−1 to −0.5σ") rather than Plotly's
    "−1 - −0.501": centres, shares of all the values, counts, and each bin's (lo, hi)."""
    edges = np.arange(start, end + size / 2, size)
    n, _ = np.histogram(v, bins=edges)
    share = n / len(v) if len(v) else n.astype(float)
    return (edges[:-1] + edges[1:]) / 2, share, n, list(zip(edges[:-1], edges[1:]))


def _date_fmt(intraday: bool) -> str:
    return "%d %b %Y %H:%M" if intraday else "%d %b %Y"


def _is_intraday(idx) -> bool:
    return len(idx) > 1 and (idx[-1] - idx[-2]).total_seconds() < 86400


def _dated(x) -> bool:
    """Whether a trace's x values are dates (Plotly keeps a DatetimeIndex as datetime64 or as Timestamps)."""
    if x is None or not len(x):
        return False
    a = np.asarray(x)
    return a.dtype.kind == "M" or isinstance(a.flat[0], (pd.Timestamp, np.datetime64)) or hasattr(a.flat[0], "year")


def _default_hover(fig) -> None:
    """A hover for any trace that brings none of its own, in the family's hand, as the members' shared default.

    Every chart here writes its own hover; this is the net under one added without: Plotly's raw hover signs a loss
    with a hyphen, drops the thousands separator, and heads a bar lying down with its own length. The figure is
    finished here ("1,274.00", "−0.28", "0.00" for a zero); a bar lying down reads its figure from x and is named
    by its category ("RELIANCE: −0.28"), and a chart of nothing else hovers one bar, not an x slice."""
    for tr in fig.data:
        if getattr(tr, "hoverinfo", None) in ("skip", "none") or getattr(tr, "hovertemplate", None):
            continue
        if getattr(tr, "customdata", None) is not None or not hasattr(tr, "y"):
            continue                                  # a trace with data of its own, or not an x-y trace: left alone
        lying = getattr(tr, "type", "") == "bar" and getattr(tr, "orientation", None) == "h"
        vals = getattr(tr, "x" if lying else "y", None)
        if vals is None:
            continue
        cd = []
        for v in vals:
            try:
                f = float(v)
                cd.append("—" if f != f else _unsigned_zero(f"{f:,.2f}".replace("-", "−")))
            except (TypeError, ValueError):
                cd.append("—")
        tr.customdata = cd
        tr.hovertemplate = ("%{y}: %{customdata}" if lying else
                            "%{fullData.name}: %{customdata}" if getattr(tr, "name", None) else "%{customdata}") + "<extra></extra>"
    shown = [tr for tr in fig.data if getattr(tr, "hoverinfo", None) != "skip"]
    if fig.layout.hovermode in ("x", "x unified") and shown and all(
            getattr(tr, "type", "") == "bar" and getattr(tr, "orientation", None) == "h" for tr in shown):
        fig.layout.hovermode = "closest"


def _chart(fig) -> None:
    _default_hover(fig)
    # Every axis names its own colours. Streamlit's Plotly template paints tick labels, axis titles and the zero line
    # from its static dark base, over the layout's font: on Paper the labels were a faint near-white and the zero line
    # near-black. The axis tone is the page's (Paper #444E5B, Slate #B0B9C6); the zero line is the panel's hairline.
    tone = _TOK.get("axis", "#B0B9C6")
    if fig.layout.hovermode in ("x unified", "y unified"):
        # A series' line in a unified hover reads "Name: value", as every member's: a template with no <extra> left
        # Plotly to print the name itself, as "Median here : −0.01R", a space before the colon.
        for tr in fig.data:
            t = getattr(tr, "hovertemplate", None)
            if isinstance(t, str) and "<extra>" not in t and getattr(tr, "name", None):
                tr.hovertemplate = "%{fullData.name}: " + t + "<extra></extra>"
        # The hover's header is the bar's date, as the family writes one, unless the axis names its own format.
        for ax in [fig.layout[k] for k in fig.layout if k.startswith("xaxis")]:
            if not ax.hoverformat and any(_dated(getattr(tr, "x", None)) for tr in fig.data):
                ax.hoverformat = "%d %b %Y"
    for upd in (fig.update_xaxes, fig.update_yaxes):
        upd(tickfont=dict(color=tone), title_font=dict(color=tone), zerolinecolor=_TOK.get("border", "rgba(15,23,42,0.12)"),
            showline=False)           # gridlines only, as every member's charts
    st.plotly_chart(fig, width="stretch", config=dict(displayModeBar=False))


def _pct_abs(x) -> str:
    """A distance whose side is said in words takes no sign."""
    return f"{100 * abs(x):.2f}%"


def _units(u: float) -> str:
    if _na(u):
        return "—"
    return f"{u:,.0f}" if u >= 100 else f"{u:,.2f}" if u >= 1 else f"{u:,.4f}"


def _need() -> str:
    """How many bars the first reading takes, as the engine counts them."""
    return say.count(P.WARM + 1, "bar")


def _exposure_help(inp) -> str:
    """The exposure in words, from the settings it runs on (engine/anumaan.py, section 5)."""
    out = f"Risk: this chart's average risk over its risk now, at most {f_pct(inp.cap, '#')}. "
    if inp.mode != "Risk only":
        out += (f"Trend: from {f_pct(inp.floor, '#')} in a strong downtrend, through {f_pct((1 + inp.floor) / 2, '#')} with no trend, to 100% in a "
                "strong uptrend. The exposure is one times the other. ")
    return out + (f"It changes only once that has moved {fmt(100 * inp.step, '#')} points. " if inp.step > 0 else "")


def _risk_words(W: dict, prk) -> str:
    """The risk card's second line: calm, normal or stressed, its rank, and where it is going, each only when it is known."""
    return " · ".join(x for x in (W["regTxt"], _rank(prk), W["rmWord"]) if x != "warming")


def _ladder(s: dict, t: int) -> str:
    """How many of the four horizons' ranges the close is outside."""
    if not s["ladOk"][t]:
        return "too few bars to judge its ranges"
    up, dn = int(s["ladUp"][t]), int(s["ladDn"][t])
    return " and ".join(f"{w} {n}" for w, n in (("above", up), ("below", dn)) if n) + " of its four ranges" if up or dn else "inside all four of its ranges"


# ═══ PLAN ═══════════════════════════════════════════════════════════════════
_TOK: dict = {}


def tok_axis() -> str:
    return _TOK.get("axis", "#B0B9C6")


def _earnings_note(idx, tf: str, earnings, H: int) -> str:
    """The next results, when they fall inside the horizons shown: the ranges know nothing of a date."""
    n = EV.bars_until(idx, earnings, tf) if earnings is not None else None
    if n is None or n > 4 * H:
        return ""
    return (f"Results are due {earnings:%d %b %Y}, about {n} {'bar' if n == 1 else 'bars'} away. The ranges and stops here are learned from "
            "every bar alike and know nothing of the date.")


def plan(e: dict, vp: dict, df: pd.DataFrame, decimals: int, currency: str, intraday: bool, tok: dict, *, ticker: str = "",
         kind: str = "", tf: str = "D", earnings=None, equities: dict | None = None, on_equity=None, on_alert=None) -> None:
    """The plan as a ticket, after VAAYDO: a side, an entry at the next open, a trailing stop built on the script's stop,
    a size, a range - then the ticket on 4,000 paths at today's risk, beside its record on this chart."""
    from engine import ticket as TK
    _TOK.clear(); _TOK.update(tok)
    s, inp = e["series"], e["inputs"]
    t = e["n"] - 1
    W = words(e, t)
    c = float(df.close.iloc[-1])
    H = inp.H
    sig, sH = s["sig"][t], s["sH"][t]
    if _na(sig):
        K.box(f"No plan yet: the risk forecast needs {_need()} before its first reading, and this chart has {t + 1:,}.")
        return
    lo, hi, stopL, stopS = s["lower"][t], s["upper"][t], s["stopL"][t], s["stopS"][t]
    o_, c_ = df.open.to_numpy(float), df.close.to_numpy(float)
    cost = 2.0 * inp.cost / 10000.0                       # the script's cost, on the way in and out
    # The side is given to the control as its default on every run. Set through the session it reached the page once, and a
    # second run before the tab was drawn left neither side lit. A click on the lit side empties the control: a new key starts
    # it again on the side it had.
    ss_ = st.session_state
    side_last = ss_.setdefault("_ticket_side_last", "Long")
    side_key = f"ticket_side_{ss_.setdefault('_ticket_side_n', 0)}"
    if side_key in ss_ and ss_[side_key] is None:
        ss_["_ticket_side_n"] += 1
        side_key = f"ticket_side_{ss_['_ticket_side_n']}"
    if side_key not in ss_:              # fixed while the control lives: a changed default would start it over
        ss_["_ticket_side_def"] = side_last
    side_name = ss_["_ticket_side_last"] = ss_.get(side_key) or side_last
    side = 1 if side_name == "Long" else -1
    stop_raw = stopL if side > 0 else stopS
    k = TK.k_factor(c, stop_raw)
    stop0, dist = c * k, abs(1.0 - k)
    hz = (H, 2 * H, 3 * H)
    z = TK.shocks(o_, c_, s["sig"])
    # how far today's stop is, in the moves it must survive, beside its usual distance on this chart: what most often
    # sets today's simulated stop-outs apart from the record's
    far = dist / sH
    with np.errstate(divide="ignore", invalid="ignore"):
        usual = float(np.nanmedian(np.abs(1.0 - TK.k_factor(c_, s["stopL" if side > 0 else "stopS"])) / s["sH"]))
    sim = TK.simulate(z, side, k, sig, hz[-1], cost)
    rec = TK.replay(o_, c_, s["stopL" if side > 0 else "stopS"], side, hz[-1], cost)

    now_ = s["dial"][t]                        # what the exposure would be with no step: it is held until the two are a step apart
    exp_sub = (f"risk {f_pct(s['dialR'][t], '#')}" + ("" if inp.mode == "Risk only" else f" × trend {f_pct(s['dialT'][t], '#')} = {f_pct(now_, '#')}")
               + (f" now · held until {fmt(100 * inp.step, '#')} points off" if f_pct(now_, "#") != f_pct(s["E"][t], "#") else ""))
    L4 = f"{e['last']['h0']}, {H}, {e['last']['h2']} and {e['last']['h3']}"
    a = sim.at(H) if sim else None
    b = rec.at(H) if rec else None
    K.kpi_strip([
        dict(label="Exposure", value=f_pct(s["E"][t], "#"),
             subtext=exp_sub,
             tooltip="The share of a full position to hold in this instrument. " + _exposure_help(inp)
                     + "Tested on daily and weekly bars; on hourly bars it lost to buy and hold."),
        dict(label=f"Risk · {H} bars", value=f"±{f_pct(sH, '#.0')}", tone="warning" if s["regRaw"][t] == 2 else "neutral",
             subtext=_risk_words(W, s["prk"][t]),
             tooltip=f"One standard move over {H} bars, written σ on this tab: on past bars about seven closes in ten ended inside it. Then where risk stands among its "
                     f"last 500 bars, and whether it has risen or fallen by more than 10% in {H} bars."),
        dict(label="Trend", value="too few bars" if W["trTxt"] == "warming" else W["trTxt"], tone="success" if s["trRaw"][t] == 2 else "danger" if s["trRaw"][t] == 0 else "neutral",
             subtext=_ladder(s, t),
             tooltip="The average of the moves over 63, 126 and 252 bars, each in units of today's risk (σ). Up above +0.5σ, down below −0.5σ. Then the last close "
                     f"against the ranges forecast for it {L4} bars ago."),
        dict(label=f"Trailing stop · {side_name.lower()}", value=_px(stop0, decimals), tone="danger" if side > 0 else "success",
             subtext=f"{f_pct(dist, '#.0')} {'below' if side > 0 else 'above'} · {far:.1f}σ away, usually {usual:.1f}σ",
             tooltip=(f"The ticket's own stop: {TK.STOP_MULT}× as far as the script's {side_name.lower()} stop, trailing the best close since entry. "
                      "Checked on each close and filled at the next open. It is set again from the price you are filled at.")),
        dict(label=f"Stopped in {H} bars", value=f_pct(a["stopped"], "#") if a else "—",
             subtext=(f"on record {f_pct(b['stopped'], '#')} · in {hz[-1]} bars {f_pct(sim.at(hz[-1])['stopped'], '#')}, on record "
                      f"{f_pct(rec.at(hz[-1])['stopped'], '#')}") if (a and b) else "",
             tooltip=(f"Today's ticket on {TK.N_PATHS:,} simulated paths at today's risk. On record: the same rule opened after every past bar of "
                      "this chart, each with its own stop. They differ most when today's stop is nearer or further than usual (the card beside).")),
    ], key="kpi-plan", max_cols=5)
    for text in (_earnings_note(df.index, tf, earnings, H),
                 "The exposure was made for daily and weekly bars; on hourly bars it lost to buy and hold. Here it only caps the size."
                 if intraday else ""):
        if text:
            K.box(text)

    st_ = vp["state"]
    lv = [("Script's short stop", stopS), ("Cone · upper", hi), ("Cone · lower", lo), ("Script's long stop", stopL),
          (f"Trailing stop · {side_name.lower()}", stop0),
          ("Landing band · upper", s["upper"][t - H] if t >= H else float("nan")),
          ("Landing band · lower", s["lower"][t - H] if t >= H else float("nan")), ("Midline", s["midL"][t]),
          ("Point of control · POC", st_["poc"]), ("Value area high · VAH", st_["vah"]), ("Value area low · VAL", st_["val"]),
          ("Average price · VWAP", st_["vwap"]), ("Prior POC", st_["prev_poc"]), ("Prior VAH", st_["prev_vah"]), ("Prior VAL", st_["prev_val"])]
    if intraday:
        lv += [("Initial balance high · IBH", st_["ibh"]), ("Initial balance low · IBL", st_["ibl"])]
    lv += [("Untouched POC", y) for y, _ in st_.get("naked", []) if not _na(y) and y != st_["prev_poc"]]
    lv = [(k_, v) for k_, v in lv if not _na(v) and v > 0]
    lv.append(("Close", c))
    lv.sort(key=lambda kv: -kv[1])

    # ── row 1: the ticket, and its paths ──
    TICKET_ROWS = 8
    ticket_h = PANEL + INPUTS + TICKET_ROWS * KV + TICKET_ACT
    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("ticket", "Ticket", context="entry at the next open, a trailing stop",
                     help=("The side is yours: the script forecasts how far, not which way. Entry is at the next open. The stop trails the best close at "
                           f"{TK.STOP_MULT}× the script's stop distance, is checked on the close and filled at the next open. Size: the units that lose your "
                           "risk at the first stop, never more than the exposure allows, in whole lots. R is the risk taken: the distance from entry to the first stop.")):
            with st.container(key="sizeinputs"):
                a_, b_, c2, d_ = st.columns(4, gap="small")
                a_.segmented_control("Side", ["Long", "Short"], default=ss_["_ticket_side_def"], key=side_key)
                # an account is kept in one currency: 10 lakh rupees is not 10 lakh dollars, so each currency has its own
                cur, unit = D.money_unit(currency or "")
                eq_key = f"equity_{cur or 'x'}"
                equity = b_.number_input(f"Equity · {cur}" if cur else "Equity", min_value=0.0,
                                         value=float((equities or {}).get(cur) or EQUITY.get(cur, 100_000.0)), step=10_000.0, format="%.0f",
                                         key=eq_key, on_change=(lambda: on_equity(cur, st.session_state[eq_key])) if on_equity else None,
                                         help="One for each currency, kept while this page is open and not saved to your workspace.")
                risk = c2.number_input("Risk · %", min_value=0.05, max_value=10.0, value=float(inp.risk), step=0.05,
                                       format="%.2f", key=f"risk_pct_{inp.risk}",
                                       help="The share of your equity the ticket loses if the first stop is hit. It opens on Risk per trade in Settings.")
                fut = D.future_lot(ticker)
                coin = kind == "CRYPTOCURRENCY"
                share = kind in ("EQUITY", "ETF")
                # an index, a future, and an Indian share sold short overnight are traded by the contract
                by_contract = bool(fut) and (not share or side < 0)
                lot_help = ("The smallest amount to trade: 1 for a share, a fraction of a coin, one contract for a future."
                            + (f" One futures contract here is {fut:,} units." if fut else ""))
                lot_key = f"lot_{ticker}_{'c' if by_contract else 'u'}"
                if coin:
                    lot = d_.number_input("Lot · units", min_value=0.0001, value=0.001, step=0.001, format="%.4f", key=lot_key, help=lot_help)
                else:
                    lot = d_.number_input("Lot · units", min_value=1, value=int(fut) if by_contract else 1, step=1, key=lot_key, help=lot_help)
            risk_amt = equity * risk / 100.0
            per_unit, price = c * dist * unit, c * unit                # in the account's currency
            u_risk = risk_amt / per_unit if per_unit > 0 else float("nan")
            # The dial's trend half cuts a holding in a downtrend. A short is not a holding: only the risk half speaks of it.
            E = s["E"][t] if side > 0 else s["dialR"][t]
            u_dial = (0.0 if _na(E) else E) * equity / price
            u_raw = min(u_risk, u_dial) if not _na(u_risk) else u_dial
            lots = int(math.floor(u_raw / lot + 1e-9)) if u_raw == u_raw else 0
            u = lots * lot
            capped = "exposure" if u_dial < u_risk else "risk"
            need = lot * max(per_unit / (risk / 100.0), price / E if not _na(E) and E > 0 else 0.0)
            size = (f"{lots:,} lot{'s' if lots != 1 else ''} of {lot:,}" if lot > 1 else f"{u:,.4f}".rstrip("0").rstrip(".") + (" unit" if u == 1 else " units"))
            how = ("" if side > 0 or not ticker.endswith(".NS") or not share else
                   " · through its future" if by_contract else " · within the day only: it has no future")
            if kind == "INDEX":
                how = " · for reference: NSE lists no contract on it" if ticker == "^INDIAVIX" else " · through its future" if fut else " · through a future or a fund: an index is not sold"
            r_lo, r_hi = side * (lo / c - 1) / dist, side * (hi / c - 1) / dist
            K.kv_list([
                ("Order", f"{'Buy' if side > 0 else 'Sell'} at the next open{how} · ref. {_px(c, decimals)}"),
                ("To trade", (f"<b>{size}</b> · {u * price:,.0f} · {f_pct(u * price / equity, '#')} of equity · set by {capped}" if lots else
                              f"none: one lot of {lot:,} needs {need:,.0f} of equity at this risk")),
                ("Stop", f"{_px(stop0, decimals)} · {f_pct(dist, '#.00')} from the best close since entry"),
                ("Risk per unit (1R)", _px(per_unit, decimals)),
                (f"At {fmt(risk, '0.00')}% risk", f"{_units(u_risk)} units · {f_pct(u_risk * price / equity if equity else float('nan'), '#')} of equity"),
                ("Exposure allows" + ("" if side > 0 else " · risk half, for a short"), f"{_units(u_dial)} units · {f_pct(E, '#')} of equity"),
                (f"Range · {H} bars", f"{_px(lo, decimals)} ({_sg(r_lo)}R) – {_px(hi, decimals)} ({_sg(r_hi)}R)"),
                ("Cost · in and out", f"{_cost(2 * inp.cost)} of the price · {_sg(-cost / dist)}R"),
            ])
            with st.container(key="ticketact"):
                if on_alert:
                    st.button(f"Alert me at {_px(stop0, decimals)}", icon=":material/add_alert:", key="stop_alert", on_click=on_alert,
                              args=(stop0, "below" if side > 0 else "above"),
                              help="A price alert at the ticket's first stop. The stop itself is judged on the close, and trails.")
    with right:
        with K.panel("paths", "Paths", context=f"the ticket on {TK.N_PATHS:,} paths at today's risk · R by bar, after costs",
                     help=("Each path is made of runs of 5 bars drawn at random from this chart's own past, resized to today's risk, with no push up or down. The bands "
                           "hold 50% and 80% of paths; a stopped path keeps its exit. The dashed line is the median on record: the same rule "
                           "from every past bar of this chart. The bars below show the share stopped by each bar. R is the distance from entry to the first stop.")):
            if sim is None:
                K.note("Too few bars to simulate: it needs 60 with a risk forecast.")
            else:
                q = sim.band()
                x = np.arange(1, hz[-1] + 1)
                fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.74, 0.26], vertical_spacing=0.06)
                acc = "rgba(157,189,249,{a})"
                # R values as finished strings: Plotly's own %{y:.2f} signs a loss with a hyphen.
                _r = lambda a: [_unsigned_zero(f"{v:.2f}".replace("-", "\u2212")) for v in np.asarray(a, dtype=float)]
                fig.add_trace(go.Scatter(x=x, y=q[4], line=dict(width=0), hoverinfo="skip", showlegend=False), 1, 1)
                fig.add_trace(go.Scatter(x=x, y=q[0], line=dict(width=0), fill="tonexty", fillcolor=acc.format(a=0.10),
                                         name="80% of paths", customdata=_r(q[0]), hovertemplate="%{customdata}R"), 1, 1)
                fig.add_trace(go.Scatter(x=x, y=q[3], line=dict(width=0), hoverinfo="skip", showlegend=False), 1, 1)
                fig.add_trace(go.Scatter(x=x, y=q[1], line=dict(width=0), fill="tonexty", fillcolor=acc.format(a=0.18),
                                         name="50%", customdata=_r(q[1]), hovertemplate="%{customdata}R"), 1, 1)
                fig.add_trace(go.Scatter(x=x, y=q[2], line=dict(color=acc.format(a=1), width=1.6), name="Median", customdata=_r(q[2]), hovertemplate="%{customdata}R"), 1, 1)
                if rec is not None:
                    fig.add_trace(go.Scatter(x=x, y=np.median(rec.R, axis=0), line=dict(color=tok_axis(), width=1, dash="dash"),
                                             name="Median on record", customdata=_r(np.median(rec.R, axis=0)), hovertemplate="%{customdata}R"), 1, 1)
                fig.add_hline(y=0, line=dict(color=tok_axis(), width=1, dash="dot"), row=1, col=1)
                fig.add_hline(y=-1, line=dict(color="rgba(242,54,69,0.55)", width=1, dash="dot"), row=1, col=1)
                fig.add_trace(go.Bar(x=x, y=100 * sim.stopped_by_bar(), marker_color="rgba(242,54,69,0.45)", name="Stopped",
                                     hovertemplate="%{y:.0f}%"), 2, 1)
                fig.update_layout(**_fig(_TOK, ticket_h - PANEL - PLOT_PAD), bargap=0.25)
                fig.update_xaxes(gridcolor=_TOK["grid"], zeroline=False, title=None)
                fig.update_xaxes(title=dict(text="bars after the fill", font=dict(size=12)), row=2, col=1)
                fig.update_yaxes(gridcolor=_TOK["grid"], zeroline=False, side="right", ticksuffix="R", row=1, col=1)
                # nticks: on a phone the legend's rows come out of this fixed height, and four percent labels in the
                # stopped pane's ~45px touched one another
                fig.update_yaxes(gridcolor=_TOK["grid"], zeroline=False, side="right", ticksuffix="%", rangemode="tozero", nticks=3,
                                 row=2, col=1)
                _chart(fig)

    # ── row 2: outcomes by horizon and the risk chart; the level ladder ──
    out_rows = []
    for h in hz:
        for name, oc in (("Simulated", sim), ("On record", rec)):
            if oc is None:
                continue
            m = oc.at(h)
            out_rows.append({"Ticket": f"{name} · {h} bars", "Stopped": f_pct(m["stopped"], "#"), "Median": f"{_sg(m['median'])}R",
                             "Mean": f"{_sg(m['mean'])}R", "10th": f"{_sg(m['p10'])}R", "90th": f"{_sg(m['p90'])}R",
                             "≥ +1R": f_pct(m["ge1"], "#"), "≥ +2R": f_pct(m["ge2"], "#")})
    ladder_tbl = _table_h(len(lv))
    out_h = PANEL + _table_h(len(out_rows))
    chart_h = max(220, PANEL + ladder_tbl - out_h - GAP - PANEL - PLOT_PAD)
    ladder_tbl = max(ladder_tbl, out_h + GAP + PANEL + chart_h + PLOT_PAD - PANEL)
    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("outcomes", "Outcomes", context=f"R at {hz[0]}, {hz[1]} and {hz[2]} bars · simulated, and on record",
                     help=("Simulated: today's ticket on the paths. " + (f"On record: the same rule opened after each of {rec.n:,} past bars of this chart, with its own "
                           "stop, so the chart's own rise or fall is in it. " if rec else "") +
                           "One ticket in ten did worse than the 10th column and one in ten better than the 90th; the last two columns are the share that "
                           "stood at 1R and 2R or more. A stopped ticket counts at its exit. The simulated median is near zero by design: no direction is assumed.")):
            K.table(pd.DataFrame(out_rows), align_left=("Ticket",),
                    tone={k_: (lambda x: None if x in ("—",) else "var(--long)" if x.startswith("+") else
                               "var(--short)" if x.startswith("−") else None) for k_ in ("Median", "Mean", "10th", "90th")})
        n = min(250, t + 1)
        with K.panel("riskexp", "Risk and exposure", context=f"the last {n} bars",
                     help="Above, where risk stands among its last 500 bars, from 0 to 100; the dotted lines split it into calm, normal and stressed thirds. "
                          "Below, the exposure. " + _exposure_help(inp)):
            idx = df.index[-n:]
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.55, 0.45], vertical_spacing=0.08)
            fig.add_trace(go.Scatter(x=idx, y=s["prk"][-n:], name="Risk rank", line=dict(color="rgba(240,199,102,0.95)", width=1),
                                     fill="tozeroy", fillcolor="rgba(240,199,102,0.10)", hovertemplate="%{y:.0f} of 100"), 1, 1)
            for v in (100 / 3, 200 / 3):
                fig.add_hline(y=v, line=dict(color=tok_axis(), width=1, dash="dot"), row=1, col=1)
            fig.add_trace(go.Scatter(x=idx, y=100 * s["E"][-n:], name="Exposure", line=dict(color="rgba(157,189,249,0.9)", width=1, shape="hv"),
                                     fill="tozeroy", fillcolor="rgba(157,189,249,0.10)", hovertemplate="%{y:.0f}%"), 2, 1)
            fig.update_layout(**_fig(_TOK, chart_h))
            fig.update_xaxes(gridcolor=_TOK["grid"], zeroline=False, hoverformat=_date_fmt(intraday))
            fig.update_yaxes(gridcolor=_TOK["grid"], zeroline=False, side="right", range=[0, 100], tickvals=[0, 33, 67, 100], row=1, col=1)
            fig.update_yaxes(gridcolor=_TOK["grid"], zeroline=False, side="right", range=[0, 105], tickvals=[0, 50, 100], ticksuffix="%", row=2, col=1)
            _chart(fig)
    with right:
        with K.panel("levels", "Levels", context=f"by price · distance from the close in % and in {H}-bar moves",
                     help=f"σ is one standard move over {H} bars: a level at ±1σ is one such move away. Cone: where the close should be {H} bars from now. Landing band: the "
                          f"range forecast {H} bars ago for today, and the midline its middle. The rest is from the volume profile: POC is the price with the most "
                          "volume this session, the value area holds most of the volume, VWAP is the average price by volume, and Prior is the session before. "
                          "An untouched POC is an older one that price has not come back to."):
            rows = [{"Level": k_, "Price": _px(v, decimals), "From close": "—" if k_ == "Close" else _signed_pct(v / c - 1),
                     "σ": "—" if k_ == "Close" else _sg(math.log(v / c) / sH)} for k_, v in lv]
            close_row = next(i for i, (k_, _) in enumerate(lv) if k_ == "Close")
            K.table(pd.DataFrame(rows), mark=close_row, align_left=("Level",), height=ladder_tbl,
                    tone={"From close": lambda x: "var(--long)" if x.startswith("+") else "var(--short)" if x.startswith("−") else None})


# ═══ FORECAST ═══════════════════════════════════════════════════════════════
def _rank(x, spec: str = "#") -> str:
    return "too few bars to rank" if _na(x) else f"rank {fmt(x, spec)} of 100"


def _cost(bp: float) -> str:
    """A cost in hundredths of a percent as the percentage it is: 5 → "0.05%"."""
    return f"{bp / 100:.4f}".rstrip("0").rstrip(".") + "%"


def _verdict(s: dict, t: int) -> str:
    z = s["lZ"][t]
    return "too few to judge" if _na(z) else "proven positive" if z >= 2 else "proven negative" if z <= -2 else "unproven"


def forecast(e: dict, df: pd.DataFrame, tok: dict, decimals: int, *, tf: str = "D", sec: int = 86400, earnings=None, key: str = "") -> None:
    _TOK.clear(); _TOK.update(tok)
    s, L, inp = e["series"], e["last"], e["inputs"]
    t = e["n"] - 1
    H = inp.H
    sig, c = s["sig"][t], float(df.close.iloc[-1])
    if _na(sig):
        K.box(f"No forecast yet: it needs {_need()} before its first reading, and this chart has {t + 1:,}.")
        return
    hs = [L["h0"], H, L["h2"], L["h3"]]
    ups = [c * math.exp(s[f"qU{i}"][t] * sig * math.sqrt(h)) for i, h in enumerate(hs)]
    dns = [c * math.exp(-s[f"qD{i}"][t] * sig * math.sqrt(h)) for i, h in enumerate(hs)]
    ends = [EV.horizon_end(df.index, h, tf, sec) for h in hs]
    skill = [EV.cone_skill(e, df.close.to_numpy(float), i, h) for i, h in enumerate(hs)]
    by = lambda x: x if x.endswith(("sessions", "session")) else f"by {x}"
    held = []                                   # each horizon's (share that held here, settled forecasts)
    for i in range(4):
        ok = s[f"ok{i}"].astype(bool)
        n = int(ok.sum())
        held.append((1 - float(s[f"mU{i}"][ok].mean() + s[f"mD{i}"][ok].mean()) if n else float("nan"), n))
    aim = lambda i: f"aims at {fmt(inp.cover, '#')}%" + ("" if _na(held[i][0]) else f", held {100 * held[i][0]:.0f}% here")
    W = words(e, t)
    K.kpi_strip([
        dict(label=f"{hs[i]} bars · {by(ends[i])}", value=f"{_px(dns[i], decimals)} – {_px(ups[i], decimals)}",
             subtext=f"{_signed_pct(dns[i] / c - 1, 1)} to {_signed_pct(ups[i] / c - 1, 1)} · {aim(i)}",
             tone="warning" if EV.off_target(held[i][0], inp.cover / 100, held[i][1], hs[i]) else "neutral",
             tooltip="Where the close should be at the end of the horizon, that share of the time, and how often it was on this chart. Amber when that is off by more than chance. The date counts weekdays and knows no holidays.")
        for i in (1, 3)] + [
        dict(label="Direction", value=_verdict(s, t), subtext=f"after {st_name(int(s['st'][t])).replace(' · ', ', ')}" if s["st"][t] >= 0 else "no state yet",
             tooltip="Whether what followed this state on this chart differs from what usually follows. Unproven is the usual answer: the script forecasts how far, not which way."),
        dict(label="Risk", value="not ranked yet" if W["regTxt"] == "warming" else W["regTxt"], tone="warning" if s["regRaw"][t] == 2 else "neutral", subtext=" · ".join(x for x in (_rank(s["prk"][t]), W["rmWord"]) if x != "warming"),
             tooltip=f"Risk's place among its last 500 bars, and whether it has risen or fallen by more than 10% in {H} bars. Every range here is as wide as risk is now."),
    ], key="kpi-forecast", max_cols=4)
    if note := _earnings_note(df.index, tf, earnings, H):
        K.box(note)
    if held[1][1] < 20 * H:
        sep = held[1][1] // H
        K.box(f"Too short a record to lean on: {held[1][1]:,} forecasts of {H} bars have ended here, about {sep} separate "
               f"{'stretch' if sep == 1 else 'stretches'}. The ranges are still learning this chart; a shorter interval has more history.")
    if any(ups[i + 1] < ups[i] or dns[i + 1] > dns[i] for i in range(3)):
        K.box("One of the longer ranges is narrower on a side than a shorter one. Each horizon learns its own width from its own misses, so they can "
               "cross; read the wider of the two.")
    # right column: term structure over stops; the fan takes the column's height
    term_h, stops_h = PANEL + _table_h(4), PANEL + _table_h(2)
    fan_h = term_h + GAP + stops_h - PANEL - PLOT_PAD
    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("fan", "Forward ranges", context=f"where the close should be {fmt(inp.cover, '#')}% of the time · stops at {H} bars",
                     help="Each horizon's range from the last close, joined into a fan. The dashed lines are the script's long and short stops: each should be "
                          f"touched within {H} bars {fmt(inp.stop, '#')}% of the time."):
            back = min(80, t + 1)
            hist = df.close.iloc[-back:].to_numpy(float)
            fig = go.Figure()
            xs = [0] + hs
            fig.add_trace(go.Scatter(x=xs + xs[::-1], y=[c] + ups + dns[::-1] + [c], fill="toself", fillcolor="rgba(157,189,249,0.10)",
                                     line=dict(width=0), hoverinfo="skip", showlegend=False))
            tip = "%{customdata}<extra></extra>"
            cone = lambda side, vals: [f"Close · now<br>{_px(c, decimals)}"] + [
                f"{side} · in {h} bars<br>{_px(v, decimals)} ({_signed_pct(v / c - 1)})" for h, v in zip(hs, vals)]
            fig.add_trace(go.Scatter(x=xs, y=[c] + ups, mode="lines+markers", name="Cone", line=dict(color="rgba(157,189,249,0.85)", width=1),
                                     marker=dict(size=5), customdata=cone("High", ups), hovertemplate=tip))
            fig.add_trace(go.Scatter(x=xs, y=[c] + dns, mode="lines+markers", name="Cone", showlegend=False,
                                     line=dict(color="rgba(157,189,249,0.85)", width=1), marker=dict(size=5),
                                     customdata=cone("Low", dns), hovertemplate=tip))
            days = df.index[-back:]
            fig.add_trace(go.Scatter(x=list(range(-back + 1, 1)), y=hist, name="Close", line=dict(color=tok["ink"], width=1.3),
                                     customdata=[f"Close · {d.strftime(_date_fmt(_is_intraday(days)))}<br>{_px(v, decimals)}" for d, v in zip(days, hist)],
                                     hovertemplate=tip))
            for nm, px_, col in (("Short stop", s["stopS"][t], tok["candleUp"]), ("Long stop", s["stopL"][t], tok["candleDown"])):
                lab = f"{nm} · for {H} bars<br>{_px(px_, decimals)} ({_signed_pct(px_ / c - 1)})"
                fig.add_trace(go.Scatter(x=[0, H], y=[px_] * 2, mode="lines", name=nm, line=dict(color=col, width=1, dash="dash"),
                                         customdata=[lab, lab], hovertemplate=tip))
            for h, u_ in zip(hs, ups):
                fig.add_annotation(x=h, y=u_, text=f"{h}", showarrow=False, yshift=10, font=dict(size=12, color=tok["axis"]))
            fig.update_layout(**dict(_fig(tok, fan_h), hovermode="closest"))
            fig.update_xaxes(gridcolor=tok["grid"], zeroline=True, zerolinecolor=tok["grid"], title=dict(text="bars from now", font=dict(size=12)))
            fig.update_yaxes(gridcolor=tok["grid"], side="right", tickformat=",")
            _chart(fig)
    with right:
        with K.panel("term", "Ranges by horizon", context="and how often each held on this chart",
                     help="Each horizon learns its own width from its own misses. Width is from low to high, as a share of the last close. Against plain: its score, which "
                          f"charges for width and for every miss, against a plain range that held the same share of this chart's last {EV.PLAIN:,} moves."):
            rows = []
            for i, h in enumerate(hs):
                rows.append({"Horizon": f"{h} bars", "Ends": ends[i], "Low": _px(dns[i], decimals), "High": _px(ups[i], decimals),
                             "Width": f_pct((ups[i] - dns[i]) / c, "#.0"), "Held here": held[i][0], "Against plain": skill[i]["skill"]})
            K.table(pd.DataFrame(rows), align_left=("Horizon", "Ends"), fmt={"Held here": lambda x: "—" if _na(x) else f"{100 * x:.1f}%", "Against plain": _skill},
                    tone={"Against plain": _skill_tone})
        reg_now, tr_now = int(s["reg"][t]), int(s["trRaw"][t])
        regs = pd.Series(s["reg"]).shift(H).to_numpy()
        trs_ = pd.Series(np.where(np.isnan(s["T"]), np.nan, s["trRaw"])).shift(H).to_numpy()
        ok = s["settled"].astype(bool)
        rlab, tcol = ("calm", "normal", "stressed")[reg_now], ("In a downtrend", "With no trend", "In an uptrend")[tr_now]
        with K.panel("stops", "Stops", context=f"touched within {H} bars · target {fmt(inp.stop, '#')}%",
                     help="How often each stop was touched on this chart overall, and among forecasts made in the same risk regime and "
                          "trend state as today's."):
            rows = []
            for side, px_, hit in (("Long", s["stopL"][t], s["mS"]), ("Short", s["stopS"][t], s["mR"])):
                mr, mt = ok & (regs == reg_now), ok & (trs_ == tr_now)
                rows.append({"Stop": side, "Price": _px(px_, decimals), "Distance": f_pct(abs(px_ / c - 1), "#.00"),
                             "Touched": float(hit[ok].mean()) if ok.any() else float("nan"),
                             f"In {rlab} risk": float(hit[mr].mean()) if mr.any() else float("nan"),
                             tcol: float(hit[mt].mean()) if mt.any() else float("nan")})
            pc = lambda x: "—" if _na(x) else f"{100 * x:.1f}%"
            cols3 = ["Touched", f"In {rlab} risk", tcol]
            K.table(pd.DataFrame(rows), align_left=("Stop",), fmt={k: pc for k in cols3})

    st_now = int(s["st"][t])
    y, stv = s["yOut"], s["st"]
    prior = np.r_[np.full(H, -1), stv[:-H]] if len(stv) > H else np.full(len(stv), -1)
    scored = s["settled"].astype(bool) & ~np.isnan(y) & (prior >= 0)
    allv = y[scored]
    this = y[scored & (prior == st_now)] if st_now >= 0 else np.array([])
    stats_rows = 7
    hist_h = PANEL + _table_h(stats_rows) - PANEL - PLOT_PAD
    left, right = st.columns([1.6, 1], gap="small")
    with left:
        with K.panel("state", "What followed this state",
                     context=f"{st_name(st_now) if st_now >= 0 else 'no state yet'} · the next {H} bars, in σ",
                     help=f"A state is the trend and where the close stands against its landing band. The bars show how the next {H} bars went after every past bar in today's "
                          "state, and after every bar, from the next open, in standard moves (σ). The dotted lines are the two averages. Across 151 instruments "
                          "no state had a reliable edge: read a difference here as this chart's history, not a forecast."):
            fig = go.Figure()
            xc, p_all, _, rng = _bins(allv, -6, 6, 0.5)
            p_this = _bins(this, -6, 6, 0.5)[1] if len(this) else None
            tips = [f"{_edge(lo)} to {_edge(hi)}σ<br>" + (f"This state {pt:.1%} · " if p_this is not None else "") + f"Every state {pa:.1%}"
                    for (lo, hi), pa, pt in zip(rng, p_all, p_this if p_this is not None else p_all)]
            fig.add_trace(go.Bar(x=xc, y=p_all, width=0.5, name=f"Every state · {len(allv):,}", marker=dict(color="rgba(176,185,198,0.35)", line=dict(width=0)),
                                 customdata=tips, hovertemplate="%{customdata}<extra></extra>"))
            if p_this is not None:
                fig.add_trace(go.Bar(x=xc, y=p_this, width=0.5, name=f"This state · {len(this):,}", marker=dict(color="rgba(157,189,249,0.65)", line=dict(width=0)),
                                     customdata=tips, hovertemplate="%{customdata}<extra></extra>"))
                fig.add_vline(x=float(np.mean(this)), line=dict(color="rgba(157,189,249,0.9)", width=1, dash="dot"))
            if len(allv):
                fig.add_vline(x=float(np.mean(allv)), line=dict(color=tok["axis"], width=1, dash="dot"))
            fig.update_layout(**dict(_fig(tok, hist_h), barmode="overlay", hovermode="closest"))
            fig.update_xaxes(gridcolor=tok["grid"], title=dict(text=f"next {H} bars, σ", font=dict(size=12)))
            fig.update_yaxes(gridcolor=tok["grid"], tickformat=".0%")
            _chart(fig)
    with right:
        verdict = _verdict(s, t)
        stat = lambda f, v: "—" if len(v) == 0 else f(v)
        rows = [{"": "Samples", "This state": f"{len(this):,}", "Every state": f"{len(allv):,}"},
                {"": "Independent", "This state": fmt(s["lNe"][t], "#"), "Every state": "—"},
                {"": "Mean (σ)", "This state": stat(lambda v: _sg(np.mean(v)), this), "Every state": stat(lambda v: _sg(np.mean(v)), allv)},
                {"": "Median (σ)", "This state": stat(lambda v: _sg(np.median(v)), this), "Every state": stat(lambda v: _sg(np.median(v)), allv)},
                {"": "Ended higher", "This state": stat(lambda v: f"{100 * np.mean(v > 0):.0f}%", this), "Every state": stat(lambda v: f"{100 * np.mean(v > 0):.0f}%", allv)},
                {"": "Spread (σ)", "This state": stat(lambda v: f"{np.std(v):.2f}", this), "Every state": stat(lambda v: f"{np.std(v):.2f}", allv)},
                {"": "Verdict", "This state": verdict, "Every state": "—"}]
        with K.panel("statestats", "This state against every state", context=f"the next {H} bars, in σ",
                     help=f"Independent: samples at least {H} bars apart. A state is proven when its average, after a small sample is pulled toward the usual outcome, "
                          "still differs from it by 2 standard errors or more."):
            K.table(pd.DataFrame(rows), align_left=("",))
    _reach(e, df, decimals, hs, ends, float(ups[1]), key)


@st.fragment
def _reach(e: dict, df: pd.DataFrame, decimals: int, hs: list, ends: list, start: float, key: str) -> None:
    """The question a trader brings: will it get to this price, and by when? Answered by this chart's own record."""
    c = float(df.close.iloc[-1])
    with K.panel("reach", "Reach a price", context="how often this chart covered that distance in that time",
                 help="The distance is measured in units of risk, so a calm month and a wild one are asked the same question. Touched: a high or low got there. Separate "
                      "stretches: how many such spans the record holds end to end. Checked on eight daily charts with only the history before each day: over 10 "
                      "bars, what was given 27% happened 28% of the time, and what was given 56%, 55%. The chart's own rise or fall is in these figures."):
        with st.container(key="reachin"):
            step = 10.0 ** (math.floor(math.log10(c)) - 2) if c > 0 else 1.0
            price = st.number_input("Price", min_value=0.0, value=round(start / step) * step if step else start, step=step, format=f"%.{decimals}f", key=f"reach_{key}",
                                    help="Any price, above or below the last close. It opens near the top of the second range.")
        if not price or price == c:
            K.note("Type a price above or below the last close.")
            return
        rows = []
        for h, end in zip(hs, ends):
            r = EV.reach(e, df, float(price), h)
            p = lambda x: "—" if _na(x) else "under 1%" if x < 0.01 else "over 99%" if x > 0.99 else f"{100 * x:.0f}%"
            rows.append({"Within": f"{h} bars", "Ends": end, "Touched": p(r["touched"]), f"Closed {'above' if price > c else 'below'} at the end": p(r["beyond"]),
                         "Separate stretches": f"{r['n']:,}" if r["n"] else "—"})
        K.table(pd.DataFrame(rows), align_left=("Within", "Ends"))
        K.note(f"{_px(price, decimals)} is {_pct_abs(price / c - 1)} {'above' if price > c else 'below'} the last close, {_px(c, decimals)}.")


# ═══ AUDIT ══════════════════════════════════════════════════════════════════
def _skill(x) -> str:
    """How much better (lower) the cone's interval score is than the plain range's."""
    return "—" if _na(x) else f"{_unsigned_zero(f'{100 * abs(x):.1f}')}% {'better' if x > 0 else 'worse'}" if abs(x) >= 0.0005 else "level"


def _skill_tone(x):
    return None if _na(x) or abs(x) < 0.02 else "var(--long)" if x > 0 else "var(--caution)"


def _growth_ticks(v: np.ndarray) -> dict:
    """Ticks for a growth-of-1 axis on a log scale: 0.5×, 1×, 2×, 5×; finer ones where the chart covers little ground."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v) & (v > 0)]
    lo, hi = (float(v.min()), float(v.max())) if len(v) else (1.0, 1.0)
    out = [1.0]
    for steps in ((1, 2, 5), (1, 1.5, 2, 3, 5, 7), tuple(1 + k / 10 for k in range(90)), tuple(1 + k / 50 for k in range(450))):
        out = sorted({round(m * 10.0 ** p, 6) for p in range(-4, 7) for m in steps if lo <= m * 10.0 ** p <= hi})
        if len(out) >= 3:
            break
    out = out[::max(1, math.ceil(len(out) / 6))] or [1.0]
    return dict(tickvals=out, ticktext=[f"{x:g}×" for x in out])


def audit(e: dict, df: pd.DataFrame, tok: dict, *, intraday: bool = False) -> None:
    _TOK.clear(); _TOK.update(tok)
    s, L, inp = e["series"], e["last"], e["inputs"]
    nF = L["nF"]
    H, hs = inp.H, [L["h0"], inp.H, L["h2"], L["h3"]]
    off = lambda v, tgt: "warning" if EV.off_target(v, tgt, nF, H) else "neutral"
    sk = [EV.cone_skill(e, df.close.to_numpy(float), i, h) for i, h in enumerate(hs)]
    rec = EV.dial_record(e)
    sig_t = "" if rec is None else "a real difference" if abs(rec["t"]) >= 2 else "within chance"
    cr = s["covRecent"][-1]
    ls = L["nMS"] / nF if nF else float("nan")
    rs = L["nMR"] / nF if nF else float("nan")
    K.kpi_strip([
        dict(label="Cone held", value=f_pct(L["cov"], "#.0"), tone=off(L["cov"], inp.cover / 100),
             subtext=f"target {fmt(inp.cover, '#')}% · last 250 {f_pct(cr, '#.0')}" + (" · off" if EV.off_target(cr, inp.cover / 100, 250, H) else ""),
             tooltip="Near its target by design: the script widens a band after a miss and narrows it after a hit. It shows the cone keeps its promise, not that "
                     "it is a clever one; the card beside asks that. The last 250 are the newest 250 forecasts."),
        dict(label=f"Cone against plain · {H} bars", value=_skill(sk[1]["skill"]),
             tone="neutral" if _na(sk[1]["skill"]) or abs(sk[1]["skill"]) < 0.02 else "success" if sk[1]["skill"] > 0 else "warning",
             subtext=f"over {sk[1]['n']:,} forecasts" if sk[1]["n"] else "needs a longer history",
             tooltip=f"A score that charges a range for its width and for every miss, against a plain range: the one that held the same share of this chart's last {EV.PLAIN:,} moves."),
        dict(label="Stops touched · long / short", value=f"{f_pct(ls, '#')} / {f_pct(rs, '#')}",
             tone="warning" if "warning" in (off(ls, inp.stop / 100), off(rs, inp.stop / 100)) else "neutral", subtext=f"target {fmt(inp.stop, '#')}% each",
             tooltip=f"How often price traded at the script's long and short stops within {H} bars. Amber when either is off its target by more than chance."),
        dict(label="Sharpe · exposure", value=fmt(L["shF"], "0.00"), subtext=f"buy and hold {fmt(L['shH'], '0.00')}" + (f" · {sig_t}" if sig_t else ""),
             tone="success" if rec and rec["t"] >= 2 else "danger" if rec and rec["t"] <= -2 else "neutral",
             tooltip="Return over risk for following the exposure, no interest deducted. Coloured only when the difference is at least two standard errors."),
        dict(label="Max drawdown", value=f_pct(L["ddF"], "#.0"),
             subtext=f"the same average size {f_pct(rec['same']['dd'], '#.0')} · in full {f_pct(L['ddH'], '#.0')}" if rec else f"buy and hold {f_pct(L['ddH'], '#.0')}",
             tone="neutral",
             tooltip="The worst fall from a high, following the exposure. A smaller holding always falls less, so the fair rival is the same average size held all the time."),
    ], key="kpi-audit", max_cols=5)

    if intraday:
        K.box("The exposure was made for daily and weekly bars; on hourly bars it lost to buy and hold in the script's own tests.")
    pct = lambda x: "—" if _na(x) else f"{100 * x:.1f}%"

    def flagged(rows: list[dict], n_key: str, targets: dict, h=None) -> list[dict]:
        """Rates as text, a star on one off its target by more than chance: a share of 90 overlapping forecasts is a share of nine."""
        return [{k: (pct(v) + (" *" if EV.off_target(v, targets[k], r[n_key], h or r["_h"]) else "") if k in targets else f"{v:,}" if k == n_key else v)
                 for k, v in r.items() if k != "_h"} for r in rows]
    star = lambda x: "var(--caution)" if str(x).endswith("*") else None
    CT, ST = inp.cover / 100, inp.stop / 100
    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("cal-h", "By horizon", context=f"every forecast that has ended · target {fmt(inp.cover, '#')}% inside, {fmt((100 - inp.cover) / 2, '#')}% each side",
                     help=("How often each horizon's cone held on this chart, and which side it missed on; then its score, for width and misses together, against a plain "
                           f"range that held the same share of the last {EV.PLAIN:,} moves of that length. Starred: more than 3 points off its target, and more than chance.")):
            rows = []
            for i, h in enumerate([L["h0"], inp.H, L["h2"], L["h3"]]):
                ok = s[f"ok{i}"].astype(bool)
                n = int(ok.sum())
                up = float(s[f"mU{i}"][ok].mean()) if n else float("nan")
                dn = float(s[f"mD{i}"][ok].mean()) if n else float("nan")
                rows.append({"_h": h, "Horizon": f"{h} bars", "Forecasts": n, "Inside": 1 - up - dn if n else float("nan"), "Above": pct(up), "Below": pct(dn),
                             "Against plain": sk[i]["skill"]})
            K.table(pd.DataFrame(flagged(rows, "Forecasts", {"Inside": CT})), align_left=("Horizon",), fmt={"Against plain": _skill},
                    tone={"Inside": star, "Against plain": _skill_tone}, height=_table_h(6))          # meets the six-row table beside it
    with right:
        with K.panel("cal-s", "By risk regime and trend", context="the state each forecast was made in",
                     help="The cone and the stops learn their widths per risk regime and per trend state, so each row should sit near its "
                          "target. Starred: more than 3 points off, and more than chance."):
            reg = pd.Series(s["reg"]).shift(inp.H).to_numpy()
            trs = pd.Series(np.where(np.isnan(s["T"]), np.nan, s["trRaw"])).shift(inp.H).to_numpy()
            ok = s["settled"].astype(bool)
            inside = ~(s["mU"] | s["mD"])
            by = []
            for name, key, vals in (("Risk", reg, ("calm", "normal", "stressed")), ("Trend", trs, ("down", "flat", "up"))):
                for g, lab in enumerate(vals):
                    m = ok & (key == g)
                    n = int(m.sum())
                    by.append({"By": name, "State": lab, "Forecasts": n, "Cone held": float(inside[m].mean()) if n else float("nan"),
                               "Long stop": float(s["mS"][m].mean()) if n else float("nan"),
                               "Short stop": float(s["mR"][m].mean()) if n else float("nan")})
            T3 = {"Cone held": CT, "Long stop": ST, "Short stop": ST}
            K.table(pd.DataFrame(flagged(by, "Forecasts", T3, H)), align_left=("By", "State"), tone={k_: star for k_ in T3})
    x = s["x1"][s["settled"].astype(bool)]
    x = x[~np.isnan(x)]
    left, right = st.columns(2, gap="small")
    with left:
        with K.panel("cal-x", "Surprises, in band widths",
                     context=f"above +1: {f_pct(float((x > 1).mean()) if len(x) else float('nan'), '#.0')} · below −1: "
                             f"{f_pct(float((x < -1).mean()) if len(x) else float('nan'), '#.0')} · target {fmt((100 - inp.cover) / 2, '#')}% each",
                     help=f"A surprise is the move over {inp.H} bars against the range forecast for it. Beyond ±1 the close landed outside the range, a miss. Bunched near 0, "
                          "the forecasts were too wide; piled past ±1, too narrow. The end bars hold everything beyond ±3."):
            xc, share, cnt, rng = _bins(np.clip(x, -3, 3), -3, 3, 0.125)
            lab = lambda lo, hi: (f"below {_edge(hi)}" if lo <= -3 else f"above {_edge(lo)}" if hi >= 3 else f"{_edge(lo)} to {_edge(hi)}")
            fig = go.Figure(go.Bar(x=xc, y=share, width=0.125, marker=dict(color="rgba(176,185,198,0.45)", line=dict(width=0)),
                                   customdata=[f"{lab(lo, hi)} band widths<br>{p_:.1%} of surprises · {k:,}" for (lo, hi), p_, k in zip(rng, share, cnt)],
                                   hovertemplate="%{customdata}<extra></extra>"))
            for v in (-1, 1):
                fig.add_vline(x=v, line=dict(color="rgba(240,199,102,0.9)", width=1, dash="dot"))
            fig.update_layout(**dict(_fig(tok, 300), hovermode="closest", showlegend=False))
            fig.update_xaxes(gridcolor=tok["grid"], tickvals=[-3, -2, -1, 0, 1, 2, 3])
            fig.update_yaxes(gridcolor=tok["grid"], tickformat=".0%", side="right")
            _chart(fig)
    with right:
        with K.panel("proof-chart", "Exposure against buy and hold",
                     context=f"{_signed_pct(L['cagF'], 1)} a year against {_signed_pct(L['cagH'], 1)} · net of costs",
                     help=f"What 1 became over {L['nP']:,} bars, {fmt(L['yrs'], '0.0')} years, on a scale where equal heights are equal percentages. Each change of exposure is made "
                          f"one bar late and costs {_cost(inp.cost)} of what is traded. The exposure is beneath. Its job is a smaller fall, not a larger return."):
            idx = df.index[-len(s["eqF"]):]
            every = slice(None, None, -max(1, len(idx) // 1250))        # 20 years in 640 px: every 4th day draws the same line, counted from the last
            thin = lambda a: np.asarray(a)[every][::-1]      # noqa: E731
            idx = idx[every][::-1]
            # Dates and hover text go to Plotly as plain string arrays: it copies an array of 5,000 date objects one by one,
            # several times over, and that was half of this tab's cost.
            at = idx.strftime("%Y-%m-%d %H:%M" if intraday else "%Y-%m-%d").to_numpy(dtype=str)
            grew = lambda arr: np.array([f"{v:,.2f}× ({_signed_pct(v - 1, 0)})" for v in arr])      # noqa: E731
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.72, 0.28], vertical_spacing=0.06)
            lh, lf = thin(s["eqH"]).round(4), thin(s["eqF"]).round(4)
            fig.add_trace(go.Scatter(x=at, y=lh, name="Buy and hold", line=dict(color=tok["axis"], width=1),
                                     customdata=grew(lh), hovertemplate="%{customdata}"), 1, 1)
            fig.add_trace(go.Scatter(x=at, y=lf, name="Following exposure", line=dict(color=tok["ink"], width=1.5),
                                     customdata=grew(lf), hovertemplate="%{customdata}"), 1, 1)
            fig.add_trace(go.Scatter(x=at, y=thin(100 * s["E"]).round(1), name="Exposure", line=dict(color="rgba(157,189,249,0.85)", width=1, shape="hv"),
                                     fill="tozeroy", fillcolor="rgba(157,189,249,0.10)", hovertemplate="%{y:.0f}%"), 2, 1)
            fig.update_layout(**_fig(tok, 300))
            fig.update_xaxes(gridcolor=tok["grid"], zeroline=False, hoverformat=_date_fmt(_is_intraday(idx)))
            fig.update_yaxes(gridcolor=tok["grid"], zeroline=False, side="right", type="log", **_growth_ticks(np.r_[lh, lf]), row=1, col=1)
            fig.update_yaxes(gridcolor=tok["grid"], zeroline=False, side="right", range=[0, 105], tickvals=[0, 50, 100], ticksuffix="%", row=2, col=1)
            _chart(fig)
    periods = EV.by_period(e)
    if periods and rec:
        left, right = st.columns(2, gap="small")
        with left:
            with K.panel("cal-p", "By period", context="the same record in five equal stretches of this chart",
                         help="An average can hide a bad stretch. Starred: more than 3 points off its target, and more than chance."):
                d_ = lambda i: df.index[-e["n"]:][i].strftime("%b %Y" if not intraday else "%d %b %Y")
                K.table(pd.DataFrame(flagged([{"Period": f"{d_(p['a'])} – {d_(p['b'])}", "Forecasts": p["n"], "Cone held": p["held"], "Long stop": p["long"],
                                               "Short stop": p["short"]} for p in periods], "Forecasts", T3, H)),
                        align_left=("Period",), tone={k_: star for k_ in T3})
        with right:
            with K.panel("dialrec", "What the exposure adds", context="one bar late, net of costs",
                         help="Following the exposure, against holding its average size all the time, and against holding in full. A smaller holding moves less both ways, so "
                              "what the timing adds is the difference between the first two rows."):
                K.table(pd.DataFrame([{"Held": nm, "A year": _signed_pct(r["cagr"], 1), "Volatility": f_pct(r["vol"], "#.0"), "Sharpe": fmt(r["sharpe"], "0.00"),
                                       "Worst fall": f_pct(r["dd"], "#.0")} for nm, r in (
                    ("Following exposure", rec["dial"]), (f"A constant {f_pct(rec['avg'], '#')}", rec["same"]), ("In full", rec["hold"]))]),
                        align_left=("Held",), height=_table_h(5))
    _ledger(e)


def _ledger(e: dict) -> None:
    L, inp = e["last"], e["inputs"]
    gN, gM, gQ, H_ = L["gN"], L["gM"], L["gQ"], inp.H
    cur = int(e["series"]["st"][-1])
    rows = []
    for r in e["ledger"]:
        ne, mu = r["n_eff"], r["mean"]
        z = edge = post = float("nan")
        if ne >= 5 and gN > 30 * H_ and gN > 1:
            se2 = gQ / (gN - 1) / ne
            shr = inp.tau ** 2 / (inp.tau ** 2 + se2)
            edge = mu - gM
            post = shr * edge
            z = edge * math.sqrt(shr / se2)
        verdict = "too few to judge" if _na(z) else "proven positive" if z >= 2 else "proven negative" if z <= -2 else "unproven"
        rows.append({"Trend": r["trend"], "Close": r["close"], "Seen": f"{r['n']:,}", "Independent": ne,
                     f"Next {H_} bars (σ)": mu, "Against usual (σ)": edge, "Edge believed (σ)": post, "Standard errors": z, "Verdict": verdict})
    df = pd.DataFrame(rows)
    with K.panel("ledger", "Ledger", context=f"nine states · scored {H_} bars later from the next open · usual {fmt(gM, '+0.00;-0.00')}σ over {gN:,} samples",
                 meta=f"believable edge {inp.tau:g}σ",
                 help=f"Each row is a state: the trend, and where the close stood against its landing band. The marked row is the state now. Samples are independent when at least "
                      f"{H_} bars apart. The edge believed is the difference from usual after a small sample is pulled toward none, by the Believable edge in Settings. "
                      "A state is proven at 2 standard errors or more. Without that pull, about one chart in three would show one of the nine there by luck."):
        num = lambda x: _sg(x)
        vtone = lambda v: "var(--long)" if v == "proven positive" else "var(--short)" if v == "proven negative" else None
        K.table(df, fmt={c: num for c in df.columns if "σ" in c or c == "Standard errors"}, tone={"Verdict": vtone},
                mark=cur if cur >= 0 else None, align_left=("Trend", "Close", "Verdict"))


# ═══ SIGNALS ════════════════════════════════════════════════════════════════
def events(e: dict, df: pd.DataFrame, intraday: bool, decimals: int, *, forming: bool = False, nse_daily: bool = False) -> None:
    """What fired lately, whether anything ever followed it here, and the log. forming: the last bar is not finished; its
    conditions can still come and go, so it is left out."""
    idx = df.index[-e["n"]:]
    close = df.close.to_numpy(float)[-e["n"]:]
    s, H = e["series"], e["inputs"].H
    end = e["n"] - 1 - int(forming)
    names = list(e["alerts"])
    recs = EV.after_signals(e, end)
    ago = lambda i: "last bar" if i == end else f"{end - i:,} {'bar' if end - i == 1 else 'bars'} ago"
    rows = [{"Signal": r["name"], "Last fired": "—" if r["last"] is None else f"{_stamp(idx[r['last']], intraday)} · {ago(r['last'])}",
             "Fired": f"{r['fired']:,}", "Separate": f"{r['independent']:,}", "Ended higher": "—" if _na(r["higher"]) else f"{100 * r['higher']:.0f}%",
             "Against usual (σ)": _sg(r["edge"]), "Verdict": r["verdict"], "What it is": ALERT_TEXT[r["name"]]}
            for r in sorted(recs, key=lambda r: -1 if r["last"] is None else r["last"], reverse=True)]
    loud = sum(r["verdict"] == "stands out" for r in recs)
    with K.panel("sigsum", "After each signal", context=f"latest first · the next {H} bars on this chart, against every bar's",
                 meta=f"{loud} of {len(recs)} stand{'s' if loud == 1 else ''} out",
                 help=f"None of these is a trade signal. For each: how often it fired, how many of those were at least {H} bars apart (separate), how often the close was higher "
                      f"{H} bars later than the next open, and the average move against the usual one, in standard moves (σ). It stands out only at {EV.LOUD} standard errors: with twelve signals, "
                      "two charts in five would show something by luck at the usual two."
                      + (" Across NSE stocks the pull-back in a strong trend was followed by about 1% over the market in the next month: context, not a trade."
                         if nse_daily else "")):
        K.table(pd.DataFrame(rows), align_left=("Signal", "Last fired", "Verdict", "What it is"),
                tone={"Verdict": lambda v: "var(--caution)" if v == "stands out" else None})

    def detail(name: str, i: int) -> str:
        """The figure behind one event, on its bar."""
        if name == "Exposure · changed":
            return f"{f_pct(s['E'][i - 1], '#')} to {f_pct(s['E'][i], '#')}"
        if name.startswith("Landing band"):
            up = name.endswith("above")
            return f"band {_px(s['upper' if up else 'lower'][i - H], decimals)}" if i >= H else ""
        if name.startswith("Stretch ladder"):
            return f"{int(s['ladUp' if name.endswith('above') else 'ladDn'][i])} of 4"
        if name.startswith("Midline"):
            return f"midline {_px(s['midL'][i], decimals)}"
        if name == "Risk · rising":
            return f"{_signed_pct(math.exp(s['rMom'][i]) - 1, 0)} in {H} bars"
        if name == "Risk · stressed":
            return f"rank {s['prk'][i]:.0f} of 100"
        if name.startswith("Trend"):
            return f"trend {_sg(s['T'][i], '.1f')}σ"
        return st_name(int(s["st"][i]))
    ev = [(i, CATEGORY[name.split(" · ")[0]], name) for name in names for i in np.flatnonzero(np.asarray(e["alerts"][name], dtype=bool)[:end + 1])]
    counts = {c: sum(1 for x in ev if x[1] == c) for c in dict.fromkeys(CATEGORY.values())}
    opts = [c for c in counts if counts[c]]
    default = [c for c in opts if c not in ("Misses", "Midline")] or opts
    with K.panel("events", "Log", context="as each fired, on finished bars" + (" · the bar now forming is left out" if forming else ""), meta=f"{len(ev):,} in all",
                 help=f"Misses and midline crosses are frequent by design, so they start hidden. The latest 200 of the kinds shown are listed. Next {H} bars: from that bar's "
                      "close, where the table above counts from the next open."):
        with st.container(key="eventfilter"):
            pick = st.pills("Show", opts, selection_mode="multi", default=default, key="ev_pick", label_visibility="collapsed",
                            format_func=lambda c: f"{c} · {counts[c]:,}")
        keep = sorted((x for x in ev if x[1] in (pick or [])), key=lambda x: x[0], reverse=True)
        rows = [{"Time": _stamp(idx[i], intraday), "Signal": name, "Close": _px(close[i], decimals), "On that bar": detail(name, i),
                 f"Next {H} bars": _signed_pct(close[i + H] / close[i] - 1) if i + H <= end else "not yet"} for i, _, name in keep[:200]]
        if rows:
            K.table(pd.DataFrame(rows), align_left=("Time", "Signal", "On that bar"),
                    tone={f"Next {H} bars": lambda x: "var(--long)" if x.startswith("+") else "var(--short)" if x.startswith("−") else None})
        else:
            K.note("Choose a kind above to list its events.")


# ── Overview: what the instrument is, how it has done, where it stands on the usual studies ────────────────────────
def _big(x: float | None, currency: str = "") -> str:
    if _na(x):
        return "—"
    a = abs(x)
    s = "−" if x < 0 else ""                      # a loss in a chart's hover is signed as in the tables
    if currency == "INR" and a >= 1e7:            # Indian figures in crore, as Indian sites print them
        return s + (f"{a / 1e7:,.0f} Cr" if a >= 1e9 else f"{a / 1e7:,.2f} Cr")
    for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= div:
            return s + f"{a / div:,.2f}{suf}"
    return (s if round(a) else "") + f"{a:,.0f}"          # a figure that rounds to 0 carries no sign


NO_PERCENT = ("{} is a difference that stays near zero or goes below it. The script reads moves in percent, which say nothing of such a price, so there is no reading. "
              "The candles, indicators, drawings, compare and alerts work as on any chart.")


def parts(rows: list[dict], whole: tuple | None, decimals: int, name_of, dec_of) -> None:
    """The symbols of a formula, and what each did to it today (engine/data.py, formula_parts)."""
    with K.panel("parts", "Symbols in it", context="since the previous close", help="Moves it by: the formula's change had only this symbol moved. In a sum they add up to "
                 "the whole change; in a ratio nearly so."):
        if not rows:
            K.note("One of its symbols has no quote just now.")
            return
        out = [{"Symbol": name_of(r["t"]), "Last": _px(r["last"], dec_of(r["t"])), "1D": _signed_pct(r["pct"] / 100), "Moves it by": _sg(r["moves"], f",.{decimals}f")} for r in rows]
        if whole:
            out.append({"Symbol": "The formula", "Last": _px(whole[0], decimals), "1D": _signed_pct(whole[2] / 100), "Moves it by": _sg(whole[1], f",.{decimals}f")})
        K.table(pd.DataFrame(out), align_left=("Symbol",))


def reading(e: dict, df: pd.DataFrame, name: str, decimals: int, *, tf: str, sec: int) -> None:
    """The script's reading of the last bar in plain sentences, one question each, first on the first tab. Every number is the Forecast's, the
    Plan's or the Audit's own; this says them, it does not add to them."""
    s, inp, t = e["series"], e["inputs"], e["n"] - 1
    sig, c, H = s["sig"][t], float(df.close.iloc[-1]), inp.H
    ctx = f"Anumaan on {e['n']:,} {say.bars(tf)}"
    with K.panel("reading", "Reading", context=ctx, help="What the script reads on the last bar, in words. The Forecast tab has the ranges, the Plan the "
                 "stops and sizes, and the Audit how often each has been right on this chart. A description, not advice."):
        if e.get("zero"):
            K.note(NO_PERCENT.format(name))
            return
        if _na(sig):
            K.note(f"Not yet: the script needs {_need()} to read risk, and this chart has {e['n']:,}.")
            return
        W, b = words(e, t), lambda x: f"<b>{_html.escape(str(x))}</b>"      # noqa: E731
        out = []
        if W["trWord"] != "warming":
            out.append(("Now", f"The trend is {b(W['trWord'])}" + (f" and risk is {b(W['regTxt'])}" if W["regTxt"] != "warming" else "")
                        + (f", {W['rmWord']}" if W["rmWord"] in ("rising", "falling") else "") + "."))
        if s["ladOk"][t]:
            up, dn = int(s["ladUp"][t]), int(s["ladDn"][t])
            many = {1: "one", 2: "two", 3: "three", 4: "all"}
            out.append(("Against its forecast", "Where it was expected to be: inside all four forecast ranges." if not up and not dn else
                        " and ".join(f"{b(w)} {many[k]}" for w, k in (("Above", up), ("below" if up else "Below", dn)) if k)
                        + " of its four forecast ranges."))
        lo, hi = c * math.exp(-s["qD1"][t] * sig * math.sqrt(H)), c * math.exp(s["qU1"][t] * sig * math.sqrt(H))
        ok = s["ok1"].astype(bool)
        held = 1 - float(s["mU1"][ok].mean() + s["mD1"][ok].mean()) if ok.any() else float("nan")
        end = EV.horizon_end(df.index, H, tf, sec)
        out.append((f"Next {H} bars", f"{b(_px(lo, decimals))} to {b(_px(hi, decimals))} " + (f"in {end}" if end.endswith(("sessions", "session")) else f"by {end}")
                    + ("." if _na(held) else f". Ranges like this held {100 * held:.0f}% of the time here; the aim is {fmt(inp.cover, '#')}%.")))
        out.append(("Which way", {
            "proven positive": f"{b('Up')} more than usual: what followed bars like this one beat this chart's average by more than chance.",
            "proven negative": f"{b('Down')} against its usual: what followed bars like this one trailed this chart's average by more than chance.",
            "unproven": f"{b('Unproven')}. What followed bars like this one is within chance of what follows any bar.",
        }.get(_verdict(s, t), f"{b('Too early to say')}: this chart has had too few bars like this one.")))
        exp_ = s["E"][t]
        if tf in ("D", "W") and not _na(exp_):
            out.append(("How much", f"{b(f'{100 * exp_:.0f}%')} of a full position is what the script would hold at this risk"
                        + ("." if inp.mode == "Risk only" else " and trend.")))
        st.markdown('<div class="t-reading">' + "".join(f'<div><span class="rk">{_html.escape(k)}</span><p>{v}</p></div>' for k, v in out) + "</div>",
                    unsafe_allow_html=True)


def overview(daily: pd.DataFrame, df: pd.DataFrame, fund: dict, fund_state: str, decimals: int, currency: str, intraday: bool,
             interval: str, points: bool = False) -> None:
    """Performance over the usual windows (from daily bars), Yahoo's key statistics and profile where it has them, and
    where the price stands against the common moving averages and oscillators on this chart's bars. points: a difference near zero, whose
    changes are given in price."""
    c = daily["close"].astype(float).dropna()
    last = float(c.iloc[-1])
    back = functools.partial(window, c, points=points)
    perf = [("1W", back(days=7)), ("1M", back(months=1)), ("3M", back(months=3)), ("6M", back(months=6)), ("YTD", back(ytd=True)),
            ("1Y", back(years=1)), ("3Y", back(years=3)), ("5Y", back(years=5))]
    K.kpi_strip([dict(label=k, value="—" if v is None else _sg(v, f",.{decimals}f") if points else _signed_pct(v),
                      tone="neutral" if v is None else "success" if v > 0 else "danger" if v < 0 else "neutral",
                      subtext="" if v is None else f"from {_px(last - v, decimals)}" if points else "" if last <= 0 or v <= -1 else f"from {last / (1 + v):,.{decimals}f}",
                      tooltip="The change in price from the last close on or before that date. Dividends are not counted.")
                 for k, v in perf], key="kpi-overview", max_cols=8)

    # an index, a future, a currency or a coin has no statistics: its technicals take the whole width instead of facing an empty panel
    company = fund_state != "none"
    left, right = st.columns(2, gap="small")
    with left if company else contextlib.nullcontext():
        if company:
            with K.panel("keystats", "Key statistics", context=" · ".join(x for x in ("Yahoo Finance · delayed", {"GBp": "GBP"}.get(fund.get("currency") or currency, fund.get("currency") or currency)) if x),
                         help="Valuation, income and ownership as Yahoo reports them. Indices, futures, currencies and coins have none."):
                if fund:
                    cur = fund.get("currency") or currency                   # price, market cap, EV: the trading currency
                    fcur = fund.get("financialCurrency") or cur              # statements: the currency the company reports in
                    fin = lambda x: _big(x, fcur) + ("" if _na(x) or fcur == cur else f" {fcur}")
                    pct = lambda x: "—" if _na(x) else f"{100 * x:.2f}%"
                    # Yahoo's dividendYield is in percent (0.47 is 0.47%), the figure its own page shows; its trailing
                    # annual yield is a fraction (0.0047), counts special dividends and is 0 for some listings, so it only
                    # stands in. Guessing the unit from the size of the number read RELIANCE's 0.47% as 47%.
                    tdy, dy = fund.get("trailingAnnualDividendYield"), fund.get("dividendYield")
                    dy_txt = f"{dy:.2f}%" if not _na(dy) else f"{100 * tdy:.2f}%" if not _na(tdy) and tdy > 0 else "—"
                    rows = [("Market cap", _big(fund.get("marketCap"), cur)), ("Enterprise value", _big(fund.get("enterpriseValue"), cur)),
                            ("P/E (TTM)", _sg(fund.get("trailingPE")).lstrip("+") if fund.get("trailingPE") else "—"),
                            ("Forward P/E", f"{fund['forwardPE']:.2f}" if fund.get("forwardPE") else "—"),
                            ("Price / book", f"{fund['priceToBook']:.2f}" if fund.get("priceToBook") else "—"),
                            ("EPS (TTM)", f"{fund['trailingEps']:,.2f}" if fund.get("trailingEps") is not None else "—"),
                            ("Dividend yield", dy_txt),
                            ("Beta · Yahoo, 5Y monthly", f"{fund['beta']:.2f}" if fund.get("beta") is not None else "—"),
                            ("Revenue (TTM)", fin(fund.get("totalRevenue"))), ("Profit margin", pct(fund.get("profitMargins"))),
                            ("Return on equity", pct(fund.get("returnOnEquity"))), ("Revenue growth · quarter on year", pct(fund.get("revenueGrowth"))),
                            ("Debt / equity", f"{fund['debtToEquity'] / 100:.2f}" if fund.get("debtToEquity") is not None else "—"),
                            ("Held by institutions", pct(fund.get("heldPercentInstitutions"))),
                            ("Average volume", _big(fund.get("averageVolume"))),
                            ("Shares outstanding", _big(fund.get("sharesOutstanding")))]
                    if fund.get("quoteType") in ("ETF", "MUTUALFUND"):
                        rows = [("Fund family", fund.get("fundFamily") or "—"), ("Category", fund.get("category") or "—"),
                                ("Total assets", _big(fund.get("totalAssets"), cur)),
                                ("Expense ratio", f"{fund['netExpenseRatio']:.2f}%" if fund.get("netExpenseRatio") else "—"),
                                ("Yield", pct(fund.get("yield"))), ("Beta", f"{fund['beta']:.2f}" if fund.get("beta") is not None else "—"),
                                ("Average volume", _big(fund.get("averageVolume")))]
                    K.kv_list([r for r in rows if r[1] != "—"] or [("Statistics", "none reported")])
                    if fund_state == "failed":
                        K.note("Yahoo turned the full statistics away just now (it rations them); these few come with the quote. Refresh in a minute for the rest.")
                else:
                    K.note({"none": "An index, a future, a currency or a coin has no company statistics.",
                            "failed": "Yahoo did not answer for statistics just now (it limits how often they are asked for). Refresh in a minute."}
                           .get(fund_state, "Yahoo reports no statistics for this one."))
    with contextlib.nullcontext():
        o, h, l, cc = (df[k].astype(float).to_numpy() for k in ("open", "high", "low", "close"))
        px = cc[-1]
        s = pd.Series(cc)
        avg: dict = {}
        for kind, n in (("SMA", 10), ("SMA", 20), ("SMA", 50), ("SMA", 100), ("SMA", 200), ("EMA", 10), ("EMA", 20), ("EMA", 50),
                        ("EMA", 100), ("EMA", 200)):
            if len(s) < n:
                continue
            v = float(s.rolling(n).mean().iloc[-1]) if kind == "SMA" else float(s.ewm(span=n, adjust=False, min_periods=n).mean().iloc[-1])
            avg.setdefault(n, {})[kind] = v
        above, n_avg = sum(px > v for r in avg.values() for v in r.values()), sum(len(r) for r in avg.values())
        side = lambda v: f"{'above' if px > v else 'below'} · " + (_sg(px - v, f",.{decimals}f") if points else _signed_pct(px / v - 1))      # noqa: E731
        rows = [{"Bars": str(n), "SMA": _px(r["SMA"], decimals), "Price to SMA": side(r["SMA"]), "EMA": _px(r["EMA"], decimals),
                 "Price to EMA": side(r["EMA"])} for n, r in avg.items()]
        # oscillators, with Pine's seeds
        d = s.diff()
        rs = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = float(100 - 100 / (1 + rs.iloc[-1])) if len(s) > 15 else float("nan")
        hh, ll = pd.Series(h).rolling(14).max(), pd.Series(l).rolling(14).min()
        k_ = (100 * (s - ll) / (hh - ll)).rolling(1).mean()
        stoch = float(k_.iloc[-1]) if len(s) > 14 else float("nan")
        tp = (pd.Series(h) + pd.Series(l) + s) / 3
        w20 = tp.to_numpy(float)[-20:]                 # the last bar's reading is all that is shown
        md = float(np.abs(w20 - w20.mean()).mean()) if len(s) > 20 else 0.0
        cci = float((w20[-1] - w20.mean()) / (0.015 * md)) if md > 0 else float("nan")
        macd = s.ewm(span=12, adjust=False).mean() - s.ewm(span=26, adjust=False).mean()
        sig_ = macd.ewm(span=9, adjust=False).mean()
        mom = float(s.iloc[-1] - s.iloc[-11]) if len(s) > 11 else float("nan")
        # a chart too short for a study (a young listing, monthly bars) reads "—" there, not "nan" and a reading of nothing
        na_ = lambda x: x is None or not math.isfinite(x)
        osc = [("RSI 14", "—" if na_(rsi) else f"{rsi:.1f}", "—" if na_(rsi) else "overbought, 70 or more" if rsi >= 70 else "oversold, 30 or less" if rsi <= 30 else "between 30 and 70"),
               ("Stochastic %K 14", "—" if na_(stoch) else f"{stoch:.1f}",
                "—" if na_(stoch) else "overbought, 80 or more" if stoch >= 80 else "oversold, 20 or less" if stoch <= 20 else "between 20 and 80"),
               ("CCI 20", "—" if na_(cci) else _sg(cci, ".0f"), "—" if na_(cci) else "above +100" if cci > 100 else "below −100" if cci < -100 else "between ±100"),
               ("MACD 12 26", _sg(float(macd.iloc[-1]), f",.{min(decimals, 4)}f"), "above its signal" if macd.iloc[-1] > sig_.iloc[-1] else "below its signal"),
               ("Momentum 10", "—" if na_(mom) else _sg(mom, f",.{min(decimals, 4)}f"), "—" if na_(mom) else "rising" if mom > 0 else "falling")]
        tone_ = lambda x: "var(--long)" if str(x).startswith("above") else "var(--short)"      # noqa: E731
        avg_t = dict(align_left=("Bars", "Price to SMA", "Price to EMA"), tone={"Price to SMA": tone_, "Price to EMA": tone_})
        osc_df = pd.DataFrame([dict(Oscillator=a, Value=b, Reading=r) for a, b, r in osc])
        bars_ = f"on this chart's {say.bars(interval)}"
        help_ = ("Where the last close stands against ten common moving averages, and where five common oscillators read. "
                 "A description of the chart, not a forecast: Anumaan's own forecast is in the Forecast tab.")
        if company:
            with right, K.panel("technicals", "Technicals", context=f"{bars_} · price above {above} of {n_avg} averages", help=help_):
                K.table(pd.DataFrame(rows), **avg_t)
                K.table(osc_df, align_left=("Oscillator", "Reading"))
        else:
            with left, K.panel("technicals", "Moving averages", context=f"{bars_} · price above {above} of {n_avg}", help=help_):
                K.table(pd.DataFrame(rows), **avg_t)
            with right, K.panel("oscillators", "Oscillators", context=bars_, help=help_):
                K.table(osc_df, align_left=("Oscillator", "Reading"))
    if company and (fund.get("longBusinessSummary") or fund.get("sector")):       # beside the statistics, under the technicals
        with right, K.panel("profile", "Profile", context=" · ".join(x for x in (fund.get("sector"), fund.get("industry"), fund.get("country")) if x)):
            facts = []
            if fund.get("fullTimeEmployees"):
                facts.append(f"{fund['fullTimeEmployees']:,} employees")
            if fund.get("website"):
                facts.append(f'<a href="{_html.escape(fund["website"])}" target="_blank" rel="noopener">{_html.escape(fund["website"].split("//")[-1].rstrip("/"))}</a>')
            summary = fund.get("longBusinessSummary") or ""
            st.markdown(f'<div class="t-prose">{_html.escape(summary[:1400])}{"…" if len(summary) > 1400 else ""}'
                        + (f'<div class="t-facts">{" · ".join(facts)}</div>' if facts else "") + "</div>", unsafe_allow_html=True)
