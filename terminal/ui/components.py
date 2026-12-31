"""Anumaan terminal components: the design system's command bar, panel chrome, chips and metric cards (the markup
Tattva, Pragyam and Arthagati share, so theme.css styles them unchanged), plus the terminal's own blocks."""
from __future__ import annotations

import html as H
import re
from contextlib import contextmanager

import streamlit as st


def _x(text: str) -> str:
    """Escape for HTML, keeping Greek letters lowercase where a header is set in capitals (uppercase turns σ into Σ, a sum, and τ into T)."""
    return re.sub("[α-ω]", r'<span class="nc">\g<0></span>', H.escape(text))


def _glue(html: str) -> str:
    """Running text that breaks after a dot, never before it, and never inside a date, a "\u2265 1" or a rupee figure."""
    html = re.sub(r"(\u20b9[\d.,]+) (L|Cr)\b", "\\1\u00a0\\2", html)
    html = re.sub(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b(?: (\d{4}|\d{2})\b(?![.,:]\d))?",
                  lambda m: "\u00a0".join(g for g in m.groups() if g), html)
    html = re.sub(r"(?:(?<= )([A-Za-z]) )?([\u2265\u2264]) (?=[\d\u20b9])",
                  lambda m: (m[1] + "\u00a0" if m[1] else "") + m[2] + "\u00a0", html)
    html = re.sub(r"(?<=[ (])([tp]) (?=[+\u2212-]?\d)", "\\1\u00a0", html)
    return re.sub(r"([+\u2212-])\u20b9", "\\1\u2060\u20b9", html).replace(" \u00b7 ", "\u00a0\u00b7 ")


def _phrases(text: str) -> str:
    """A " · " list as phrases that wrap between items, never inside one, each keeping its dot at its end."""
    parts = str(text).split(" · ")
    return " ".join(f'<span class="phrase">{_x(p)}{"&nbsp;·" if i < len(parts) - 1 else ""}</span>' for i, p in enumerate(parts))


def chip(label: str, tone: str = "neutral") -> str:
    return f'<span class="chip chip-{H.escape(tone)}">{H.escape(label)}</span>'


_NOTE_OPEN = re.compile(r"\[open ([A-Z]+:[A-Z0-9&amp;;_-]+)\]")          # in a note: [open NSE:TCS], a symbol to press


def note_chip(items: list[tuple[str, str]] | None) -> str:
    """What the viewer should know of this chart's data, as one word in the header; a click or Enter opens the text (bridge/palette.js, note)."""
    if not items:
        return ""
    bad = [k for k, _ in items if k != "info"]
    n = len(items)
    word = f"{len(bad)} warning{'s' if len(bad) > 1 else ''}" if bad else f"{n} note{'s' if n > 1 else ''}"
    text = "".join(f'<div class="notice notice-{k}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
                   f'stroke-linecap="round" stroke-linejoin="round">{_NOTICE_ICON[k]}</svg><span>{_NOTE_OPEN.sub(r'<span class="an-open" role="button" tabindex="0" data-open="\1">Open \1</span>', H.escape(t))}</span></div>' for k, t in items)
    return (f'<span class="chip chip-{"warning" if bad else "info"} cb-note" role="button" tabindex="0" aria-haspopup="true" title="{H.escape(_NOTE_OPEN.sub("", items[0][1]).strip())}">{word}</span>'
            f'<div class="cb-note-text" role="note">{text}</div>')


def command_bar(*, name: str, description: str, price: float | None, change_pct: float | None, decimals: int,
                meta: list[tuple[str, str]], status: tuple[str, str] | None = None, ticker: str = "", notes: list | None = None) -> None:
    """Identity, then value, then trust - the design system's reading order. ticker: whose price it is, for the live line (bridge/live.js)."""
    quote = ""
    if price is not None:
        chg = change_pct or 0.0
        cls = "up" if chg > 0.005 else "down" if chg < -0.005 else "flat"
        arrow = "▲" if cls == "up" else "▼" if cls == "down" else "▬"
        quote = (f'<div class="cb-quote" data-t="{H.escape(ticker)}"><span class="px">{f"{price:,.{decimals}f}".replace("-", "−")}</span>'
                 f'<span class="chg {cls}">{arrow} {abs(chg):.2f}%</span></div>')
    slug = lambda k: "m-" + "".join(ch for ch in k.lower() if ch.isalnum())
    facts = "".join(f'<div class="cb-meta {slug(k)}"><span class="k">{H.escape(k)}</span><span class="v">{_phrases(v)}</span></div>'
                    for k, v in meta if v)
    brand = '<div class="cb-brand"><span class="mark">ANU<span class="accent-ink">MAAN</span></span><span class="sub">अनुमान</span></div>'
    state = f'<div class="cb-status">{note_chip(notes)}{chip(*status) if status else ""}</div>' if status or notes else ""
    # Two bands (theme.css): the head says what this is, its value and the market's state; the facts are a row of cells.
    st.markdown(
        f'<div class="command-bar"><div class="cb-in"><div class="cb-head">{brand}'
        f'<div class="cb-instrument"{f' title="{H.escape(name)}"' if len(name) > 60 else ""}><span class="eyebrow">{H.escape(description)}</span><span class="sym">{_phrases(name)}</span></div>'
        f'{quote}{state}</div>' + (f'<div class="cb-facts of{facts.count("cb-meta")}">{facts}</div>' if facts else "") + '</div></div>',
        unsafe_allow_html=True,
    )


_NOTICE_ICON = {
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    "warn": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    "error": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
}


def box(text: str, kind: str = "info", markup: bool = False) -> None:
    """One note in a box of its own: nothing the page says stands on the bare page. markup: the text is ours and holds tags."""
    st.markdown(f'<div class="notices"><div class="notice notice-{kind}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" '
                f'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_NOTICE_ICON[kind]}</svg>'
                f'<span>{text if markup else H.escape(text)}</span></div></div>', unsafe_allow_html=True)


def panel_header(title: str = "", *, context: str = "", meta: str = "", chip_: tuple[str, str] | None = None, help: str = "") -> None:
    if not (title or context or meta or chip_ or help):
        return
    left = (f'<span class="ph-title">{_x(title)}</span>' if title else "") + (
        f'<span class="ph-context">{_phrases(context)}</span>' if context else "")
    right = (f"<span>{H.escape(meta)}</span>" if meta else "") + (chip(*chip_) if chip_ else "") + (
        f'<span class="ph-help" tabindex="0" role="note" aria-label="{H.escape(help)}">'
        '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/>'
        '<path d="M12 16v-4M12 8h.01"/></svg>'
        f'<span class="ph-help-text">{H.escape(help)}</span></span>' if help else "")
    st.markdown(f'<div class="panel-hdr"><div class="ph-left">{left}</div><div class="ph-right{" on" if right else ""}">{right}</div></div>',
                unsafe_allow_html=True)


@contextmanager
def panel(key: str, title: str = "", *, context: str = "", meta: str = "", chip_: tuple[str, str] | None = None, footer: str = "",
          help: str = ""):
    """help: the panel's explanation, behind an (i) in its header - so a panel's height is its content's, not its prose's."""
    with st.container(key=f"panel-{key}"):
        panel_header(title, context=context, meta=meta, chip_=chip_, help=help)
        yield
        if footer:
            st.markdown(f'<div class="panel-foot">{footer}</div>', unsafe_allow_html=True)


def metric_card(label: str, value: str, subtext: str = "", tone: str = "neutral", tooltip: str = "") -> None:
    tip = (f'<div class="metric-tooltip" data-tooltip="{H.escape(tooltip)}"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" '
           f'stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
           f'<line x1="12" y1="17" x2="12.01" y2="17"/></svg><span class="metric-tooltip-text">{H.escape(tooltip)}</span></div>') if tooltip else ""
    sub = f'<div class="sub-metric">{_glue(H.escape(subtext))}</div>' if subtext else ""
    st.markdown(f'<div class="metric-card {H.escape(tone)}"><span class="label">{_glue(H.escape(label))}</span><h2>{H.escape(value)}</h2>{sub}{tip}</div>',
                unsafe_allow_html=True)


def kpi_strip(items: list[dict], key: str, max_cols: int = 6) -> None:
    with st.container(key=key):
        for i in range(0, len(items), max_cols):
            row = items[i:i + max_cols]
            for c, it in zip(st.columns(len(row), gap="small"), row):
                with c:
                    metric_card(it["label"], it["value"], it.get("subtext", ""), it.get("tone", "neutral"), it.get("tooltip", ""))


def kv_list(rows: list[tuple], cls: str = "kv") -> None:
    """rows: (key, value) or (key, value, row class) - a row class lets a screen size show or hide that row."""
    body = "".join(f'<div class="kv-row {r[2] if len(r) > 2 else ""}"><span class="kv-k">{H.escape(r[0])}</span>'
                   f'<span class="kv-v">{r[1]}</span></div>' for r in rows)
    st.markdown(f'<div class="{cls}">{body}</div>', unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="t-note">{text}</div>', unsafe_allow_html=True)


# ── the watchlist: a two-way component in plain JavaScript (ui/static/watchlist) ──────────────────────────────────
import streamlit.components.v1 as _components  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

from engine.listed import FOLDER as _FOLDER  # noqa: E402

_WATCH = _components.declare_component("anumaan_watchlist", path=str(_Path(__file__).parent / "static" / "watchlist"))


def watchlist(rows: list[dict], tokens: dict, cap: int = 420, key: str = "watchlist", mylist: list | None = None,
              folded_first: list | None = None, sess: str = ""):
    """rows: [{sym, desc, last, chg, pct, dec, section, active, open?, mine?}], grouped by section in order; cap: the most
    height it takes before it scrolls. A section's header folds it; sections in folded_first start folded in a browser
    that has not seen them. mylist: My list as the page holds it, which the component keeps in the browser; None while
    the page has not heard it yet, and the component then sends what the browser holds.
    Returns the last action, {kind: open | remove | mine | order, symbol | list, nonce}, or None."""
    return _WATCH(rows=rows, tokens=tokens, cap=cap, key=key, default=None, mylist=mylist, folded_first=folded_first or [],
                  sess=sess)


_BOARD = _components.declare_component("anumaan_board", path=str(_Path(__file__).parent / "static" / "board"))


def board(rows: list[dict], tokens: dict, cap: int = 560, key: str = "board"):
    """rows: engine/board.py's rows with {open, sym, desc, last, d1, dec, active}. Returns {symbol, nonce} on a click."""
    return _BOARD(rows=rows, tokens=tokens, cap=cap, key=key, default=None)


def table(df, *, fmt: dict | None = None, tone: dict | None = None, mark: int | None = None, align_left: tuple = (),
          height: int | None = None) -> None:
    """A themed HTML table - the design system's tables are HTML so Paper restyles them (st.dataframe's grid cannot).

    fmt: {column: callable(value) -> str}. tone: {column: callable(value) -> css colour or None}. mark: row to highlight."""
    fmt, tone = fmt or {}, tone or {}
    cols = list(df.columns)
    head = "".join(f'<th class="{"l" if c in align_left else ""}">{_x(str(c))}</th>' for c in cols)
    body = []
    for i, row in enumerate(df.itertuples(index=False)):
        cells = []
        for c, v in zip(cols, row):
            txt = fmt[c](v) if c in fmt else ("—" if v is None or (isinstance(v, float) and v != v) else str(v))
            col = tone[c](v) if c in tone else None
            style = f' style="color:{col}"' if col else ""
            cells.append(f'<td class="{"l" if c in align_left else ""}"{style}>{H.escape(txt)}</td>')
        body.append(f'<tr class="{"mark" if mark == i else ""}">{"".join(cells)}</tr>')
    hstyle = f' style="height:{int(height)}px"' if height else ""      # rows share any extra height: a table can meet its neighbour
    st.markdown(f'<div class="t-table"><table{hstyle}><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>',
                unsafe_allow_html=True)


# ── the bridge: this browser's workspace to the store and back, and the charts' requests to the page ──────────────
# Not a component of its own: this has Streamlit serve ui/static, so the chart's program is a file the browser keeps (chart.html).
_components.declare_component("anumaan_chart", path=str(_Path(__file__).parent / "static"))
_components.declare_component("anumaan_lists", path=str(_FOLDER))          # what the exchanges list, for the search (engine/listed.py)
_BRIDGE = _components.declare_component("anumaan_bridge", path=str(_Path(__file__).parent / "static" / "bridge"))


def bridge(*, use: str | None, apply: dict | None, apply_seq: int, ack, sess: str = "", nav: dict | None = None,
           notes: list | None = None, live: dict | None = None, key: str = "bridge"):
    """A component with no face (ui/static/bridge). use: a workspace key to switch this browser to; apply: the
    workspace's copies to write into this browser; ack: the nonce of the last message the page handled; sess: this
    server session's name (a new one, after a reconnect, has the bridge say hello again); notes: alerts that fired, [{id, text, ms}], for the browser's notifications;
    live: where this page hears Kite's trades (ui/live.py, offer), or None.
    Returns the last message: {kind: hello | push | cmd, id, docs | cmd fields, nonce}, or None."""
    return _BRIDGE(use=use, apply=apply, apply_seq=apply_seq, ack=ack, sess=sess, nav=nav, notes=notes or [], live=live, key=key, default=None)
