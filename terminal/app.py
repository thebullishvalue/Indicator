"""
Anumaan - a terminal for anumaan.pine.
अनुमान (Anumāna) - "inference: knowing what cannot be seen from what can"

A chart terminal laid out the way a trading terminal is - symbol and interval on the toolbar, the chart with its
indicator pane, a watchlist and the symbol's details in the rail, the script's source, its proof, ledger,
calibration record, alert log and data window in the bottom panel - running anumaan.pine ported to Python bar for
bar, drawn on TradingView's open-source Lightweight Charts library.

    streamlit run terminal/app.py
"""
from __future__ import annotations

import html as H
import functools
import json
import math
import re
import sys
import threading
import time
import uuid
import warnings
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning)

_FAVICON = (  # Tattva's exact tab icon (its cobalt ring-and-line mark), the same bytes as every member's, so the
              # family's tabs match
    "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9Ij"
    "AgMCAyNCAyNCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iMTAiIGZpbGw9Im5vbmUiIHN0cm9rZT0iIzNENkZFOC"
    "Igc3Ryb2tlLXdpZHRoPSIyIi8+PHBhdGggZD0iTTggMTRsMy01IDIgMyAzLTQiIGZpbGw9Im5vbmUiIHN0cm9rZT0iIz"
    "NENkZFOCIgc3Ryb2tlLXdpZHRoPSIyIiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bm"
    "QiLz48L3N2Zz4="
)
st.set_page_config(page_title="ANUMAAN | Chart Terminal", page_icon=_FAVICON, layout="wide", initial_sidebar_state="collapsed")

import boot

for attempt in boot.attempts():
    with attempt:
        from engine import data as D, anumaan as P, formula as F, kite as KT  # noqa: E402
        from engine.palette import palette  # noqa: E402
        from ui import auth, chart as C, components as K, desk as DK, inputs as I, live as LV, panels as PN, say, theme, usage  # noqa: E402
        from engine import board as BD, store as SX  # noqa: E402
        from engine.listed import LISTS  # noqa: E402
        from logger_config import capture_library_output, console, route_logging  # noqa: E402

# The family console: third-party output (yfinance's HTTP notes, Python warnings) routed into the run as one dimmed
# line each, and the masthead once per process.
capture_library_output()
route_logging(console, names=("anumaan",))
console.banner(theme.PRODUCT.upper(), f"v{theme.VERSION}", "Terminal · Calibrated Risk · Exposure · Self-Audit",
               {"Maintainer": "@thebullishvalue", "Script": "anumaan.pine v2.11, ported bar for bar",
                "Data": "Yahoo Finance (delayed)" + ("; Zerodha Kite, live, while Kite CLI is signed in" if KT.program() else "")})
usage.begin()
_t0 = time.perf_counter()

INTERVALS = list(D.TIMEFRAMES)
CHART_H = 796
# The watchlist is exactly as tall as the chart frame (CHART_H + its 1px borders): a rail panel is 2px of border plus a
# 42px header. terminal.css sets the same sum for the screen's own height.
GAP, PANEL_CHROME = 12, 2 + 42
WATCH_H = (CHART_H + 2) - PANEL_CHROME

# ── state ──────────────────────────────────────────────────────────────────
ss = st.session_state
ss.setdefault("symbol", "NIFTY")
ss.setdefault("tf", "D")
ss.setdefault("appearance", auth.last_look())     # Slate leads, as in every member of the family, until this device has chosen
ss.setdefault("volume", True)
ss.setdefault("inputs", P.Inputs().as_dict())
ss.setdefault("recent", [])
ss.setdefault("mylist", None)       # My list: [{s: symbol to open, d: description}], kept in the browser; None until heard
ss.setdefault("compare", [])        # symbols drawn against the active chart's, at most four; the other charts keep theirs in ss.panes ("c")
ss.setdefault("notes", [])          # events to tell the viewer about, shown as toasts on the next render
ss.setdefault("last_good", None)    # the last symbol that loaded, to fall back to when a new one has no data
# The chart layout: up to four charts, each its own symbol and interval. The active one is the one the toolbar, the
# watchlist, the command bar and the desk speak of: it always shows ss.symbol on ss.tf.
ss.setdefault("layout", "1")
ss.setdefault("panes", [{"s": ss.symbol, "tf": ss.tf}] + [{"s": x, "tf": "D"} for x in ("BANKNIFTY", "SPX", "GOLD")])
ss.setdefault("active", 0)
ss.setdefault("sync", {"cross": True, "range": False, "symbol": False, "interval": False})
ss.setdefault("equities", {})       # the Plan's equity by currency, for this visit only: it is not written to the workspace
ss.setdefault("alerts", [])         # price alerts: [{id, s, t, op: above | below, px, note, made, hit}]
# The workspace (engine/store.py): this browser's drawings, indicators, chart settings, My list, layout, theme, Settings and alerts,
# kept beyond the browser under a key the browser makes and the bridge component reports.
ss.setdefault("ws_id", None)        # this browser's workspace key, once the bridge has said it
ss.setdefault("ws_use", None)       # a key to switch this browser to (a link from another device, or a new workspace)
ss.setdefault("ws_ask", None)       # a key a link asks this browser to join: nothing is sent or read until the viewer agrees
ss.setdefault("ws_apply", {})       # the workspace's copies this browser lacks, for the bridge to write
ss.setdefault("ws_apply_seq", 0)
ss.setdefault("ws_ack", None)       # the nonce of the bridge's last message handled
ss.setdefault("ws_docs", {})        # the workspace as the store held it at the last message
ss.setdefault("ws_local", {})       # key -> when this browser last wrote it
ss.setdefault("ws_pinned", {})      # copies handed to a chart this session: the same copy every time, so it does not reload
ss.setdefault("ws_pending", {})     # page-made writes before the key is known
ss.setdefault("ws_error", None)
ss.setdefault("sess", uuid.uuid4().hex)   # this server session's name: a page that reconnects to a new one is told so
ss.dialog_open = False      # a full run closes any dialog; one opened in this run marks itself (dialog below)
if "booted" not in ss:              # a link or a reload opens the chart in the address bar: ?symbol=GOLD&tf=W
    ss.booted = True
    ss.url_symbol = bool(st.query_params.get("symbol"))
    if st.query_params.get("symbol"):
        ss.symbol = D.clean_symbol(st.query_params["symbol"]) or "NIFTY"
    if st.query_params.get("tf") in D.TIMEFRAMES:
        ss.tf = st.query_params["tf"]
    ss.panes[0] = {"s": ss.symbol, "tf": ss.tf}
    if SX.valid_id(st.query_params.get("ws")):           # a workspace link: kept out of the address, and joined only when the viewer says so (join_notice)
        ss.ws_ask = st.query_params["ws"]
        del st.query_params["ws"]

ICONS = dict(info=":material/info:", ok=":material/check_circle:", warn=":material/warning:", error=":material/error:", alert=":material/notifications_active:")


def dialog(title: str, **kw):
    """st.dialog that marks itself open while it is on screen, and reruns the page when dismissed. While one is open,
    a change that would redraw the whole page from outside it (the workspace arriving, a chart's request) waits:
    redrawing the page closes the dialog, and what you had picked in it was lost."""
    def deco(fn):
        @functools.wraps(fn)
        def inner(*a, **k):
            ss.dialog_open = True
            if fn.__name__ != "board_dialog":          # a form's width, one for all of them; the Board is a table and sets its own
                st.html('<span class="set-dialog"></span>')
            return fn(*a, **k)
        return st.dialog(title, on_dismiss="rerun", **kw)(inner)
    return deco


def notify(msg: str, kind: str = "info") -> None:
    """Queue a toast. Queued, not shown at once, so a note made just before st.rerun() survives it."""
    ss.notes.append((msg, kind))


def flush_notes() -> None:
    for msg, kind in ss.notes:
        st.toast(msg, icon=ICONS[kind], duration="long" if kind in ("warn", "error", "alert") else "short")
    ss.notes = []


def app_footer() -> None:
    """The family footer, last on the page as in every member."""
    now_ist = pd.Timestamp.now(tz="Asia/Kolkata")
    st.markdown(f'<div class="app-footer"><div class="content">© {now_ist.year} <strong>{theme.PRODUCT}</strong>&nbsp;&nbsp;·&nbsp; '
                f'@thebullishvalue&nbsp;&nbsp;·&nbsp; v{theme.VERSION}&nbsp;&nbsp;·&nbsp; {now_ist:%Y-%m-%d %H:%M:%S} IST</div></div>',
                unsafe_allow_html=True)


# A container, never an st.empty(): that tells the browser to take out what is there, and the styles came a moment later. When it drew
# in between, the whole page stood unstyled and 80 px lower for a tenth of a second. What a container holds stays until it is replaced.
# The look itself is changed by the browser at the click, page, chart and list together (bridge/palette.js, tone); this says the same after it.
_out_of_sight = st.container(key="bridgebox")      # what is on the page and takes no room of it: one box, as each has a gap round it
with _out_of_sight:
    theme.inject_css("light" if auth.look(ss.appearance) == "Paper" else "dark")
theme.turn_guard()

# ── the way in ─────────────────────────────────────────────────────────────
# One password, when one is set (ui/auth.py). Nothing below runs before it is right: no store, no workspace, no prices.
inside = auth.signed_in()
auth.render_cookies(ss.appearance)
if not inside:
    with usage.drawing("Sign in"):
        auth.render_sign_in(theme.PRODUCT)
        app_footer()
    st.stop()
ss["_usage_page"] = "Chart"
usage.view(theme=ss.appearance, pane=ss.inputs["pane"], volume="on" if ss.volume else "off", layout=ss.layout)


# ── the data store: workspaces and last-good copies, on this server's disk and in a private repository ──
def _configure_store() -> SX.Store:
    """[storage] github_repo and github_token (optional path, branch) in the app's secrets give the store its home in a
    private repository, anumaan-data; without them it is this server's disk only."""
    try:
        sec = dict(st.secrets.get("storage", {}))
    except Exception:  # noqa: BLE001 - no secrets file is the ordinary local case
        sec = {}
    return SX.configure(repo=sec.get("github_repo"), token=sec.get("github_token"), path=sec.get("path"), branch=sec.get("branch"))


STORE = _configure_store()

# ── Kite: live prices where the terminal runs beside a signed-in Kite CLI (engine/kite.py) ──
LISTS.keep()                            # what NSE and BSE list today, asked for behind the page once a day (engine/listed.py)
KITE = KT.on(wait=6.0)                  # looked at beside the page; only the server's first answer is waited for
if ss.setdefault("kite_was", KITE) != KITE:
    ss.kite_was, ss.kite_moved = KITE, True      # signed in or out since this page was last drawn: its prices are asked for again below


# ── data ───────────────────────────────────────────────────────────────────
@st.cache_data(ttl=300, show_spinner=False, max_entries=300)
def load_daily(ticker: str):
    """Daily bars from the history the store keeps and a short request to Yahoo for what came since (D.daily_from);
    the history is kept again (disk now, anumaan-data every few sessions). A cold server asks Yahoo for a month, not
    for decades, and a chart still opens from the kept history when Yahoo refuses."""
    if (got := D.from_kite(ticker, "D")) is not None:         # Kite's prices are the account holder's: never written to the store
        return got
    return yahoo_daily(ticker)


@st.cache_data(ttl=300, show_spinner=False, max_entries=300)
def yahoo_daily(ticker: str):
    kept = STORE.bars_get("1d", ticker)
    df, meta, keep, how = D.daily_from(ticker, kept)
    if keep is not None:
        STORE.bars_put("1d", ticker, keep, {k: meta.get(k) for k in D.KEEP_META})
    meta["barsFrom"] = how
    if how == "kept":
        console.event("source", "archive", f"daily bars {ticker}", once=f"kept|{ticker}", to=f"{df.index[-1]:%d %b %Y}",
                      why="Yahoo refused or gave nothing")
    return df, meta


@st.cache_data(ttl=300, show_spinner=False, max_entries=300)
def load_bars(ticker: str, tfk: str):
    tf_ = D.TIMEFRAMES[tfk]
    if (got := D.from_kite(ticker, tfk)) is not None:
        df, meta = got
    elif F.is_(ticker):                           # a symbol of it is Yahoo's: each one's bars, asked for together, then worked out
        base = "D" if tf_.yf in ("1d", "1wk", "1mo") else D.FORMULA_FROM_YAHOO[tfk]
        for t in F.legs(ticker)[1:]:
            ahead_of(load_bars, t, base)
        df, meta = D.formula(ticker, tfk, load_bars)
    elif tf_.yf in ("1d", "1wk", "1mo"):          # D, and W and M rolled up from it, as D.fetch does
        d_, meta = load_daily(ticker)
        df = d_ if tf_.yf == "1d" else D._rollup(d_, tf_.yf)
    else:
        df, meta = D.fetch(ticker, tf_)
    keep = {k: meta.get(k) for k in ("priceHint", "exchangeName", "fullExchangeName", "longName", "shortName", "currency",
                                     "exchangeTimezoneName", "instrumentType", "builtFrom", "patched", "misprints", "filled", "regularMarketTime",
                                     "currentTradingPeriod", "kept", "barsFrom", "source", "tick", "formula")}
    keep["fetchedAt"] = pd.Timestamp.now(tz="UTC")
    if ticker in D.nse_funds():
        keep["instrumentType"] = "ETF"
    return df.iloc[-P.CALC_BARS:], keep


@st.cache_data(ttl=300, show_spinner=False, max_entries=300)
def load_year(ticker: str) -> pd.DataFrame:
    """A year of daily bars for the 52-week range: one short request to Kite, where the whole history takes four. The tabs that read
    all of it ask for the rest when they are drawn."""
    if F.is_(ticker) and len(F.legs(ticker)) > 6:       # the same request for each symbol as the tabs' daily bars: made once, it is ten seconds less for thirty
        return load_bars(ticker, "D")[0].iloc[-D.YEAR:]
    got = D.from_kite(ticker, "D", days=D.YEAR)
    return got[0] if got is not None else load_bars(ticker, "D")[0]


@st.cache_resource(show_spinner=False)
def _years() -> dict:
    """{a long formula: [when its year was asked for, the bars once they are in]}"""
    return {}


def or_none(fn, *a):
    """fn(*a), a request the page can do without: None where it failed, asked again when the part is next drawn."""
    try:
        return fn(*a)
    except Exception as exc:  # noqa: BLE001 - a line beside the chart, not the chart
        usage.event("source", "failed", f"daily bars {a[0]}", once=True, why=f"{type(exc).__name__}: {exc}", instead="shown as —")
        return None


def year_or_later(ticker: str) -> pd.DataFrame | None:
    """load_year, where a chart must not wait for it: a year of thirty symbols is ten more seconds of requests. None until it is in,
    and where it could not be had."""
    if not (F.is_(ticker) and len(F.legs(ticker)) > 6):
        return or_none(load_year, ticker)
    kept = _years()
    have = kept.setdefault(ticker, [0.0, None])
    if time.monotonic() - have[0] > 300:
        have[0] = time.monotonic()

        def ask() -> None:
            have[1] = load_year(ticker)
        ahead_of(ask)
        for k in list(kept)[:-20]:
            kept.pop(k, None)
    return have[1]


def ahead_of(fn, *a) -> None:
    """fn(*a), a cached request, begun beside this one; whoever asks for it next finds it, or waits for the same answer."""
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    add_script_run_ctx(threading.Thread(target=_quietly, args=(fn, *a), daemon=True), get_script_run_ctx()).start()


def adding(slot, ticker: str, since: float) -> None:
    """What a long formula is doing while its symbols come in, over the chart: how many are here, and a way out."""
    n, k = len(F.legs(ticker)), D.SUM_IN.get(ticker, 0)
    if n < 4 or time.monotonic() - since < 0.8 or ss.get("_said_in") == (ticker, k):
        return
    ss["_said_in"] = (ticker, k)
    back = ss.get("last_ran") or ""
    slot.markdown(f'<div class="an-sum-in" role="status"><b>Adding up {n} symbols</b><span>{min(k, n)} of {n} in</span><i><u style="width:{100 * min(k, n) // n}%"></u></i>'
                  + (f'<button type="button" class="an-stop" data-back="{H.escape(back, quote=True)}">Cancel</button>' if back else "") + "</div>", unsafe_allow_html=True)


def patiently(fn, *a, tell=None):
    """fn(*a), a cached request that can take seconds, waited for beside the page: a viewer who asks for another chart meanwhile is
    not kept until this one's answer has come. It arrives in the cache all the same."""
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    got: dict = {}

    def ask() -> None:
        try:
            got["is"] = fn(*a)
        except BaseException as e:  # noqa: BLE001 - raised below, on the page: asked again there, a time-out was waited for twice
            got["not"] = e
    t = threading.Thread(target=ask, daemon=True)
    add_script_run_ctx(t, get_script_run_ctx()).start()
    t.join(0.05)
    while t.is_alive():
        if moved_on():
            run.stop("another chart was asked for")
            st.rerun()
        if tell:
            tell()
        t.join(0.05)
    if "not" in got:
        raise got["not"]
    return got["is"]


def moved_on() -> bool:
    """True when the viewer has already asked for another chart, from the search or the watchlist. Streamlit keeps a
    fragment's request waiting until the page has run to its end (ScriptRequests.on_scriptrunner_yield, 1.52.2, which
    this app pins), so the last chart's tabs held the next chart up by a second or two; they are left undrawn instead."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        req = get_script_run_ctx().script_requests
        data = req._rerun_data if req._state.name == "RERUN" else None
        if data and not data.fragment_id_queue:           # the interval, the theme, Refresh: the whole page is asked for again
            return True
        for w in (data.widget_states.widgets if data and data.widget_states else ()):
            if w.WhichOneof("value") != "json_value" or '"nonce"' not in w.json_value:
                continue
            v = json.loads(w.json_value)
            if v.get("kind") == "env":
                seen = ss.get("cmd_seen", [])
                if v.get("nonce") != ss.ws_ack and any(c.get("cmd") in ("open", "find", "goto", "activate") and c.get("n") not in seen for c in v.get("cmds") or []):
                    return True
            elif v.get("kind") == "open" and v.get("nonce") != ss.get("watch_nonce") and D.clean_symbol(v.get("symbol")):
                ss.symbol, ss.watch_nonce = D.clean_symbol(v["symbol"]), v["nonce"]      # taken here: the next run opens it at once
                return True
    except Exception:  # noqa: BLE001 - cannot tell: the page is drawn to its end, as before
        pass
    return False


def _quietly(fn, *a) -> None:
    """Fill a cache from beside the page; whoever needs the answer asks again and hears why it failed."""
    try:
        fn(*a)
    except Exception:  # noqa: BLE001
        pass


@st.cache_data(ttl=900, show_spinner=False, max_entries=500)
def load_avail(ticker: str) -> dict:
    return D.availability(ticker)


@st.cache_data(ttl=300, show_spinner=False, max_entries=100)
def load_intrabars(ticker: str, tfk: str, naked_age: int, n_bars: int, last_ts: int):
    df, _ = load_bars(ticker, tfk)
    return D.fetch_intrabars(ticker, D.TIMEFRAMES[tfk], df, naked_age)


@st.cache_data(ttl=600, show_spinner=False, max_entries=500)
def load_search(query: str) -> list[dict]:
    return D.search(query)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=1000)
def typed(text: str) -> str | None:
    """D.typed, remembered: what a trader typed as the symbol to open."""
    return D.typed(text, quote_of=lambda t: load_quotes((t,)).get(t), search_of=load_search)


def _exact(text: str) -> str:
    """The same for a form's field: the symbol found, or what was typed when nothing was."""
    try:
        return typed(text) or D.clean_symbol(text)
    except F.FormulaError as e:
        K.box(f"That formula cannot be read: {e}.")
        return ""


# Statistics and statements change slowly and cost Yahoo two or three seconds a symbol (when it answers at all), so a
# copy the store kept recently is served as it is: FRESH is how old it may be, and one older than REFRESH is asked for
# again in the background, so the next cold start finds it current.
FRESH = {"fundamentals": 24 * 3600, "statements": 3 * 86400}
REFRESH = {"fundamentals": 3600, "statements": 86400}


def _fetch_fundamentals(ticker: str) -> dict:
    f = D.fundamentals(ticker)
    if len(f) < 8:                # Yahoo refused the statistics (it rations them): not kept, so the next visit asks again
        console.event("source", "failed", f"key statistics {ticker}", why=f"{len(f)} of Yahoo's figures", instead="the last good copy")
        raise LookupError(ticker, f)
    STORE.snapshot_put("fundamentals", ticker, f)      # the last good copy, for when Yahoo refuses
    return f


def _fetch_statements(ticker: str) -> dict:
    s = D.statements(ticker)
    if all(f.empty for p in ("annual", "quarterly") for f in s[p].values()):   # Yahoo did not answer: not kept, asked again next time
        console.event("source", "failed", f"statements {ticker}", why="Yahoo gave none", instead="the last good copy")
        raise LookupError(ticker)
    STORE.snapshot_put("statements", ticker, D.statements_pack(s))
    return s


_FETCH = {"fundamentals": _fetch_fundamentals, "statements": _fetch_statements}


def _recent(kind: str, ticker: str):
    """(the store's copy, its age in seconds) if it is younger than FRESH, else None."""
    try:
        obj, saved = STORE.snapshot_get(kind, ticker)
    except Exception:
        return None
    if obj is None or not saved:
        return None
    age = (SX.now_ms() - saved) / 1000
    if not 0 <= age < FRESH[kind] or (kind == "fundamentals" and len(obj) < 8):
        return None
    return (D.statements_unpack(obj) if kind == "statements" else obj), age


class Ahead:
    """Yahoo's slow per-symbol answers (statistics, statements: two or three seconds each, often refused), asked for in
    the background as soon as the bars are in, so they arrive while the engine, the profile and the watchlist run; and
    served from the store's copy while that is recent.

    It is also their cache. An answer is kept for TTL; a refusal for RETRY, after which it is asked again. (A refusal
    raised out of st.cache_data is not cached at all, so it was asked again on every rerun.) Kept across sessions by
    st.cache_resource; `clear()` is the Refresh button's, and makes the next ask go to Yahoo."""
    TTL = {"fundamentals": 3600, "statements": 6 * 3600}
    RETRY = 300

    def __init__(self) -> None:
        import threading
        from concurrent.futures import ThreadPoolExecutor
        self.pool = ThreadPoolExecutor(4, thread_name_prefix="anumaan-ahead")
        self.jobs: dict = {}
        self.refreshing: set = set()
        self.live_next: set = set()
        self.lock = threading.Lock()

    def _fetch(self, kind: str, ticker: str, live: bool):
        got = None if live else _recent(kind, ticker)
        if got is None:
            return _FETCH[kind](ticker)
        obj, age = got
        with self.lock:
            again = age > REFRESH[kind] and (kind, ticker) not in self.refreshing
            if again:
                self.refreshing.add((kind, ticker))
        if again:
            self.pool.submit(self._refresh, kind, ticker)
        return obj

    def _refresh(self, kind: str, ticker: str) -> None:
        try:
            _FETCH[kind](ticker)
        except Exception:
            pass
        finally:
            with self.lock:
                self.refreshing.discard((kind, ticker))

    def start(self, kind: str, ticker: str):
        import time
        with self.lock:
            j = self.jobs.get((kind, ticker))
            if j is not None:
                at, fut = j
                age = time.time() - at
                stale = age > self.TTL[kind] or (fut.done() and fut.exception() is not None and age > self.RETRY)
                if not stale:
                    return fut
            live = (kind, ticker) in self.live_next
            self.live_next.discard((kind, ticker))
            fut = self.pool.submit(self._fetch, kind, ticker, live)
            self.jobs[(kind, ticker)] = (time.time(), fut)
            if len(self.jobs) > 600:                       # the oldest answers go: the server's memory is not without end
                for k in sorted((k for k, (_, f) in self.jobs.items() if f.done()), key=lambda k: self.jobs[k][0])[:100]:
                    del self.jobs[k]
            return fut

    def get(self, kind: str, ticker: str):
        """The answer, waiting for it if it is still on its way; raises as the fetch did."""
        import time
        from concurrent.futures import wait
        fut, t0 = self.start(kind, ticker), time.time()
        while not fut.done() and time.time() - t0 < 60:
            wait([fut], timeout=0.1)
            if moved_on():                # Yahoo can take seconds; the viewer who has moved on does not wait for it
                st.rerun()
        return fut.result(timeout=0)

    def clear(self) -> None:
        with self.lock:
            self.live_next |= set(self.jobs)
            self.jobs.clear()


@st.cache_resource(show_spinner=False)
def ahead() -> Ahead:
    return Ahead()


def load_fundamentals(ticker: str) -> dict:
    return ahead().get("fundamentals", ticker)


def load_statements(ticker: str) -> dict:
    return ahead().get("statements", ticker)


def last_good(kind: str, ticker: str):
    """(copy, "12 Dec 2026") from the store when Yahoo refuses, else (None, None)."""
    try:
        obj, saved = STORE.snapshot_get(kind, ticker)
    except Exception:
        return None, None
    if obj is None:
        return None, None
    when = pd.Timestamp(saved, unit="ms", tz="UTC").tz_convert("Asia/Kolkata").strftime("%d %b %Y") if saved else "an earlier visit"
    return (D.statements_unpack(obj) if kind == "statements" else obj), when


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=300)
def load_actions(ticker: str) -> dict:
    return D.corporate_actions(ticker)


@st.cache_data(ttl=900, show_spinner=False, max_entries=200)
def load_news(ticker: str, name: str = "") -> list[dict]:
    return D.news(ticker, name=name)


@st.cache_data(ttl=50, show_spinner=False, max_entries=200)
def load_quotes(tickers: tuple[str, ...]):
    """{ticker: (last, change, change %)} on the rules the repaired chart follows: Yahoo's batch quote, 20 symbols a
    request, with the daily bars (D.quote) for what it cannot settle."""
    return D.quotes(tickers)


@st.cache_resource(show_spinner=False)
def warm_pool():
    from concurrent.futures import ThreadPoolExecutor
    return ThreadPoolExecutor(6, thread_name_prefix="anumaan-panes")


@st.cache_resource(ttl=900, show_spinner=False, max_entries=20)
def benchmark_ahead(tk: str) -> bool:
    """The index the Risk tab measures against, asked of Kite before the tab is opened: one index serves nearly every share, and its years of
    daily bars were a second and a half to wait for. It gives way to every request somebody waits for."""
    if not KT.serves(tk) or (x := KT.instrument(tk)) is None:
        return False
    warm_pool().submit(KT.candles, x, "D", 60.0, None, ahead=True)
    return True


def list_tokens() -> dict:
    """The colours the watchlist and the Board draw with, in the page's appearance: up and down are theme.css's --long and
    --short, as in the header and the tabs. The candles' brighter pair is under 4.5:1 as text on white."""
    if ss.appearance == "Slate":
        return dict(ink="#E1E7F0", tertiary="#B0B9C6", quaternary="#B0B9C6", line="rgba(255,255,255,0.14)", lineFaint="rgba(255,255,255,0.07)",
                    up="#5CDDBB", down="#F4A39C", accent="#9DBDF9", active="rgba(157,189,249,0.07)", hover="#262B32", bg="#1C2025")
    return dict(ink="#141920", tertiary="#444E5B", quaternary="#444E5B", line="rgba(15,23,42,0.18)", lineFaint="rgba(15,23,42,0.08)",
                up="#07594A", down="#8A1F3B", accent="#114C8C", active="rgba(17,76,140,0.07)", hover="#F3F5F8", bg="#FFFFFF")


def known_as(tk: str) -> tuple[str, str]:
    """A recently opened ticker's (symbol, name): Yahoo's name for it, met when its chart was drawn, else NSE's list."""
    sym, nm = D.name_of(tk)
    return sym, ss.get("names", {}).get(tk) or nm


# ── the Board: the script's reading of a whole list at once ────────────────
@st.cache_data(ttl=600, show_spinner=False, max_entries=400)
def board_row(ticker: str, inputs: tuple, refresh_n: int) -> dict:
    # Kite answers three requests a second and a daily history takes five: a list of fifty would be a minute and a half. The history is
    # Yahoo's and the store's, as without Kite, and the price it is read at is the quote's, which is Kite's.
    df = load_bars(ticker, "D")[0] if KT.only(ticker) or F.is_(ticker) else yahoo_daily(ticker)[0].iloc[-P.CALC_BARS:]
    return BD.row(df, P.Inputs(**dict(inputs)))


@dialog("Board", width="large")
def board_dialog():
    st.html('<span class="board-dialog"></span>')
    lists = {}
    if ss.mylist:
        lists["My list"] = [(m["s"], D.resolve(m["s"])[0], m.get("d") or m["s"]) for m in ss.mylist]
    for w in D.watchlist():
        lists.setdefault(w[4], []).append((w[0], w[0], w[3]))
    known = {w[1] for w in D.watchlist()}
    if rec := [(r, *known_as(r)) for r in ss.recent if r not in known]:
        lists["Recent"] = rec
    names = list(lists)
    pick = st.segmented_control("List", names, key="board_pick", label_visibility="collapsed",
                                on_change=theme.one_stays("board_pick", ss.get("board_list") if ss.get("board_list") in names else names[0])) or names[0]
    ss.board_list = pick
    items = [(s_, n_, d_, D.resolve(s_)[1]) for s_, n_, d_ in lists[pick]]
    key = tuple(sorted(ss.inputs.items()))
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    ctx = get_script_run_ctx()

    def one(tk):
        add_script_run_ctx(ctx=ctx)
        try:
            return board_row(tk, key, ss.get("refresh_n", 0))
        except Exception as e:  # noqa: BLE001 - its row says so; the others show
            usage.event("source", "failed", f"daily bars {tk}", once=True, why=f"{type(e).__name__}: {e}")
            return {"why": "Yahoo has no daily bars for it just now"}
    with st.spinner(f"Reading {len(items)} charts"):
        asked_ = warm_pool().map(one, [i[3] for i in items])             # begun now, and read below: the quotes are waited for beside them, not before
        q = load_quotes(tuple(i[3] for i in items))
        read = list(asked_)
    here = D.resolve(ss.symbol)[1]
    rows = []
    for (s_, n_, d_, tk), r in zip(items, read):
        lq, _, pc = q.get(tk, (None, None, None))
        r = BD.at_price(r, lq)
        rows.append(dict(r, open=s_, sym=n_, desc=d_, last=lq, d1=pc, dec=D.decimals_of(tk, lq), active=tk == here))
    tone = dict(activeBg="#252B34", warn="#F0C766") if ss.appearance == "Slate" else dict(activeBg="#EFF3FC", warn="#664A00")
    got = K.board(rows, {**list_tokens(), **tone}, cap=560, key="board")
    K.box("Read on daily bars with your Settings, by the same script as each one's own chart. A description of where things stand, "
          "not a ranking of what to buy: each chart's Audit tab says how its forecasts have done."
          + ("" if ss.tf == "D" else f" A click opens the instrument on your {say.IV[ss.tf]} chart, whose own reading can differ."))
    cols = {"sym": "symbol", "last": "last", "d1": "1D %", "w1": "1W %", "m1": "1M %", "ytd": "YTD %", "pos": "52-week position %",
            "trend": "trend", "ladder": "ladder", "risk": "risk", "exp": "exposure %"}
    st.download_button("Export (CSV)", pd.DataFrame([{v: r.get(k) for k, v in cols.items()} for r in rows]).round(4).to_csv(index=False).encode("utf-8-sig"),
                       f"board_{pick.lower().replace(' ', '_')}.csv", "text/csv", icon=":material/download:", key="board_csv",
                       on_click=lambda: usage.event("export", "ok", "board as CSV", rows=len(rows)))
    if got and got.get("nonce") != ss.get("board_nonce") and D.clean_symbol(got.get("symbol")):
        ss.board_nonce = got["nonce"]
        ss.symbol = D.clean_symbol(got["symbol"])
        st.rerun()


# ── settings: every input of the script, as the script words it ────────────
@dialog("Anumaan · Settings", width="large")
def settings_dialog():
    specs = I.load()
    cur, base = ss.inputs, P.Inputs().as_dict()
    groups = list(dict.fromkeys(s["group"] for s in specs))
    new = {k: ss.get(f"set_{k}", v) for k, v in cur.items()}      # what the fields hold now: it decides which others are read
    n_of = {g: sum(new[x["field"]] != base[x["field"]] for x in specs if x["group"] == g) for g in groups}
    n_all = sum(n_of.values())
    K.box(f"{say.count(n_all, 'input')} changed from the script's defaults, marked with a dot." if n_all else "Every input is at the script's default.")
    for g, tab in zip(groups, st.tabs([g.split(" · ", 1)[-1] for g in groups])):
        with tab:
            if g.split(" · ", 1)[-1] in ("Forecast", "Exposure", "Advanced"):
                K.box("Results the (?) notes give after “Measured” were found with every input at its default. If you change one, look at this chart's own "
                      "record in the Audit tab instead.")
            for s in [x for x in specs if x["group"] == g]:
                f, tip = s["field"], s["tooltip"]
                lab = (" " * (s["indent"] // 4)) + s["label"] + (" •" if new[f] != base[f] else "")
                if "σ" in lab and s["kind"] != "bool":      # the stylesheet's capitals made it Σ, a sum: this label brings its own (terminal.css)
                    lab = lab.upper().replace("Σ", "σ")
                kw = dict(help=tip, key=f"set_{f}", disabled=not I.live(f, new))
                if s["kind"] == "bool":
                    new[f] = st.checkbox(lab, value=bool(cur[f]), **kw)
                elif s["kind"] == "string":
                    opts = s["options"] or [cur[f]]
                    new[f] = st.selectbox(lab, opts, index=opts.index(cur[f]) if cur[f] in opts else 0, **kw)
                elif s["kind"] == "int":
                    new[f] = int(st.number_input(lab, value=int(cur[f]), min_value=int(s["minval"]) if s["minval"] is not None else None,
                                                 max_value=int(s["maxval"]) if s["maxval"] is not None else None,
                                                 step=int(s["step"] or 1), **kw))
                else:
                    stp = s["step"] or 0.01
                    dec = max(0, -int(math.floor(math.log10(stp)))) if stp < 1 else 0
                    new[f] = float(st.number_input(lab, value=float(cur[f]), min_value=s["minval"], max_value=s["maxval"], step=stp,
                                                   format=f"%.{max(dec, 1)}f", **kw))
    c1, c2, c3 = st.container(key="set_foot").columns([1, 1, 1])
    if c1.button("Defaults", width="stretch", disabled=new == base and cur == base, help="Every input back to the script's own, at once."):
        ss.inputs = dict(base)
        _mine(PREFS_KEY)
        for k in list(ss.keys()):
            if str(k).startswith("set_"):
                del ss[k]
        notify("Settings restored to the script's defaults.", "ok")
        st.rerun()
    if c2.button("Cancel", width="stretch", help="Close, and keep the inputs as they were."):
        st.rerun()
    if c3.button("Apply", type="primary", width="stretch", help="Draw the charts and the desk again on these inputs."):
        changed = sum(new[k] != cur[k] for k in new)
        ss.inputs = new
        _mine(PREFS_KEY)
        notify(f"Settings applied: {say.count(changed, 'input')} changed." if changed else "No settings changed.", "ok" if changed else "info")
        st.rerun()


# ── symbol search, as TradingView's: what was typed, against Yahoo's names and tickers ──
SEARCH_KINDS = ["All", "Stocks", "Funds", "Indices", "Futures", "Forex", "Crypto"]


def _open(symbol: str) -> None:
    ss.symbol = symbol
    st.rerun()


@dialog("Symbol search", width="large")
def search_dialog():
    q = st.text_input("Search", key="srch_q", placeholder="Name, ticker or formula: reliance, apple, GOLD / SILVER",
                      label_visibility="collapsed", help="Part of a name, or a ticker.")
    kind = st.segmented_control("Kind", SEARCH_KINDS, key="srch_kind", label_visibility="collapsed",
                                on_change=theme.one_stays("srch_kind", "All"))
    q = (q or "").strip()
    if not q:
        st.markdown("**From the watchlist**")
        # buttons sized to their tickers, wrapping as the width allows: four fixed columns broke "NIFTY_MICROCAP250"
        # letter by letter on a phone
        with st.container(horizontal=True, gap="small", key="srch_quick"):
            for row in [w for w in D.watchlist() if w[4] != "ETFs"][:24]:
                if st.button(row[0], key=f"srch_w_{row[0]}", help=row[3], width="content"):
                    _open(row[0])
        return
    hits = load_search(q)
    if kind and kind != "All":
        hits = [h for h in hits if h["kind"] == kind]
    if not hits:
        K.box(f"Nothing is found for “{q}”" + (f" among {kind.lower()}" if kind and kind != "All" else "") +
              ". Try a shorter name, or a Yahoo ticker such as RELIANCE.NS, AAPL or GC=F.")
        return
    with st.container(key="srch_hits"):
        for k, h in enumerate(hits):
            c1, c2, c3 = st.columns([5, 1.25, 0.45], vertical_alignment="center")
            if c3.button("", icon=":material/add:", key=f"srch_use_{k}", help=f"Use {h['symbol']} in a formula"):
                ss.pal_seed = [str(time.time_ns()), f"({D.formula_name(h['symbol'])})" if F.is_(h["symbol"]) else h["symbol"]]
                st.rerun()
            if c1.button(f"**{h['ticker']}** · {h['name']}", key=f"srch_{k}", width="stretch", help=f"Open {h['symbol']}"):
                _open(h["symbol"])
            c2.markdown(f'<div class="srch-meta">{H.escape(h["exchange"])} · {H.escape(h["kind"])}</div>', unsafe_allow_html=True)


# ── compare: other symbols drawn on this chart, rebased to it at the left edge of the view ──
COMPARE_COLORS = ["#FF6D00", "#AB47BC", "#00897B", "#E91E63"]


@dialog("Compare symbols", width="large")
def compare_dialog():
    K.box("Draw up to four symbols on this chart. Each line starts at this chart's price at the left edge of the view, so the lines show who has done "
          "better since. The lines of text on the chart give each one's change across the view, and its lead or lag.")
    for k, sym in enumerate(list(ss.compare)):
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        why = ss.get("cmp_why", {}).get(sym)
        c1.markdown(f'<span class="cmp-dot" style="background:{COMPARE_COLORS[k % 4]}"></span> **{H.escape(sym)}**' +
                    (f' <span class="cmp-why">{H.escape(why)}</span>' if why else ""), unsafe_allow_html=True)
        if c2.button("", icon=":material/close:", key=f"cmp_rm_{k}", help=f"Stop comparing {sym}"):
            ss.compare = [x for x in ss.compare if x != sym]
            _mine(LAYOUT_KEY)
            st.rerun()
    if len(ss.compare) < 4:
        v = st.text_input("Add a symbol", key="cmp_in", placeholder="GOLD, SPX, NSE:TCS, AAPL",
                          help="A name or a ticker, then Enter. The buttons below add the common ones.")
        quick = [w for w in ("NIFTY", "BANKNIFTY", "CNXMIDCAP", "GOLD", "SPX", "BTCUSD", "USDINR") if w not in ss.compare]
        # a row that wraps, each symbol a whole button: seven columns of a 500px dialog broke them letter by letter
        with st.container(horizontal=True, gap="small", key="cmp_quick"):
            for w in quick:
                if st.button(w, key=f"cmp_q_{w}", width="content"):
                    v = w
        if v and v.strip():
            sym = _exact(v)
            if not sym:
                pass                       # said already
            elif D.resolve(sym)[1] == D.resolve(ss.symbol)[1]:
                K.box("That is the chart itself.")
            elif D.resolve(sym)[1] in [D.resolve(x)[1] for x in ss.compare]:
                K.box(f"{sym} is already on the chart.")
            else:
                ss.compare = ss.compare + [sym]
                _mine(LAYOUT_KEY)
                st.rerun()
    if ss.compare and st.button("Remove all", key="cmp_clear"):
        ss.compare = []
        _mine(LAYOUT_KEY)
        st.rerun()


def _toggle_mine(sym: str, desc: str) -> None:
    _sync_lists()                        # another tab may have changed it since this page was drawn
    if ss.mylist is None and not ss.ws_id:
        notify("My list is still loading. Try again in a moment.", "info")
        return
    mine = list(ss.mylist or [])
    if any(m["s"] == sym for m in mine):
        _set_mine([m for m in mine if m["s"] != sym])
        notify(f"{sym} removed from My list.", "info")
    else:
        _set_mine([{"s": sym, "d": desc}] + mine)
        notify(f"{sym} added to My list, at the top of the watchlist.", "ok")


flush_notes()


def refresh_data() -> None:
    usage.event("session", "reset", by="Refresh")
    for f in (load_bars, load_daily, yahoo_daily, load_avail, load_quotes, load_intrabars, load_actions, load_news):
        f.clear()
    ahead().clear()
    KT.forget()
    ss.refreshed = True          # told at the end of the run, once the new data is in, not as the reload starts
    ss.refresh_n = ss.get("refresh_n", 0) + 1


if ss.pop("kite_moved", False):
    for f_ in (load_bars, load_daily, yahoo_daily, load_avail, load_quotes, load_intrabars, load_search, typed):
        f_.clear()
    notify("Kite is connected: prices are live." if KITE else "Kite is not connected: prices are Yahoo's, delayed, where Yahoo has the symbol.", "ok" if KITE else "warn")


# ── the workspace: what this browser keeps, kept beyond it ─────────────────
LAYOUT_KEY, ALERTS_KEY, MINE_KEY = "anumaan.layout.v1", "anumaan.alerts.v1", "anumaan.watchlist.mine"
PREFS_KEY = "anumaan.prefs.v1"                # Slate or Paper, the Volume toggle, the Settings panel
PAGE_KEYS = (LAYOUT_KEY, ALERTS_KEY, PREFS_KEY)   # kept by the page, not the browser
DEFAULT_PREFS = {"look": "Slate", "volume": True, "inputs": P.Inputs().as_dict()}
LAYOUTS = {   # the charts in each column, top to bottom; a column of two splits the height
    "1": ("One chart", ":material/crop_square:", [[0]]),
    "2": ("Two, side by side", ":material/view_column_2:", [[0], [1]]),
    "2v": ("Two, stacked", ":material/view_agenda:", [[0, 1]]),
    "3": ("Three", ":material/view_quilt:", [[0], [1, 2]]),
    "4": ("Four", ":material/grid_view:", [[0, 2], [1, 3]]),
}


def _pane() -> dict:
    """The active chart as the layout keeps it: its symbol, interval and compared symbols."""
    return {"s": ss.symbol, "tf": ss.tf, "c": list(ss.compare)}


def _open_pane(i: int) -> None:
    ss.active = i
    p_ = ss.panes[i]
    ss.symbol, ss.tf, ss.compare = p_["s"], p_["tf"], list(p_.get("c") or [])


def n_panes() -> int:
    return sum(len(c) for c in LAYOUTS[ss.layout][2])


def _wsjson(docs: dict, key: str):
    d = docs.get(key)
    try:
        return json.loads(d["v"]) if d and d.get("v") is not None else None
    except (ValueError, TypeError):
        return None


def ws_put(key: str, obj) -> None:
    """A write the page makes (layout, alerts): to the store now, or with the browser's copy once its key is known."""
    d = {key: {"v": json.dumps(obj, separators=(",", ":")), "t": SX.now_ms()}}
    if not ss.ws_id:
        ss.ws_pending = {**ss.ws_pending, **d}
        return
    try:
        ss.ws_docs = STORE.save(ss.ws_id, d)
        ss.ws_error = None
    except Exception as exc:  # noqa: BLE001 - the page carries on; the dialog says why
        _unsaved(exc)


def _unsaved(exc: Exception) -> None:
    ss.ws_error = say.unsaved(exc)
    usage.event("save", "failed", "workspace", why=f"{type(exc).__name__}: {exc}", instead="the browser's own copy")


def _layout_doc() -> dict:
    return {"layout": ss.layout, "panes": ss.panes, "active": ss.active, "sync": ss.sync}


def _held(key: str, doc) -> bool:
    """Before the browser has said which workspace it holds (a page that has just loaded or rejoined), a change you
    made is held as pending: when the workspace arrives it is newer than the workspace's copy and is kept, not
    replaced by it. A value the page merely started with is not: the workspace's copy wins over a default. True if
    there is no workspace key yet (nothing more to do)."""
    if ss.ws_id:
        return False
    if key in ss.get("ws_mine", ()):
        ws_put(key, doc)
    return True


def _mine(key: str) -> None:
    """Mark a page key as changed by you (see _held)."""
    ss.ws_mine = set(ss.get("ws_mine", ())) | {key}


def _save_layout() -> None:
    doc = _layout_doc()
    if _held(LAYOUT_KEY, doc):
        return
    if doc != ss.get("layout_saved"):
        ss.layout_saved = json.loads(json.dumps(doc))
        ws_put(LAYOUT_KEY, doc)


def _prefs_doc() -> dict:
    return {"look": ss.appearance, "volume": bool(ss.volume), "inputs": dict(ss.inputs)}


def _save_prefs() -> None:
    """The theme, the Volume toggle and the Settings panel, kept with the layout so a new session (a page left in the
    background, a reload, another device) opens as you left it. Left unwritten while they are the defaults and the
    workspace holds none, so a visitor who changes nothing adds nothing."""
    doc = _prefs_doc()
    if _held(PREFS_KEY, doc) or doc == ss.get("prefs_saved"):
        return
    ss.prefs_saved = json.loads(json.dumps(doc))
    if doc == DEFAULT_PREFS and PREFS_KEY not in (ss.ws_docs or {}):
        return
    ws_put(PREFS_KEY, doc)


def _prefs_from(doc) -> dict | None:
    """A stored prefs document, checked: a known theme, a boolean, and only the Settings the script has, each of its
    own type (a number within its type; anything else keeps the current value)."""
    if not isinstance(doc, dict):
        return None
    cur = _prefs_doc()
    # "look", not the "appearance" of before 1.34.0: that said Paper for everyone who had changed anything at all.
    ap = doc.get("look") if doc.get("look") in ("Paper", "Slate") else cur["look"]
    vol = doc.get("volume") if isinstance(doc.get("volume"), bool) else cur["volume"]
    inputs = dict(cur["inputs"])
    for k, v in (doc.get("inputs") or {}).items() if isinstance(doc.get("inputs"), dict) else ():
        d = DEFAULT_PREFS["inputs"].get(k)
        if d is None:
            continue
        if isinstance(d, bool):
            ok = isinstance(v, bool)
        elif isinstance(d, (int, float)):
            ok = isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
            v = type(d)(v) if ok else v
        else:
            ok = isinstance(v, str)
        if ok:
            inputs[k] = v
    return {"look": ap, "volume": vol, "inputs": inputs}


def _activate(i: int) -> None:
    """Make chart i the active one: the toolbar, the watchlist and the desk now speak of it."""
    ss.panes[ss.active] = _pane()
    # with the symbol or the interval synced, the chart clicked is already showing the active chart's
    ss.panes[i] = {**ss.panes[i], **({"s": ss.symbol} if ss.sync["symbol"] else {}), **({"tf": ss.tf} if ss.sync["interval"] else {})}
    _open_pane(i)


def _clean_compare(items) -> list[str]:
    return list(dict.fromkeys(s for x in (items if isinstance(items, list) else []) if (s := D.clean_symbol(x))))[:4]


def _clean_mine(items) -> list[dict]:
    """My list as the browser or the workspace holds it, its symbols cleaned (they can come from someone else's workspace)."""
    return [{"s": D.clean_symbol(m["s"]), "d": str(m.get("d") or "")[:80]} for m in items or [] if isinstance(m, dict) and D.clean_symbol(m.get("s"))]


def _clean_alerts(items) -> list[dict]:
    return [a for a in items or [] if isinstance(a, dict) and a.get("t") and a.get("id") and a.get("op") in ("above", "below")
            and isinstance(a.get("px"), (int, float))]


def _set_mine(items: list[dict]) -> None:
    ss.mylist = items
    ws_put(MINE_KEY, items)


def _sync_lists() -> bool:
    """Take My list and the alerts as the workspace holds them now. Both are kept as one value each, so a page drawn
    before another tab or device changed them would write its old copy over the change. True if anything was new."""
    if not ss.ws_id or ss.ws_error:
        return False
    try:
        docs = STORE.load(ss.ws_id)
    except Exception:  # noqa: BLE001 - the page keeps what it has
        return False
    changed = False
    al = _wsjson(docs, ALERTS_KEY)
    if isinstance(al, list) and (al := _clean_alerts(al)) != ss.alerts:
        armed = {a["id"] for a in ss.alerts if not a.get("hit")}
        for a in al:
            if a.get("hit") and a["id"] in armed:       # it fired on another page: say so here too
                _announce(a)
        ss.alerts, changed = al, True
    mine = _wsjson(docs, MINE_KEY)
    if isinstance(mine, list) and (mine := _clean_mine(mine)) != ss.mylist:
        ss.mylist, changed = mine, True
    return changed


def _adopt(docs: dict) -> bool:
    """Take the workspace's layout, alerts and My list into the page. True if the page has to be drawn again."""
    changed = False
    lay = _wsjson(docs, LAYOUT_KEY)
    if isinstance(lay, dict) and lay.get("layout") in LAYOUTS:
        panes = [{"s": D.clean_symbol(p_["s"]), "tf": p_["tf"], "c": _clean_compare(p_.get("c"))} for p_ in (lay.get("panes") or [])
                 if isinstance(p_, dict) and D.clean_symbol(p_.get("s")) and p_.get("tf") in D.TIMEFRAMES][:4]
        panes += ss.panes[len(panes):4]
        sync = {**ss.sync, **{k: bool(v) for k, v in (lay.get("sync") or {}).items() if k in ss.sync}}
        new = {"layout": lay["layout"], "panes": panes, "active": min(max(int(lay.get("active") or 0), 0), 3), "sync": sync}
        if new != _layout_doc():
            ss.layout, ss.panes, ss.sync = new["layout"], panes, sync
            ss.active = min(new["active"], n_panes() - 1)
            if ss.get("url_symbol"):               # a link's symbol wins: it goes into the active chart
                ss.compare = list(ss.panes[ss.active]["c"])
                ss.panes[ss.active] = _pane()
            else:
                _open_pane(ss.active)
            changed = True
        ss.layout_saved = json.loads(json.dumps(_layout_doc()))
    pr = _prefs_from(_wsjson(docs, PREFS_KEY))
    if pr is not None:
        if pr != _prefs_doc():
            ss.appearance, ss.volume, ss.inputs = pr["look"], pr["volume"], pr["inputs"]
            for k in [k for k in ss.keys() if str(k).startswith("set_")]:
                del ss[k]                          # the Settings dialog's fields: drawn again from the new values
            changed = True
        ss.prefs_saved = json.loads(json.dumps(_prefs_doc()))
    al = _wsjson(docs, ALERTS_KEY)
    if isinstance(al, list) and (al := _clean_alerts(al)) != ss.alerts:
        ss.alerts, changed = al, True
    mine = _wsjson(docs, MINE_KEY)
    if isinstance(mine, list) and (mine := _clean_mine(mine)) != ss.mylist:
        ss.mylist, changed = mine, True
    return changed


def _hello(ws: str, local: dict) -> bool:
    """The browser's first word: its key and every stamped key it holds. Merge both ways; True if the page must be
    drawn again (the workspace held newer copies of what is on screen, or a layout, alerts or My list)."""
    joined = bool(ss.ws_id) and ss.ws_id != ws
    again = ss.ws_id == ws           # the bridge repeats its hello until it is answered
    ss.ws_id, ss.ws_use, ss.ws_pinned = ws, None, {}
    if joined:                       # what is not the workspace's already goes into it: the layout and settings too, if it has none
        ss.layout_saved = ss.prefs_saved = None
    try:
        server = STORE.load(ws)
        mine = SX.merge(local, ss.ws_pending)
        # The later write wins, key by key; but an alert set before the workspace was known, or the lists of a browser
        # joining another workspace, are added to what is there. The later list alone would drop the other's.
        if joined or ALERTS_KEY in ss.ws_pending:
            had = _clean_alerts(_wsjson(server, ALERTS_KEY))
            add = [a for a in ss.alerts if a["id"] not in {x["id"] for x in had}]
            mine.pop(ALERTS_KEY, None)
            if add:
                mine[ALERTS_KEY] = {"v": json.dumps(had + add, separators=(",", ":")), "t": SX.now_ms()}
        if joined and ss.mylist:
            had = _clean_mine(_wsjson(server, MINE_KEY))
            add = [m for m in ss.mylist if m["s"] not in {x["s"] for x in had}]
            mine.pop(MINE_KEY, None)
            if add:
                mine[MINE_KEY] = {"v": json.dumps(had + add, separators=(",", ":")), "t": SX.now_ms()}
        ss.ws_pending, ss.ws_mine = {}, set()
        up = SX.newer(mine, server)
        ss.ws_docs = STORE.save(ws, up) if up else server
        ss.ws_error = None
    except Exception as exc:  # noqa: BLE001 - the browser keeps working on its own copy
        ss.ws_docs = local
        _unsaved(exc)
    ss.ws_local = {k: d["t"] for k, d in local.items()}
    give = SX.newer(ss.ws_docs, local)
    browser = {k: d for k, d in give.items() if k not in PAGE_KEYS}
    if browser:
        ss.ws_apply, ss.ws_apply_seq = browser, ss.ws_apply_seq + 1
    if again:                        # this page has its layout: what is newer there is another tab's, and stays there
        give.pop(LAYOUT_KEY, None)
    adopted = _adopt(give)
    ss.url_symbol = False
    if not ss.get("layout_saved"):
        _save_layout()
    if not ss.get("prefs_saved"):
        _save_prefs()
    return adopted or any(k.startswith(("anumaan.draw.", "anumaan.studies", "anumaan.chart.")) for k in browser)


def _restore(got: dict) -> None:
    """Write an export's keys over the workspace's, as if made now, and hand them to the browser and the page."""
    now = SX.now_ms()
    docs = {k: {"v": d["v"], "t": now} for k, d in got.items()}
    try:
        ss.ws_docs, ss.ws_error = STORE.save(ss.ws_id, docs), None
    except Exception as exc:  # noqa: BLE001
        _unsaved(exc)
        notify(f"The export was not restored. {say.unsaved(exc)}", "error")
        return
    ss.ws_pinned = {}
    ss.ws_apply, ss.ws_apply_seq = {k: d for k, d in docs.items() if k not in PAGE_KEYS}, ss.ws_apply_seq + 1
    _adopt(docs)
    notify("Workspace restored from the export.", "ok")
    usage.event("save", "ok", "workspace restored from an export", keys=len(docs))


def _find(text: str) -> bool:
    """Open what was typed, whatever it is; True if the page has something new to say."""
    try:
        sym = typed(text) if D.clean_symbol(text) else None
    except F.FormulaError as e:
        notify(f"“{_plain(D.clean_symbol(text))}” cannot be read: {e}.", "error")
        return True
    if sym:
        ss.symbol = sym
    elif D.clean_symbol(text):
        known = text.strip().upper().split(":")[-1] in D.UNAVAILABLE
        notify(D.hint(text) if known else f"Nothing found for “{D.clean_symbol(text)}”. Try the company's name, or a Yahoo ticker such as GC=F.", "error")
    return bool(D.clean_symbol(text))


def _address_is(symbol: str, tf: str) -> None:
    """The browser's address already names this chart (Back or Forward put it there). The run still holds the address it had
    before, and writing the difference would add a new entry to the history, so the next Back would go nowhere.
    Streamlit has no public call for it (1.52.2, which this app pins); without it, only that second Back is lost."""
    try:
        from urllib.parse import urlencode
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        ctx = get_script_run_ctx()
        with ctx.session_state.query_params() as qp:
            qp.set_with_no_forward_msg("symbol", symbol)
            qp.set_with_no_forward_msg("tf", tf)
        ctx.query_string = urlencode({"symbol": symbol, "tf": tf})
    except Exception:  # noqa: BLE001
        pass


def _on_bridge(msg: dict) -> None:
    """An envelope from the bridge: the hello until handled, the keys changed since, and the charts' requests - all
    that is unacknowledged, so handling one twice is harmless (requests are numbered and done once)."""
    ws = msg.get("id")
    if not SX.valid_id(ws):
        return
    again = False
    local = SX.clean(msg.get("docs"))
    if isinstance(msg.get("hello"), dict):
        again = _hello(ws, SX.merge(SX.clean(msg["hello"]), local))
    elif ws == ss.ws_id and local:
        try:
            ss.ws_docs = STORE.save(ws, local)
            ss.ws_error = None
        except Exception as exc:  # noqa: BLE001
            _unsaved(exc)
        ss.ws_local.update({k: d["t"] for k, d in local.items()})
        if MINE_KEY in local:                  # My list, changed in another tab of this browser
            again = _sync_lists()
    seen = ss.setdefault("cmd_seen", [])
    for c in msg.get("cmds") or []:
        if not isinstance(c, dict) or c.get("n") in seen:
            continue
        seen.append(c.get("n"))
        if c.get("cmd") == "activate":
            i = c.get("pane")
            if isinstance(i, int) and 0 <= i < n_panes() and i != ss.active and ss.layout != "1":
                _activate(i)
                again = True
        elif c.get("cmd") == "open" and D.clean_symbol(c.get("symbol")):
            ss.symbol, again = D.clean_symbol(c["symbol"]), True
        elif c.get("cmd") == "goto" and D.clean_symbol(c.get("symbol")):      # the browser's Back and Forward
            ss.symbol = D.clean_symbol(c["symbol"])
            ss.tf = c["tf"] if c.get("tf") in D.TIMEFRAMES else ss.tf
            _address_is(ss.symbol, ss.tf)
            again = True
        elif c.get("cmd") == "find":
            again = _find(str(c.get("q") or "")) or again
        elif c.get("cmd") == "refresh":              # the chart asks, while its market is open and nobody is at work on it
            tk_ = D.resolve(ss.symbol)[1]
            load_bars.clear(tk_, ss.tf)
            for t_ in F.legs(tk_) if F.is_(tk_) else (tk_,):
                for k_ in (D.FORMULA_FROM_YAHOO.get(ss.tf, "D"), "D") if F.is_(tk_) else ():
                    load_bars.clear(t_, k_)
                load_daily.clear(t_)
                yahoo_daily.clear(t_)
            again = True
        elif c.get("cmd") == "source":               # Kite was lost: drawn again on Yahoo's prices
            again = again or KT.on() != KITE
        elif c.get("cmd") == "alerts":               # a live price went through an armed alert's: checked now, not at the next minute
            load_quotes.clear()
            check_alerts(c.get("hits"))
            again = True
        elif c.get("cmd") == "alert" and isinstance(c.get("px"), (int, float)) and c.get("ticker"):
            add_alert(str(c.get("symbol") or c["ticker"]), str(c["ticker"]), float(c["px"]))
            again = True
    ss.cmd_seen = seen[-50:]
    if again and not ss.get("dialog_open"):
        st.rerun(scope="app")
    # with a dialog open the new state is already in the session: it shows when the dialog closes (Apply, Cancel or
    # dismissing it all rerun the page), and what the dialog applies wins


def shown(i: int) -> tuple[str, str]:
    """(symbol, interval) chart i shows, with the sync applied."""
    if i == ss.active:
        return ss.symbol, ss.tf
    return ss.symbol if ss.sync["symbol"] else ss.panes[i]["s"], ss.tf if ss.sync["interval"] else ss.panes[i]["tf"]


def _short_way(symbol: str) -> str:
    """The chart's symbol as somebody would type it, for the search to start a formula from or to change one: without MCX: where the
    name alone says it, and GOLD, not GC=F."""
    t = D.resolve(symbol)[1]
    said = lambda x, own: next((s for s in (next((w[0] for w in D.WATCHLIST if w[1] == x), ""), own.replace("MCX:", "")) if s and D.resolve(s)[1] == D.resolve(own)[1]), own)      # noqa: E731
    return F.write(F.replace(F.tree(t), lambda x: said(x, x))) if F.is_(t) else said(t, symbol)


@st.fragment
def bridge_fragment() -> None:
    """The bridge's messages, handled before it is drawn again with the acknowledgement (a fragment: a push from the
    browser reruns only this, not the page)."""
    msg = ss.get("bridge")
    if isinstance(msg, dict) and msg.get("nonce") is not None and msg.get("nonce") != ss.ws_ack:
        ss.ws_ack = msg["nonce"]
        _on_bridge(msg)
    mine = [[m["s"], D.resolve(m["s"])[0], m.get("d") or m["s"], "My list"] for m in ss.mylist or []]
    known = {w[1] for w in D.watchlist()}
    nav = {"run": ss.get("run_n", 0), "lists": LISTS.version, "tf": ss.tf, "now": _short_way(ss.symbol), "sum": F.is_(D.resolve(ss.symbol)[1]), "most": F.MOST, "seed": ss.get("pal_seed"), "watch": mine + [[r, *known_as(r), "Recent"] for r in ss.recent if r not in known]
           + [[w[0], w[0], w[3], w[4]] for w in D.watchlist()]}
    seen_ = [D.resolve(shown(i)[0])[1] for i in range(n_panes())] + [D.resolve(x)[1] for p_ in ss.panes[:n_panes()] for x in p_.get("c") or []]
    watched = seen_ + [D.resolve(x)[1] for x in ss.compare] + [a["t"] for a in ss.alerts if not a.get("hit")] + [D.resolve(m["s"])[1] for m in ss.mylist or []] + list(known) + ss.recent
    K.bridge(live=LV.offer(ss.sess, D.resolve(ss.symbol)[1], watched, ss.alerts) if KITE else None, use=ss.ws_use, apply=ss.ws_apply or None, apply_seq=ss.ws_apply_seq, ack=ss.ws_ack, sess=ss.sess, nav=nav, notes=ss.get("alert_new") or [], key="bridge")


def chart_ws(ticker_: str) -> dict:
    """The workspace's copies of what a chart of ticker_ reads, where this browser lacks them or holds older ones. A copy
    handed over once is handed over the same each time, so a rerun does not reload the chart."""
    out = {}
    for k in (f"anumaan.draw.v1.{ticker_}", "anumaan.studies.v1", "anumaan.chart.type", "anumaan.chart.log.v2"):
        if k in ss.ws_pinned:
            out[k] = ss.ws_pinned[k]
            continue
        d = ss.ws_docs.get(k)
        if d and d["t"] > ss.ws_local.get(k, 0):
            ss.ws_pinned[k] = out[k] = d
    return out


# ── price alerts: checked on every run and once a minute while the page is open ──
def apx(x: float, tk: str = "") -> str:
    """A price as the watchlist prints it (engine/data.py, decimals_of)."""
    return f"{x:,.{D.decimals_of(tk, x)}f}"


def ist(ms: float) -> str:
    return f"{pd.Timestamp(ms, unit='ms', tz='UTC').tz_convert('Asia/Kolkata'):%d %b %H:%M} IST"


def _set_alerts(items: list[dict]) -> None:
    ss.alerts = items
    ws_put(ALERTS_KEY, items)


def _side(tk: str, px: float) -> str | None:
    """Which way price has to go to reach px: above or below; None if it is there already."""
    q_ = load_quotes((tk,)).get(tk)
    return "above" if not q_ or px > q_[0] else "below" if px < q_[0] else None


def add_alert(sym: str, tk: str, px: float, op: str | None = None, note: str = "") -> None:
    _sync_lists()
    op = op if op in ("above", "below") else _side(tk, px)
    if op is None:
        notify(f"{sym} is at {apx(px, tk)} now. Set the alert away from the last price.", "warn")
        return
    if any(a["t"] == tk and a["px"] == px and not a.get("hit") for a in ss.alerts):
        notify(f"There is already an alert on {sym} at {apx(px, tk)}.", "info")
        return
    a = {"id": SX.new_id()[:10], "s": sym, "t": tk, "op": op, "px": float(px), "note": note[:120], "made": SX.now_ms(), "hit": None}
    _set_alerts(ss.alerts + [a])
    notify(f"Alert set: {sym} {'crosses above' if op == 'above' else 'crosses below'} {apx(px, tk)}.", "ok")


def _plain(text: str) -> str:
    """Text a viewer wrote, for a page that reads markdown: shown letter for letter, never as bold, a link or mathematics."""
    return re.sub(r"([\\`*_{}\[\]()#|~$:<>])", r"\\\1", text)


def _announce(a: dict) -> None:
    """Say that an alert fired: a toast here, and a notification from the browser if this tab is not in front."""
    h_ = a["hit"]
    text = f"{a['s']} crossed {a['op']} {apx(a['px'], a['t'])}" + (f" on {ist(h_['ms'])}" if h_.get("past") else f" · last {apx(h_['px'], a['t'])}") + (
        f" · {a['note']}" if a.get("note") else "")
    notify(f"Alert: {_plain(text)}", "alert")
    ss.alert_new = (ss.get("alert_new") or [])[-4:] + [{"id": a["id"], "text": text, "ms": SX.now_ms()}]


@st.cache_resource(show_spinner=False)
def _past_bars() -> dict:
    """{ticker: (asked at, 5-minute bars)} for the symbols with alerts armed, fetched off the page's own time."""
    return {}


def _ask_past(tks: list[str]) -> None:
    import time
    kept, now = _past_bars(), time.monotonic()
    for t in [t for t, (asked, _) in list(kept.items()) if now - asked > 3600]:       # nobody has asked for an hour
        kept.pop(t, None)
    due = [t for t in tks if t not in kept or now - kept[t][0] > 300][:20]
    for t in due:
        kept[t] = (now, kept[t][1] if t in kept else None)

    def go() -> None:
        for t in due:
            try:
                b_ = D.fetch(t, D.TIMEFRAMES["5m"])[0]
                if F.is_(t):               # its highs and lows are worked out, not traded: only what it opened and closed at rings a bell
                    b_ = b_.assign(high=b_[["open", "close"]].max(axis=1), low=b_[["open", "close"]].min(axis=1))
                kept[t] = (now, b_)
            except Exception:  # noqa: BLE001 - the last price is still checked each minute
                pass
    if due:
        threading.Thread(target=go, daemon=True, name="anumaan-alerts").start()


def first_cross(bars, op: str, px: float, since_ms: float) -> int | None:
    """When a bar that began after since_ms first reached px (epoch ms), or None: what a check of the last price once a
    minute cannot see, a spike between two checks or a cross while no page was open."""
    if bars is None or not len(bars):
        return None
    b = bars[bars.index.as_unit("ns").asi8 >= since_ms * 1_000_000]
    b = b[b["high"] >= px] if op == "above" else b[b["low"] <= px]
    return int(b.index[0].timestamp() * 1000) if len(b) else None


def check_alerts(told: list | None = None) -> None:
    """told: [[alert, price]], the live trades that went through an alert's price. The price can be back before this runs."""
    rang = {h[0]: float(h[1]) for h in told or [] if isinstance(h, list) and len(h) == 2 and isinstance(h[1], (int, float))}
    armed = [a for a in ss.alerts if not a.get("hit")]
    if not armed:
        return
    _ask_past(sorted({a["t"] for a in armed}))
    past = _past_bars()
    q_ = load_quotes(tuple(sorted({a["t"] for a in armed})))
    fired = []
    for a in armed:
        lq = rang.get(a["id"], (q_.get(a["t"]) or (None,))[0])
        if lq is not None and ((a["op"] == "above" and lq >= a["px"]) or (a["op"] == "below" and lq <= a["px"])):
            a["hit"] = {"ms": SX.now_ms(), "px": lq}
            fired.append(a)
        elif (when := first_cross((past.get(a["t"]) or (0, None))[1], a["op"], a["px"], a.get("made") or SX.now_ms())) is not None:
            a["hit"] = {"ms": when, "px": a["px"], "past": True}
            fired.append(a)
    if fired:
        _set_alerts(list(ss.alerts))
        for a in fired:
            _announce(a)


@st.fragment(run_every=60)
def alerts_fragment() -> None:
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    before = [(a["id"], bool(a.get("hit"))) for a in ss.alerts]
    changed = _sync_lists()
    check_alerts()
    changed = changed or before != [(a["id"], bool(a.get("hit"))) for a in ss.alerts]
    if changed and get_script_run_ctx().fragment_ids_this_run and not ss.get("dialog_open"):
        st.rerun(scope="app")            # on the minute's check: the chart, the bell and the watchlist are drawn with it
    flush_notes()


def alerts_for(tk: str) -> list[dict]:
    return [{"px": a["px"], "op": a["op"], "hit": bool(a.get("hit"))} for a in ss.alerts if a["t"] == tk]


@dialog("Alerts", width="large")
def alerts_dialog():
    _sync_lists()
    K.box("Checked once a minute while the terminal is open in a tab. A cross that happened while it was closed is found when you open it again, "
          "from up to 60 days of 5-minute bars. A right-click on a chart, or a long press on its price scale, adds an alert at that price.")
    with st.container(horizontal=True, gap="small", vertical_alignment="center", key="al_browser"):
        st.button("Notify me outside this tab", icon=":material/notifications_active:", key="al_notify",
                  help="The browser asks once. Then an alert also shows as a notification when this tab is not in front.")
        K.box('<span class="an-notify-state"></span>', markup=True)          # said by the browser (ui/static/bridge/palette.js)
    if ss.alerts:
        for k, a in enumerate(list(ss.alerts)):
            c1, c2, c3 = st.columns([5, 1, 1], vertical_alignment="center")
            lq = (load_quotes((a["t"],)).get(a["t"]) or (None,))[0]
            state = f"fired {ist(a['hit']['ms'])} at {apx(a['hit']['px'], a['t'])}" if a.get("hit") else (
                f"armed · {abs(a['px'] / lq - 1):.2%} away" if lq else "armed")
            c1.markdown(f"**{H.escape(a['s'])}** {'↑ crosses above' if a['op'] == 'above' else '↓ crosses below'} "
                        f"**{apx(a['px'], a['t'])}** · <span class='srch-meta'>{state}{' · ' + H.escape(_plain(a['note'])) if a.get('note') else ''}</span>",
                        unsafe_allow_html=True)
            if a.get("hit") and c2.button("", icon=":material/restart_alt:", key=f"al_re_{k}", help="Arm it again, for the next cross from where price is now."):
                op_ = _side(a["t"], a["px"])
                if op_ is None:
                    notify(f"{a['s']} is at {apx(a['px'], a['t'])} now. Arm it again once price has moved away.", "warn")
                else:
                    _set_alerts([dict(x, hit=None, op=op_, made=SX.now_ms()) if x["id"] == a["id"] else x for x in ss.alerts])
                st.rerun()
            if c3.button("", icon=":material/delete:", key=f"al_rm_{k}", help="Remove this alert."):
                _set_alerts([x for x in ss.alerts if x["id"] != a["id"]])
                st.rerun()
        fired = [a["id"] for a in ss.alerts if a.get("hit")]
        if len(fired) > 1 and st.button(f"Remove the {len(fired)} that fired", key="al_rm_fired"):
            _set_alerts([x for x in ss.alerts if x["id"] not in fired])
            st.rerun()
    else:
        K.box("No alerts yet.")
    st.markdown("**New alert**")
    c1, c3 = st.columns(2)
    sym = c1.text_input("Symbol", value=ss.symbol, key="al_sym", help="Any symbol, not only the one on the chart.")
    sym = _exact(sym)
    tk_ = D.resolve(sym)[1] if sym else ""
    q_ = load_quotes((tk_,)).get(tk_) if tk_ else None
    al_key, al_dec = f"al_px_{tk_}", D.decimals_of(tk_, q_[0] if q_ else None)
    if al_key not in ss:                 # set here and not as value=: Streamlit warns on the page when a button below sets it too
        ss[al_key] = round(float(q_[0]), al_dec) if q_ else 0.0
    px = c3.number_input("Price", key=al_key, format=f"%.{al_dec}f", step=10.0 ** -al_dec if F.is_(tk_) else float((KT.instrument(tk_) or {}).get("tick") or 1) if KT.only(tk_) else 10.0 ** -al_dec if al_dec > 2 else 0.05 if tk_.endswith((".NS", ".BO")) else 0.01,
                         help="The alert fires when the price reaches this, from the side it is on now. The buttons below set it that far from the last price.")
    if q_:
        def _nudge(pct: float, k: str = al_key, last: float = float(q_[0]), dec: int = al_dec) -> None:
            ss[k] = round(last + abs(last) * pct / 100, dec)
        with st.container(horizontal=True, gap="small", key="al_quick"):
            for v in (-5, -2, -1, 1, 2, 5):
                st.button(f"{'+' if v > 0 else '−'}{abs(v)}%", key=f"al_q_{v}", on_click=_nudge, args=(v,), width="content")
    note = st.text_input("Note", key="al_note", placeholder="optional: why this level", help="Shown with the alert when it fires.")
    # which way it has to cross follows from where the price is: asked for as a choice, "above" the last price fired at once
    op = _side(tk_, px) if tk_ and (px > 0 or F.is_(tk_)) else None
    if q_:
        K.box(f"{sym.strip()} was last at {apx(q_[0], tk_)}. " + (f"The alert fires when it crosses {op} {apx(px, tk_)}, {abs(px - q_[0]) / (abs(q_[0]) or 1):.2%} away."
                                                                if op else "Set a price above or below that."))
    if st.button("Add alert", type="primary", disabled=not op):
        add_alert(sym.strip(), tk_, px, op, note)
        st.rerun()


@dialog("Chart layout", width="large")
def layout_dialog():
    keys = list(LAYOUTS)
    lay = st.segmented_control("Layout", keys, key="lay_pick", label_visibility="collapsed", on_change=theme.one_stays("lay_pick", ss.layout),
                               format_func=lambda k: f"{LAYOUTS[k][1]} {LAYOUTS[k][0]}")
    lay = lay or ss.layout
    n = sum(len(c) for c in LAYOUTS[lay][2])
    K.box("Each chart has its own symbol and interval. Click a chart to make it the active one: the toolbar, the "
          "watchlist and the desk below follow the active chart.")
    panes = [dict(p_) for p_ in ss.panes]
    panes[ss.active] = _pane()
    for i in range(n):
        c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
        panes[i]["s"] = c1.text_input(f"Chart {i + 1}" + (" · active" if i == ss.active else ""), value=panes[i]["s"], key=f"lay_s{i}",
                                       help="The symbol this chart shows, and beside it its interval.").strip() or panes[i]["s"]
        if panes[i]["s"] != ss.panes[i]["s"]:
            panes[i]["s"] = _exact(panes[i]["s"])
        panes[i]["tf"] = c2.selectbox("Interval", INTERVALS, index=INTERVALS.index(panes[i]["tf"]), key=f"lay_tf{i}", label_visibility="collapsed",
                                        help="This chart's interval.")
    st.markdown("**Sync between charts**")
    c = st.columns(4)
    sync = {"cross": c[0].toggle("Crosshair", value=ss.sync["cross"], key="lay_cross", help="A crosshair on one chart shows the same date on the others."),
            "range": c[1].toggle("Date range", value=ss.sync["range"], key="lay_range", help="Scrolling or zooming one chart moves the others to the same dates."),
            "symbol": c[2].toggle("Symbol", value=ss.sync["symbol"], key="lay_sym", help="Every chart shows the active chart's symbol (on its own interval): one symbol, several timeframes."),
            "interval": c[3].toggle("Interval", value=ss.sync["interval"], key="lay_int", help="Every chart shows the active chart's interval.")}
    if st.button("Apply", type="primary"):
        act = ss.active
        if act >= n:            # fewer charts: the one you are on stays, in the last place; the one it displaces waits in its old one
            panes[n - 1], panes[act], act = panes[act], panes[n - 1], n - 1
        ss.layout, ss.panes, ss.sync = lay, panes, sync
        _mine(LAYOUT_KEY)
        _open_pane(act)
        _save_layout()
        st.rerun()


@dialog("Workspace", width="large")
def workspace_dialog():
    stt = STORE.status(ss.ws_id)
    docs = ss.ws_docs or {}
    draws = sorted(k.split("anumaan.draw.v1.", 1)[1] for k, d in docs.items() if k.startswith("anumaan.draw.v1.") and d.get("v") not in (None, "[]"))
    studies = _wsjson(docs, "anumaan.studies.v1") or []
    if not ss.ws_id:
        K.box("Reading this browser's workspace: it takes a second or two after the page loads. Close this and open it again.")
    elif stt["repo"] and stt.get("held"):
        K.box(f"On this server only for now. It is saved to <b>{H.escape(stt['repo'])}</b> with your first change: a drawing, an indicator, an alert, "
              "a symbol in My list, a layout, the theme or a Settings input.", markup=True)
    elif stt["repo"]:
        when = (pd.Timestamp(stt["saved_at"], unit="s", tz="UTC").tz_convert("Asia/Kolkata").strftime("%H:%M:%S IST")
                if stt["saved_at"] else None)
        K.box(f"Kept in <b>{H.escape(stt['repo'])}</b> on GitHub: "
              + ("saving now." if stt["pending"] else f"last saved at {when}." if when else "up to date."), markup=True)
    else:
        K.box("Kept on this server only, and lost when the app is updated or moved. To keep it, name a GitHub repository in the app's secrets: "
              "<code>github_repo</code> and <code>github_token</code> under <code>[storage]</code>. Until then, Export below makes a copy.", "warn", markup=True)
    if stt.get("error") or ss.ws_error:
        K.box(ss.ws_error or say.store_trouble(stt["error"]), "error")
    K.kv_list([("Drawings", f"{len(draws)} {'symbol' if len(draws) == 1 else 'symbols'}" + (f" · {H.escape(', '.join(draws[:6]))}{'…' if len(draws) > 6 else ''}" if draws else "")),
               ("Indicators", str(len(studies))), ("My list", str(len(ss.mylist or []))),
               ("Layout", LAYOUTS[ss.layout][0]), ("Alerts", f"{sum(not a.get('hit') for a in ss.alerts)} armed of {len(ss.alerts)}")])
    st.markdown("**Open this workspace on another device**")
    K.box("The link below ends in your workspace's key. Anyone who has it can open and change the workspace, so keep it as you would a password. "
          "On the other device, open the link, or paste the key (the part after ws=) into the field under it.")
    if ss.ws_id:
        try:
            base = str(st.context.url).split("?")[0]
        except Exception:  # noqa: BLE001
            base = ""
        st.code(f"{base}?ws={ss.ws_id}" if base else ss.ws_id, language=None)
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    other = c1.text_input("Switch to a workspace key", key="ws_join", placeholder="26 letters and digits",
                          help="This browser's drawings, My list and alerts are added to the workspace you switch to. Where both hold the same thing, the later one is kept.")
    if c2.button("Switch", disabled=not SX.valid_id((other or "").strip().lower())):
        key_ = other.strip().lower()
        if key_ == ss.ws_id:
            K.box("This browser is already in that workspace.")
        elif not STORE.load(key_) and not STORE.status(key_)["error"]:
            K.box("No workspace has that key. Check it for a missing or mistyped character.", "warn")
        else:
            ss.ws_use = key_
            notify("Switching workspace. This browser's drawings, My list and alerts are added to it; where both hold the same thing, the later one is kept.", "info")
            st.rerun()
    c1, c2 = st.columns(2)
    if c1.button("Start a new workspace", help="A new key. What this browser holds goes with it; the old workspace stays as it was."):
        ss.ws_use = SX.new_id()
        st.rerun()
    whole = {"id": ss.ws_id, "docs": docs}      # read here: Streamlit writes the file outside this session, where ss does not answer
    c2.download_button("Export (JSON)", lambda: json.dumps(whole, indent=1), file_name="anumaan-workspace.json",
                       mime="application/json", disabled=not docs,
                       on_click=lambda: usage.event("export", "ok", "workspace as JSON", keys=len(docs)))
    up = st.file_uploader("Restore from an export", type="json", key="ws_import", help="Puts back everything the file holds, over what is here now. "
                          "What the file does not hold stays.")
    if up is not None:
        try:
            got = SX.clean({k: {**d, "t": 1} for k, d in (json.loads(up.getvalue()).get("docs") or {}).items() if isinstance(d, dict)})
        except (ValueError, AttributeError, UnicodeDecodeError):
            got = {}
        if not got:
            K.box("That file is not an export of a workspace. Choose one made with Export (JSON) here.", "error")
        else:
            n_dr = sum(k.startswith("anumaan.draw.v1.") and d["v"] not in (None, "[]") for k, d in got.items())
            has = [w for k, w in ((ALERTS_KEY, "alerts"), (MINE_KEY, "My list"), (LAYOUT_KEY, "layout"), (PREFS_KEY, "Settings"), ("anumaan.studies.v1", "indicators")) if k in got]
            K.box(f"It holds drawings on {say.count(n_dr, 'symbol')}" + (f", and your {', '.join(has)}" if has else "") +
                  ". Restoring replaces these here. Export first if you may want them back.", "warn")
            if st.button("Restore", type="primary", key="ws_restore", disabled=not ss.ws_id):
                _restore(got)
                st.rerun()
    st.markdown("**This device**")
    if auth.is_locked():
        K.box("Signing out asks for the password again on this device. The workspace stays as it is.")
        if st.button("Sign out", key="signout"):
            auth.sign_out()
            st.rerun()
    else:
        K.box("No password is set, so anyone who has this terminal's address can use it. To ask for one, set <code>password</code> under "
              "<code>[auth]</code> in the app's secrets.", "warn", markup=True)


class ChartRun:
    """One chart build as a family-console run, and the family's progress card.

    A rerun that draws the chart it has already traced (a toggle, the volume switch, a click that changes nothing)
    is a replay: no card and no trace, so the terminal prints a run when a chart is built and only then. A run that
    stops early (a fallback to D, a symbol Yahoo lacks, a failure) closes its step and says why; the next run traces
    the chart it falls back to.
    """

    def __init__(self) -> None:
        self.on, self.slot, self.fp = False, None, None

    def start(self, slot, fp, request: dict) -> None:
        self.slot, self.fp, self.on = slot, fp, ss.get("traced") != fp
        if self.on:
            console.header(f"{theme.PRODUCT.upper()} · Chart", f"v{theme.VERSION}")
            console.main_header("Request", request)
        self.since, self.what = time.perf_counter(), f"{fp[0]} {fp[1]}"

    def step(self, pct: int, label: str, detail: str = "") -> None:
        if self.on:
            if not ss.get("last_ran"):         # the first chart; after it the page stays put and a line at its top says it works
                theme.progress_bar(self.slot, pct, label, detail)
            console.begin_step(label, detail)

    def stop(self, why: str, status: str = "warn") -> None:
        if self.on:
            console.end_step(why, status)
            console.end_run("STOPPED" if status == "warn" else "FAILED")
            usage.event("run", "failed" if status == "fail" else "skipped", self.what, since=self.since, why=why)
            self.slot.empty()
            self.on = False

    def finish(self, card: dict, notes: list) -> None:
        if not self.on:
            return
        console.end_step()
        console.summary("Result", card)
        for kind, text in notes:
            (console.warning if kind == "warn" else console.info)(text)
        console.end_run()
        usage.event("run", "ok", self.what, since=self.since)
        self.slot.empty()
        ss.traced, self.on = self.fp, False


run = ChartRun()


# The bridge to the browser's workspace and the alerts' minute check: fragments, so a push from the browser or a check
# reruns only them. Drawn before anything can stop the run, so they are always there.
ss.run_n = ss.get("run_n", 0) + 1          # a run of the whole page: a window that was open is done with (bridge/palette.js, leave)
with _out_of_sight:
    bridge_fragment()
    alerts_fragment()
    adding_slot = st.empty()          # how far a long formula is; its card stands over the chart (adding)


def _join(yes: bool) -> None:
    if yes and SX.valid_id(ss.ws_ask):
        ss.ws_use = ss.ws_ask
    ss.ws_ask = None


if ss.ws_ask and ss.ws_ask == ss.ws_id:
    ss.ws_ask = None                  # the link of the workspace this browser is already in
if ss.ws_ask:
    with st.container(key="joinbox"):
        K.box("<b>This link opens a shared workspace.</b> If you join it, this browser switches to it, and your drawings, lists, layout and alerts "
              "here are added to it. Anyone with the link can then see and change them. Join only a link that is yours, or from someone you trust.",
              "warn", markup=True)
        c1, c2, _ = st.columns([1, 1, 4])
        c1.button("Join it", key="ws_yes", on_click=_join, args=(True,), width="stretch")
        c2.button("Keep mine", key="ws_no", type="primary", on_click=_join, args=(False,), width="stretch")

# ── symbol and what Yahoo has for it, before the toolbar draws ──────────────
# The interval control dims the intervals Yahoo has no bars for, so the symbol is checked first. A symbol with no
# data at all goes back to the last one that loaded, with a note saying why.
name, ticker, exchange, description = D.resolve(ss.symbol)
top = st.container(key="topbar")      # the command bar, filled once the data is in. A container keeps the last chart's bar
                                      # until then; an st.empty() went blank, and the page jumped up 52px at each change
progress_slot = st.empty()            # the progress card while a chart is built
changed = sum(v != P.Inputs().as_dict().get(k) for k, v in ss.inputs.items())
run.start(progress_slot, (ticker, ss.tf, tuple(sorted(ss.inputs.items())), ss.get("refresh_n", 0)),
          {"Symbol": f"{name} · {ticker}", "Interval": ss.tf,
           "Inputs": "the script's defaults" if not changed else f"{changed} changed from the script's defaults"})
SRC = "Kite" if KT.serves(ticker) else "Yahoo"       # whose bars this chart asks for
run.step(5, "Looking Up the Symbol", f"{name} · {ticker} · which intervals {SRC} has")
if run.on:                             # a new chart: its bars and the profile's are asked for while the intervals are checked
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    D.ask_intrabars(ticker, D.TIMEFRAMES[ss.tf], ss.inputs.get("vp_naked_age", 250))
    add_script_run_ctx(threading.Thread(target=_quietly, args=(load_bars, ticker, ss.tf), daemon=True), get_script_run_ctx()).start()
ss["_said_in"], _asked = None, time.monotonic()
_tell = (lambda: adding(adding_slot, ticker, _asked)) if F.is_(ticker) else None
try:
    avail = patiently(load_avail, ticker, tell=_tell)
except Exception:
    avail = {k: "" for k in INTERVALS}          # cannot tell: let the bars request decide
if all(avail.get(k) for k in INTERVALS) and not load_quotes(("^NSEI", "^GSPC", "BTC-USD")):     # nothing for any symbol: Yahoo did not answer, which says nothing of this one
    load_avail.clear(ticker)
    avail = {k: "" for k in INTERVALS}
if all(avail.values()):
    try:
        other = typed(ss.symbol)
    except F.FormulaError:
        other = None
    # a link or a saved layout can hold a plain name: RELIANCE is NSE:RELIANCE
    if other and D.resolve(other)[1] != ticker:
        run.stop(f"{ss.symbol} opens as {other}")
        ss.symbol = other
        st.rerun()
    if not ss.last_good and ticker != "^NSEI" and load_quotes(("^NSEI",)):      # nothing has loaded yet, and Yahoo answers
        ss.last_good = "NIFTY"
    if ss.last_good and D.resolve(ss.last_good)[1] != ticker:
        known = ss.symbol.strip().upper().split(":")[-1] in D.UNAVAILABLE or KT.only(ticker)
        gone = avail["D"].partition("Yahoo has no bars for ")[2]      # of a formula, the symbol that stops it
        notify((f"{D.name_of(gone)[0]} has no prices on Yahoo, and the formula needs every one of its symbols." if gone else D.hint(ss.symbol)) if F.is_(ticker) else f"{ss.symbol}: {D.hint(ss.symbol)}" if known else f"No data for {ss.symbol} on Yahoo. {D.hint(ss.symbol)}", "error")
        run.stop(f"no data for {ss.symbol} on Yahoo; back to {ss.last_good}")
        ss.symbol = ss.last_good
        st.rerun()
if avail.get(ss.tf) and not avail.get("D"):
    notify(f"{avail[ss.tf].replace(ticker, name)}. Showing daily bars.", "warn")
    ss.tf = "D"
ss.avail = avail
# Widget state follows the app's state, set before the widgets draw: a click on the selected segment no longer
# leaves the control with nothing selected, and a fallback to D shows on the control at once.
ss.tf_seg, ss.pane_seg, ss.ap_seg = ss.tf, ss.inputs["pane"], ss.appearance
ss.vol_seg = ["Volume"] if ss.volume else []

FORMULA_ = F.is_(ticker)

# ── toolbar ────────────────────────────────────────────────────────────────
def _set_symbol():
    v = (ss.get("sym_in") or "").strip()
    if v:
        _find(v)
        ss.sym_in = ""


def _set_tf():
    v = ss.tf_seg
    if not v or v == ss.tf:
        return
    why = (ss.get("avail") or {}).get(v)
    if why:
        notify(f"{why}.", "warn")
    else:
        ss.tf = v


def _set_pane():
    if ss.pane_seg:
        ss.inputs = {**ss.inputs, "pane": ss.pane_seg}
        _mine(PREFS_KEY)


def _set_appearance():
    if ss.ap_seg:
        ss.appearance = ss.ap_seg
        _mine(PREFS_KEY)


def _set_volume():
    ss.volume = "Volume" in (ss.vol_seg or [])
    _mine(PREFS_KEY)


with st.container(key="toolbar"):
    # Three groups, left to right: what you are looking at (symbol and its search, interval), how it is drawn (pane, volume), and the
    # app's own controls (refresh, the script's inputs, appearance) - pushed right by an empty spacer column.
    tcols = st.columns([1, 1, 1, 1, 1, 1, 1], gap="small", vertical_alignment="center")
    with tcols[0]:
        # the symbol field and its search, one joined control: type a ticker and press Enter, or search by name
        with st.container(horizontal=True, gap="small", key="tb_symbol", vertical_alignment="center"):
            st.text_input("Symbol", key="sym_in", placeholder=name if FORMULA_ else ss.symbol, label_visibility="collapsed", on_change=_set_symbol,
                          help="Type a symbol and press Enter.")
            if st.button("", icon=":material/search:", key="tb_search", help="Symbol search: any stock, fund, index, future, currency or "
                         "coin on Yahoo, by name or ticker. Or press / or start typing, anywhere on the page."):
                search_dialog()
    with tcols[1]:
        st.segmented_control("Interval", INTERVALS, key="tf_seg", label_visibility="collapsed", on_change=_set_tf)
        off = [i + 1 for i, k in enumerate(INTERVALS) if avail.get(k)]
        # the intervals Yahoo has no bars for: dimmed, and a click says why instead of loading nothing. Written each time, so that it keeps its place
        st.html("<style>" + (",".join(f".st-key-tf_seg button:nth-of-type({i})" for i in off) or ".st-key-none") +
                "{opacity:.38;text-decoration:line-through;text-decoration-thickness:1px}</style>")
    with tcols[2]:
        st.segmented_control("Pane", ["Surprise", "Proof"], key="pane_seg", label_visibility="collapsed", on_change=_set_pane)
    with tcols[3]:
        st.segmented_control("Volume", ["Volume"], selection_mode="multi", key="vol_seg", label_visibility="collapsed",
                             on_change=_set_volume)
    with tcols[5]:
        with st.container(horizontal=True, gap="small", key="tb_actions"):
            if st.button("", icon=":material/table_rows:", key="tb_board", help="Board: the script's reading of a whole list at once."):
                board_dialog()
            if st.button("", icon=":material/compare_arrows:", key="tb_compare",
                         help="Compare: draw other symbols on this chart" + (f". {len(ss.compare)} drawn now." if ss.compare else ".")):
                compare_dialog()
            if st.button("", icon=LAYOUTS[ss.layout][1], key="tb_layout",
                         help=f"Chart layout: {LAYOUTS[ss.layout][0].lower()}. One to four charts, each its own symbol and interval, and their crosshairs and dates can move together."):
                layout_dialog()
            armed = sum(not a.get("hit") for a in ss.alerts)
            if st.button(str(armed) if armed else "", icon=":material/notifications:", key="tb_alerts",
                         help=f"Alerts: {armed} armed." if armed else "Alerts: a price to watch, on any symbol."):
                alerts_dialog()
            ws_icon = ":material/cloud_done:" if ss.ws_id and STORE.remote and not ss.ws_error else ":material/cloud_off:" if ss.ws_error else ":material/cloud:"
            if st.button("", icon=ws_icon, key="tb_ws", help="Workspace: your drawings, indicators, layout, theme and Settings, My list and alerts, "
                         "saved and opened on any device" + (f". Kept in {STORE.remote.repo}." if STORE.remote else ". Kept on this server only.")):
                workspace_dialog()
            mine_now = any(m["s"] == ss.symbol for m in (ss.mylist or []))
            st.button("", icon=":material/bookmark_added:" if mine_now else ":material/bookmark_add:", key="tb_star",
                      on_click=_toggle_mine, args=(ss.symbol, description or ss.symbol),
                      help="Remove from My list." if mine_now else "Add to My list, at the top of the watchlist.")
            st.button("", icon=":material/refresh:", key="tb_refresh", on_click=refresh_data,
                      help="Load bars and quotes again now.")
            n_set = sum(v != DEFAULT_PREFS["inputs"].get(k) for k, v in ss.inputs.items())
            if st.button("Settings", icon=":material/tune:", key="tb_settings", help="Every input of the script, as the script words it."
                         + (f" {say.count(n_set, 'input')} changed from the default." if n_set else "")):
                for k in [k for k in ss.keys() if str(k).startswith("set_") and k != "set_foot"]:
                    del ss[k]                   # the fields open on what the chart runs on, not on a dialog that was cancelled
                settings_dialog()
    with tcols[6]:
        st.segmented_control("Appearance", ["Slate", "Paper"], key="ap_seg", label_visibility="collapsed", on_change=_set_appearance)

# ── compute ────────────────────────────────────────────────────────────────
tfo = D.TIMEFRAMES[ss.tf]
inp = P.Inputs(**ss.inputs)
dark_app = ss.appearance == "Slate"
dark = inp.theme == "Dark" or (inp.theme == "Auto" and dark_app)

run.step(15, "Loading Bars", f"{name} · {ss.tf} · up to {P.CALC_BARS:,} bars from {SRC}")
try:
    df, meta = patiently(load_bars, ticker, ss.tf, tell=_tell)
    err = ""
except Exception as exc:  # network, or Yahoo refusing the request
    df, meta, err = pd.DataFrame(), {}, f"{type(exc).__name__}: {exc}"
    err_said = say.trouble(exc)
adding_slot.empty()

SRC = "Kite" if meta.get("source") == "Kite" else "Yahoo"      # whose they are: Yahoo's where Kite failed
FORMULA = meta.get("formula")
if df is None or len(df) < 30:
    n_got = 0 if df is None else len(df)
    if not err and not n_got and not load_quotes(("^NSEI", "^GSPC", "BTC-USD")):     # an empty answer to everything is no answer
        err = "it answers nothing just now, for any symbol"
        err_said = "Yahoo answers nothing just now, for any symbol. Try again in a few minutes."
    if ss.tf != "D" and not err:
        # Too few bars on this interval (a short intraday history): fall back to the daily chart, and say so.
        notify((f"The symbols in {name} share {say.count(n_got, say.IV[ss.tf] + ' bar')}; the script needs 30. Showing daily bars." if F.is_(ticker) else
                f"{SRC} has {say.count(n_got, say.IV[ss.tf] + ' bar')} for {name}; the script needs 30. Showing daily bars."), "warn")
        run.stop(f"{n_got} bars on {ss.tf}, the script needs 30; showing D")
        ss.tf = "D"
        st.rerun()
    if ss.last_good and D.resolve(ss.last_good)[1] != ticker and not err:
        notify(f"{SRC} has {say.count(n_got, 'daily bar')} for {name}; the script needs 30. Back to {ss.last_good}.", "error")
        run.stop(f"{n_got} daily bars, the script needs 30; back to {ss.last_good}")
        ss.symbol = ss.last_good
        st.rerun()
    with top.container():
        K.command_bar(name=name, description=description or "—", price=None, change_pct=None, decimals=2, meta=[("Interval", ss.tf)],
                      status=("No data", "danger"))
    with st.container(key="nodata"):
        K.box(f"<b>No {say.IV[ss.tf]} chart for {H.escape(name)}.</b> "
              + (f"{H.escape(err_said)} No earlier copy of this chart is saved." if err else
                 (f"Yahoo has no data for {H.escape(ss.symbol)}. " if n_got == 0 else f"{SRC} has {say.count(n_got, 'bar')}; the script needs 30. ")
                 + H.escape(D.hint(ss.symbol)))
              + ("" if ss.tf in ("D", "W", "M") or SRC == "Kite" else " Yahoo keeps 7 days of 1-minute bars, 60 days of 5 to 30-minute bars and two years of hourly bars."),
              "error", markup=True)
        st.button("Try again", icon=":material/refresh:", on_click=refresh_data, key="retry")
    run.stop(err[:120] if err else f"{n_got} bars for {ss.symbol}; no chart", "fail")
    usage.page("Chart", _t0, failed=err[:120] or f"{n_got} bars")
    flush_notes()
    st.stop()

ss.last_good = ss.symbol
ss.panes[ss.active] = _pane()     # the active chart is what loaded
_save_layout()
_save_prefs()
full_name = meta.get("longName") or meta.get("shortName")
if ss.mylist and full_name:          # My list keeps the instrument's full name once a chart of it has loaded
    ss.mylist = [dict(m, d=full_name) if m["s"] == ss.symbol else m for m in ss.mylist]
if st.query_params.get("symbol") != ss.symbol or st.query_params.get("tf") != ss.tf:
    st.query_params.update(symbol=ss.symbol, tf=ss.tf)
if ticker not in ss.recent:
    ss.recent = ([ticker] + ss.recent)[:8]
mintick = D.mintick_of(meta, df)
decimals = D.decimals_of(ticker, float(df.close.iloc[-1]))
ss.names = {**ss.get("names", {}), ticker: full_name or ""} if (full_name := meta.get("longName") or meta.get("shortName")) else ss.get("names", {})
pal = palette(dark)


@st.cache_resource(ttl=600, show_spinner=False, max_entries=24)
def build_engine(bars: tuple, inputs: tuple, _df):
    """The script on these bars, once: a toggle, a theme or a return to the chart draws from the same run. Read only."""
    return P.run(_df, P.Inputs(**dict(inputs)))


@st.cache_resource(ttl=600, show_spinner=False, max_entries=24)
def build_drawing(bars: tuple, inputs: tuple, dark_: bool, dark_app_: bool, volume: bool, n_ib: int, _df, _e, _meta, _ib, mt: float, dec: int):
    """(profile, table rows, the chart's payload as it is sent: C.pack) for these bars and this appearance. Read only."""
    return LV.drawing(_df, _e, _meta, _ib, dict(inputs), bars[1], dark_, dark_app_, volume, mt, dec)


def live_of(d_, m_: dict, sec: int) -> dict:
    """What a chart needs to keep itself current: its last bar's start, its length and the session Yahoo gives (epoch seconds)."""
    r = (m_.get("currentTradingPeriod") or {}).get("regular") or {}
    try:
        s_ = [int(pd.Timestamp(r[k]).timestamp()) for k in ("start", "end")]
    except Exception:  # noqa: BLE001 - no trading hours: the chart waits for a click, as before
        s_ = None
    return dict(t=int(d_.index[-1].timestamp()), sec=sec, s=s_, sess=ss.sess, made=int(time.time()))


def kite_of(tk: str, tfk: str, m_: dict, cmp_: list) -> dict | None:
    """What a chart on Kite's prices needs to grow by itself: the session's hours on its clock, and how to have the script read again."""
    if m_.get("source") != "Kite" or not KITE:
        return None
    r = m_["currentTradingPeriod"]["regular"]
    at = lambda t: t.hour * 3600 + t.minute * 60      # noqa: E731
    return dict(a=at(r["start"]), z=at(r["end"]), read=LV.LINE.remember(dict(t=tk, tf=tfk, inputs=ss.inputs, dark=dark, app=dark_app, vol=ss.volume and not F.is_(tk), cmp=[c["t"] for c in cmp_])))


def engine_failed(stage: str, exc: Exception) -> None:
    """The script could not run on these bars: say so and step back (to D, else to the last symbol that ran) instead of
    leaving a traceback where the chart should be."""
    msg = f"Anumaan could not {stage} on {name}'s {say.bars(ss.tf)} ({type(exc).__name__}; the details are in the terminal's log)"
    run.stop(f"{type(exc).__name__}: {str(exc)[:120]}", "fail")
    if ss.tf != "D":
        notify(msg + ". Showing daily bars.", "error")
        ss.tf = "D"
        st.rerun()
    if ss.get("last_ran") and ss.last_ran != ss.symbol:
        notify(msg + f". Back to {ss.last_ran}.", "error")
        ss.symbol = ss.last_ran
        st.rerun()
    with top.container():
        K.command_bar(name=name, description=description or "—", price=None, change_pct=None, decimals=2, meta=[("Interval", ss.tf)],
                      status=("Error", "danger"))
    usage.page("Chart", _t0, failed=f"{type(exc).__name__}: {str(exc)[:120]}")
    K.box(f"{msg}. Try another symbol, or Defaults in Settings.", "error")
    flush_notes()
    st.stop()


# The desk's slow answers are asked for now, to arrive while the engine, the profile and the watchlist run.
if (meta.get("instrumentType") or "").upper() in ("EQUITY", "ETF", "MUTUALFUND"):
    ahead().start("fundamentals", ticker)
    if (meta.get("instrumentType") or "").upper() == "EQUITY":
        ahead().start("statements", ticker)

multi = ss.layout != "1"


def _warm(tk: str, tfk: str, age: int | None) -> None:
    try:
        d_, _ = load_bars(tk, tfk)
        if age is not None and not all(load_avail(tk).get(k) for k in ("1m", "5m", "1h")):
            load_intrabars(tk, tfk, age, len(d_), int(d_.index[-1].value))
    except Exception:  # noqa: BLE001 - asked again, and said, where it is drawn
        pass


# The other charts' bars and the compared symbols' are asked for together now, not one after another as they are drawn.
_todo = {(D.resolve(x)[1], ss.tf): None for x in ss.compare}
for i in range(n_panes()) if multi else ():
    if i != ss.active:
        s_, tf_i = shown(i)
        _todo.update({(D.resolve(x)[1], tf_i): None for x in ss.panes[i].get("c") or []})
        _todo[(D.resolve(s_)[1], tf_i)] = inp.vp_naked_age if inp.vp and inp.vp_intrabar else None
if _todo:
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
    _ctx = get_script_run_ctx()
    for (tk_, tf_i), age_ in _todo.items():
        warm_pool().submit(lambda a=(tk_, tf_i, age_): (add_script_run_ctx(ctx=_ctx), _warm(*a)))

run.step(35, "Running Anumaan", "risk forecast · cone · stops · exposure · tapes · alerts")
bars_id = (ticker, ss.tf, len(df), int(df.index[-1].value), float(df.close.iloc[-1]), float(df.close.iloc[0]), ss.get("refresh_n", 0))
try:
    e = build_engine(bars_id, tuple(sorted(ss.inputs.items())), df)
except Exception as exc:
    engine_failed("calculate", exc)
ib, ib_info = ({}, dict(pine_ltf=None, yf_ltf=None, bars_with_intrabars=0, volume_refilled=0))
ib_failed = False
no_intraday = all(avail.get(k) for k in ("1m", "5m", "1h"))     # a fund: daily bars only
run.step(65, "Building the Volume Profile", "where the volume traded, and its levels")
if inp.vp and inp.vp_intrabar and not no_intraday:
    try:
        ib, ib_info = load_intrabars(ticker, ss.tf, inp.vp_naked_age, len(df), int(df.index[-1].value))
    except Exception as exc:
        ib_failed = True
        usage.event("source", "failed", f"intrabars {ticker} {ss.tf}", once=True, why=f"{type(exc).__name__}: {exc}", instead="the bars' own ranges")
try:
    vp, rows, payload = build_drawing(bars_id, tuple(sorted(ss.inputs.items())), dark, dark_app, ss.volume and not F.is_(ticker), ib_info.get("bars_with_intrabars", 0),
                                      df, e, meta, ib, mintick, decimals)
except Exception as exc:
    engine_failed("draw its profile and table", exc)
ss.last_ran = ss.symbol
progress_slot.empty()              # before the chart is drawn, so the chart is drawn where it stays

# ── command bar ────────────────────────────────────────────────────────────
last, prev = float(df.close.iloc[-1]), float(df.close.iloc[-2])
intraday = tfo.sec < 86400
if intraday:
    # The header's change is against the previous session's close on every interval, not against the bar before.
    qd = load_quotes((ticker,)).get(ticker)
    if qd and (qd[0] - qd[1] > 0 or F.is_(ticker) and qd[0] != qd[1]):
        prev = qd[0] - qd[1]
ex_name = meta.get("fullExchangeName") or meta.get("exchangeName") or exchange
tz = meta.get("exchangeTimezoneName") or "UTC"
now = pd.Timestamp.now(tz=tz)
# Market state from Yahoo's current trading period: open while now is inside its regular session.
reg = (meta.get("currentTradingPeriod") or {}).get("regular") or {}
try:
    is_open = pd.Timestamp(reg["start"]) <= now <= pd.Timestamp(reg["end"])
except Exception:
    is_open = None
try:
    as_of = pd.Timestamp(meta["regularMarketTime"]).tz_convert(tz)
    as_of = None if pd.isna(as_of) else as_of           # a chart from the saved history has no quote time
except Exception:
    as_of = None
as_of_txt = "" if as_of is None else as_of.strftime("%d %b %H:%M %Z") if as_of.date() != now.date() else as_of.strftime("%H:%M %Z")
profile_txt = (f"the {ib_info.get('yf_ltf')} bars inside each one" if ib_info.get("bars_with_intrabars") else "each bar's own range") if inp.vp else ""


def day_facts(price: float | None = None) -> list[tuple[str, str]]:
    """The day's range, the year's and the day's volume, from daily bars whatever the chart's interval, and stretched to
    the price beside them, which is newer than the bars."""
    d = df if ss.tf == "D" else year_or_later(ticker)
    if d is None:
        return [("Day range", "—"), ("52-week range", "—")]
    if d.empty:
        return []
    yr, day = d[d.index > d.index[-1] - pd.DateOffset(years=1)], d.iloc[-1]
    near = [price] if price and abs(price / float(day.close) - 1) < 0.25 else []
    rng = lambda lo, hi: f"{min([lo, *near]):,.{decimals}f} – {max([hi, *near]):,.{decimals}f}".replace("-", "−")      # noqa: E731
    vol = float(day.volume) if day.volume == day.volume else 0.0
    return [("Day range", rng(float(day.low), float(day.high))), ("52-week range", rng(float(yr.low.min()), float(yr.high.max())))] + (
        [("Volume", PN._big(vol))] if vol > 0 else [])


@st.fragment(run_every=12 if F.is_(ticker) and len(F.legs(ticker)) > 6 else 60)
def header() -> None:
  """The command bar, on its own clock, with the watchlist's price (the market's own, whatever the last bar here closed at): the price and the market's state keep themselves current."""
  if KT.on(wait=0.0 if KITE else 3.0, again=True) != KITE:            # signed in or out meanwhile: the page is drawn again on the other prices
    st.rerun(scope="app")
  now, hq = pd.Timestamp.now(tz=tz), load_quotes((ticker,)).get(ticker)
  try:
    is_open_ = pd.Timestamp(reg["start"]) <= now <= pd.Timestamp(reg["end"])
    traded_today = as_of is not None and as_of.date() == now.date()
    market = ("Market open", "success") if is_open_ else ("Closing auction", "warning") if KITE and traded_today and KT.auction(ticker, now) else ("Market closed", "neutral")
  except Exception:  # noqa: BLE001 - Yahoo gave no trading hours
    market = None
  at = D.MARKET_TIME.get(ticker)
  seen = pd.Timestamp(at, unit="s", tz="UTC").tz_convert(tz) if at and hq else as_of
  as_of_txt = "" if seen is None else seen.strftime("%d %b %H:%M %Z") if seen.date() != now.date() else seen.strftime("%H:%M %Z")
  K.command_bar(
    name=name, description=meta.get("longName") or meta.get("shortName") or description, price=hq[0] if hq else last,
    change_pct=hq[2] if hq else (last - prev) / (abs(prev) or 1) * 100, decimals=decimals,
    meta=[("As of", as_of_txt), *day_facts(hq[0] if hq else None), ("Exchange", ex_name or "—"), ("Currency", meta.get("currency") or "")],
    status=market, ticker=ticker, notes=notices,
  )


# ── notices: what the viewer should know about this chart's data, while it holds ──
# Events (a fallback, a refresh, a bad symbol) are toasts; these are conditions of the chart in front of you.
notices = []
pt = meta.get("patched")
if pt and not intraday:
    days = ", ".join(f"{pd.Timestamp(d):%d %b}" for d in pt["sessions"])
    notices.append(("info", f"Yahoo's daily bars for {name} stop at {pd.Timestamp(pt['after']):%d %b}. The {days} session is built "
                            "from its hourly bars and closes at the exchange's official close"
                            + ("; Yahoo has no volume for it yet." if not (df["volume"].iloc[-len(pt["sessions"]):] > 0).any()
                               and (df["volume"] > 0).any() else ".")))
if meta.get("builtFrom") and not intraday:
    notices.append(("info", f"Yahoo keeps almost no daily bars for {name}: its {say.bars(ss.tf)} are built from its hourly bars, which "
                            f"start {df.index[0]:%d %b %Y}." + (f" The same share on NSE has its longer history. [open NSE:{D.name_of(twin)[0]}]" if (twin := LISTS.twin(ticker)) else "")))
if meta.get("filled") and not intraday:
    fl = [f"{pd.Timestamp(d):%d %b}" for d in meta["filled"][-4:]]
    notices.append(("info", f"Yahoo's daily bars for {name} are missing or wrong on {', '.join(fl)}: "
                            f"{'that session is' if len(meta['filled']) == 1 else 'those sessions are'} built from its hourly bars, so a close can differ from the exchange's by a "
                            "fraction of a percent."))
shown_bad = [d for d in meta.get("misprints") or [] if d >= df.index[0]] if not intraday else []
if shown_bad:
    notices.append(("info", f"Yahoo has a wrong price for {name} on {', '.join(f'{pd.Timestamp(d):%d %b %Y}' for d in shown_bad[:3])}"
                            + (f" and {len(shown_bad) - 3} more" if len(shown_bad) > 3 else "")
                            + ": far from the sessions on each side. Left out of the chart and of every reading."))
step = D.price_step(got[0]) if not intraday and ticker.endswith((".NS", ".BO")) and (got := or_none(load_bars, ticker, "D")) else None
if step:
    notices.append(("warn", f"{name} moved {'−' if step[1] < 0 else '+'}{abs(step[1]):.0%} in one session on {step[0]:%d %b %Y}, and Yahoo has not adjusted "
                            "for it: usually a demerger or a change of ratio, not a loss. The returns, risk, ranges and stops here count it as a move."))
if meta.get("kept") is not None:
    notices.append(("warn", f"Yahoo could not be reached for {name}: the chart is the saved history, to "
                            f"{pd.Timestamp(meta['kept']):%d %b %Y}. Refresh in a few minutes for the sessions since."))
if KT.LINK.state in ("signed out", "down") and (KT.only(ticker) or ticker.endswith((".NS", ".BO")) or ticker in KT.INDEX):
    as_is = "this chart stands at its last trade" if KT.only(ticker) else "prices are Yahoo's, delayed"
    notices.append(("info", f"Kite CLI is on this computer but not signed in, so {as_is}. In a command window run: kite auth login. "
                            "The page changes to live prices by itself within a minute or two." if KT.LINK.state == "signed out" else
                    f"Kite does not answer just now ({KT.LINK.why[:140]}), so {as_is}. The terminal keeps trying."))
if FORMULA:
    if FORMULA["mixed"]:
        notices.append(("warn", f"This formula adds prices in different money ({' and '.join(FORMULA['of']) or 'mixed units'}) as they stand. Multiply one by the rate to bring them together: "
                                "GOLD * USDINR is COMEX gold in rupees."))
    if FORMULA["apart"]:
        notices.append(("info", "Its symbols stop trading at different times. " + ("The chart has the hours they share." if intraday else
                                "Each daily bar puts their own closes together, though they were hours apart.")))
    if e["zero"]:
        notices.append(("info", PN.NO_PERCENT.format(name)))
sig_last = e["series"]["sig"][-1]
if sig_last != sig_last and not e["zero"]:
    n_day = len(got[0]) if ss.tf in ("W", "M") and (got := or_none(load_bars, ticker, "D")) else 0
    notices.append(("warn", f"Too few bars for Anumaan: its risk forecast needs {P.WARM + 1} and this {say.IV[ss.tf]} chart has {len(df)}, so there is "
                            "no cone, stop or exposure yet." + (f" The daily chart has enough: {n_day:,}." if n_day > P.WARM else "")))
# A feed that has fallen behind: while the market is open, the last bar should be recent.
if is_open:
    lag = now - df.index[-1].tz_convert(tz) if df.index.tz is not None else pd.Timedelta(0)
    allowed = pd.Timedelta(seconds=3 * tfo.sec) + pd.Timedelta(minutes=30) if intraday else pd.Timedelta(days=1)
    if (intraday and lag > allowed) or (not intraday and df.index[-1].tz_convert(tz).date() < now.date() and ss.tf == "D"):
        notices.append(("warn", f"The market is open but {SRC}'s last {say.IV[ss.tf]} bar is from "
                                f"{df.index[-1].tz_convert(tz):%d %b %H:%M %Z}: the feed is behind. Refresh in a few minutes."))
if ss.volume and not FORMULA and not (df["volume"].fillna(0) > 0).any():
    notices.append(("info", f"{SRC} reports no volume for {name}, so the volume histogram is empty."))
if inp.vp and inp.vp_intrabar and no_intraday and not FORMULA:
    notices.append(("info", f"Yahoo has no intraday bars for {name}: the volume profile spreads each bar's volume evenly over its range."))
if ib_failed:
    notices.append(("warn", f"{SRC}'s intraday bars could not be loaded: the volume profile spreads each bar's volume evenly over its range."))
# Said in the header, behind one word (components.py, note_chip). On a line of their own above the chart they pushed it down by 51 px as they came and
# went, and took a place in the page: everything after it moved by one, and Streamlit built the chart, the watchlist and the tabs anew.
with top:
    header()

# ── chart and rail ─────────────────────────────────────────────────────────
workspace = st.container(key="workspace")
left, rail = workspace.columns([4.3, 1.25], gap="small")
tok = C.tokens(dark_app)

def compared(syms: list, own: str, index, tfk: str) -> tuple[list, dict]:
    """(the lines to draw on a chart of `own`, {symbol: why it is not drawn}). A symbol without bars on this interval stays
    in the list: it is drawn again on one that has them."""
    out, why = [], {}
    for k, sym in enumerate(syms[:4]):
        cn, ctk = D.resolve(sym)[:2]
        if ctk == own:
            why[sym] = "the chart itself"
            continue
        try:
            cdf, _ = load_bars(ctk, tfk)
        except Exception:  # noqa: BLE001 - said on the chart's own page, not a failed chart
            cdf = None
        if F.is_(own) and not float(load_bars(own, tfk)[0].close.min()) > 0:
            why[sym] = "this chart goes below zero, and the lines are compared in percent"
            continue
        if F.is_(ctk) and cdf is not None and len(cdf) and not float(cdf.close.min()) > 0:
            why[sym] = "it goes below zero, and the lines are compared in percent"
            continue
        closes = D.align_close(index, cdf, D.TIMEFRAMES[tfk].sec < 86400) if cdf is not None and len(cdf) else []
        if sum(c is not None for c in closes) < 2:
            why[sym] = f"no {say.bars(tfk)} at {'Kite' if KT.only(ctk) else 'Yahoo'}"
            continue
        out.append(dict(name=cn, color=COMPARE_COLORS[k % 4], c=closes, t=ctk))
    return out, why


def draw_chart(i: int, h: int, pl: str, cmp_: list, nm: str, tk: str, sym: str, tfk: str, ex: str, m_: dict, d_) -> None:
    """One chart in its frame. Everything here is the same whether the chart is the active one or not (the page's marker
    says which is: chart.js), so making a chart active does not load it again: its view, tool and replay stay."""
    t_ = dict(name=nm, tf=tfk, exchange=ex, watermark=f"{nm}, {tfk}", ticker=tk, symbol=sym, alerts=alerts_for(tk),
              pane=i if multi else None, sync=ss.sync, sess=ss.sess, live=live_of(d_, m_, D.TIMEFRAMES[tfk].sec),
              tz=m_.get("exchangeTimezoneName") or "UTC", kite=kite_of(tk, tfk, m_, cmp_))
    ws_ = chart_ws(tk)
    if t_["kite"]:
        # A chart on live prices keeps itself current in its frame. The page around it is drawn again now and then: the frame is
        # given the same text as long as nothing but the prices has changed, so it is not loaded again.
        same = json.dumps([{k: v for k, v in t_.items() if k != "live"}, [(c["name"], c["color"]) for c in cmp_], ws_, h, ss.get("refresh_n", 0)], sort_keys=True, default=str)
        pins = ss.setdefault("live_frames", {})
        if (pins.get(i) or ("",))[0] != same or not LV.LINE.has(ss.sess):
            pins[i] = (same, C.html(pl, cmp_, tok, t_, height=h, ws=ws_))
        page_ = pins[i][1]
    else:
        page_ = C.html(pl, cmp_, tok, t_, height=h, ws=ws_)
    components.html(page_, height=h, scrolling=False)


class TooShort(LookupError):
    """Fewer bars than the script can draw: its text is the page's own."""


def other_chart(i: int, h: int) -> None:
    """A chart other than the active one: the same script and the same intrabar profile, on its own symbol and interval."""
    sym, tfk = shown(i)
    pn, ptk, pex = D.resolve(sym)[:3]
    try:
        pdf, pmeta = load_bars(ptk, tfk)
        if pdf is None or len(pdf) < 30:
            raise TooShort(f"{'Kite' if pmeta.get('source') == 'Kite' else 'Yahoo'} has {say.count(0 if pdf is None else len(pdf), say.IV[tfk] + ' bar')}; the script needs 30.")
        pkey = tuple(sorted(ss.inputs.items()))
        pid = (ptk, tfk, len(pdf), int(pdf.index[-1].value), float(pdf.close.iloc[-1]), float(pdf.close.iloc[0]), ss.get("refresh_n", 0))
        pib, pinfo = {}, {}
        if inp.vp and inp.vp_intrabar:
            try:
                pav = load_avail(ptk)
                if not all(pav.get(k) for k in ("1m", "5m", "1h")):
                    pib, pinfo = load_intrabars(ptk, tfk, inp.vp_naked_age, len(pdf), int(pdf.index[-1].value))
            except Exception:  # noqa: BLE001 - the profile from the bars' own ranges, as on the active chart
                pass
        pmt = D.mintick_of(pmeta, pdf)
        pdec = D.decimals_of(ptk, float(pdf.close.iloc[-1]))
        pl = build_drawing(pid, pkey, dark, dark_app, ss.volume and not F.is_(ptk), pinfo.get("bars_with_intrabars", 0), pdf, build_engine(pid, pkey, pdf), pmeta, pib, pmt, pdec)[2]
        cmp_ = compared(ss.panes[i].get("c") or [], ptk, pdf.index, tfk)[0]
    except Exception as exc:  # noqa: BLE001 - this chart says why; the others draw
        usage.event("run", "failed", f"{ptk} {tfk}", once=True, why=f"{type(exc).__name__}: {exc}")
        st.markdown(f'<div class="pane-err" style="height:{h}px"><b>No chart for {H.escape(pn)} · {tfk}</b><span>'
                    f'{H.escape(str(exc) if isinstance(exc, TooShort) else say.trouble(exc))} Chart layout can give it another symbol or interval.</span></div>', unsafe_allow_html=True)
        return
    draw_chart(i, h, pl, cmp_, pn, ptk, sym, tfk, pmeta.get("fullExchangeName") or pmeta.get("exchangeName") or pex or "", pmeta, pdf)


with left:
    with st.container(key="chartframe" if not multi else "chartgrid"):
        lines, ss.cmp_why = compared(ss.compare, ticker, df.index, ss.tf)
        missing = [x for x, w in ss.cmp_why.items() if w.startswith("no ")]
        if missing and ss.get("cmp_told") != (missing, ss.tf):
            notify(f"There are no {say.bars(ss.tf)} for {', '.join(missing)}: not drawn on this interval.", "warn")
        ss.cmp_told = (missing, ss.tf)
        if not multi:
            draw_chart(0, CHART_H, payload, lines, name, ticker, ss.symbol, ss.tf, ex_name or "", meta, df)
        else:
            # The grid: columns of one or two charts; a column of two splits the frame's height, less the gap between them.
            half = (CHART_H + 2 - GAP) // 2 - 2
            tall, short = "var(--chart-h)", f"calc((var(--chart-h) + {2 - GAP}px) / 2 - 2px)"
            spec = LAYOUTS[ss.layout][2]
            heights = {i: (tall if len(c_) == 1 else short) for c_ in spec for i in c_}
            stacked = any(len(c_) > 1 for c_ in spec)       # two charts in one column need more height than one
            # each chart's height, which the page sets on its frame (tablets and phones stack them at their own height)
            st.html("<style>" + (":root{--chart-h:clamp(740px,calc(100dvh - 217px),1100px)}" if stacked else "") +
                    "".join(f".st-key-chartgrid .st-key-pane{i} iframe{{height:{h}}}" for i, h in heights.items()) +
                    f'</style><i id="an-pane" class="i{ss.active}" data-i="{ss.active}" hidden></i>')
            for col, idxs in zip(st.columns(len(spec), gap="small"), spec):
                with col:
                    for i in idxs:
                        h = CHART_H if len(idxs) == 1 else half
                        with st.container(key=f"pane{i}"):
                            if i == ss.active:
                                draw_chart(i, h, payload, lines, name, ticker, ss.symbol, ss.tf, ex_name or "", meta, df)
                            else:
                                other_chart(i, h)

with rail:
    pane_tks = [D.resolve(shown(i)[0])[1] for i in range(n_panes())] if multi else []
    mine = [dict(m, t=D.resolve(m["s"])[1]) for m in (ss.mylist or [])]
    tickers = tuple(dict.fromkeys([m["t"] for m in mine] + [w[1] for w in D.watchlist()] + ss.recent + pane_tks))
    run.step(90, "Quoting the Watchlist", f"{len(tickers)} symbols · last price and 1D change")

    @st.fragment(run_every=60)
    def watch() -> None:
        """The watchlist, on its own clock: its quotes each minute, which the charts' last bars follow."""
        # a click opens its symbol before the list is made again: making it took longer than the run that follows
        c = ss.get("watchlist")
        if isinstance(c, dict) and c.get("kind") == "open" and c.get("nonce") != ss.get("watch_nonce"):
            sym = D.clean_symbol(c.get("symbol"))
            if sym and D.resolve(sym)[1] != ticker:
                ss.watch_nonce, ss.symbol = c.get("nonce"), sym
                st.rerun(scope="app")
        q = load_quotes(tickers)
        unquoted = sum(tk not in q for tk in tickers)
        with K.panel("watch", "Watchlist", meta="quotes unavailable" if unquoted == len(tickers) else f"1D change · {unquoted} without a quote" if unquoted else "1D change · click to open"):
            info = {w[1]: w for w in D.watchlist()}
            wrows = []
            for m in mine:                       # My list first, under its own names, each with its remove button
                lastq, chg, pct = q.get(m["t"], (None, None, None))
                disp = D.resolve(m["s"])[0]
                wrows.append(dict(t=m["t"], sym=disp, desc=m.get("d") or disp, last=lastq, chg=chg, pct=pct, dec=D.decimals_of(m["t"], lastq),
                                  section="My list", active=(m["t"] == ticker), open=m["s"], mine=True))
            for tk in dict.fromkeys([w[1] for w in D.watchlist()] + ss.recent + pane_tks):
                lastq, chg, pct = q.get(tk, (None, None, None))      # no quote: the row stays, with dashes, so the list keeps its shape
                w = info.get(tk) or (known_as(tk)[0], tk, "", known_as(tk)[1], "Recent")
                wrows.append(dict(t=tk, sym=w[0], desc=w[3], last=lastq, chg=chg, pct=pct, dec=D.decimals_of(tk, lastq), section=w[4], active=(tk == ticker),
                                  open=w[0] if tk in info else tk))
            if wrows:                                # with no quotes at all the list still opens symbols
                clicked = K.watchlist(wrows, list_tokens(), cap=WATCH_H, key="watchlist", mylist=ss.mylist, folded_first=D.FOLDED_AT_FIRST, sess=ss.sess)
                if clicked and clicked.get("nonce") != ss.get("watch_nonce"):
                    ss.watch_nonce = clicked.get("nonce")
                    kind_ = clicked.get("kind", "open")
                    if kind_ == "mine":                    # the browser's My list, taken until the workspace's is known
                        if ss.mylist is None:
                            ss.mylist = _clean_mine(clicked.get("list"))
                            st.rerun(scope="app")
                    elif kind_ == "order":                 # My list, dragged into another order
                        _sync_lists()
                        want = {s: i for i, s in enumerate(clicked.get("list") or [])}
                        _set_mine(sorted(ss.mylist or [], key=lambda m: want.get(m["s"], -1)))
                        st.rerun(scope="app")
                    elif kind_ == "remove":
                        _sync_lists()
                        _set_mine([m for m in (ss.mylist or []) if m["s"] != clicked.get("symbol")])
                        notify(f"{clicked.get('symbol')} removed from My list.", "info")
                        st.rerun(scope="app")
                    elif clicked.get("symbol") and D.resolve(clicked["symbol"])[1] != ticker:
                        ss.symbol = clicked["symbol"]
                        st.rerun(scope="app")
            else:
                K.note("There are no quotes just now.")

    watch()
    quoted_ = load_quotes(tickers)          # once: a look into the cache for each row took longer than the list
    unquoted = sum(tk not in quoted_ for tk in tickers)
    with K.panel("details", "Symbol", context=ticker if not FORMULA else ""):
        # the command bar's facts, where a tablet or a phone has no room for them there (terminal.css hides the box on a desktop)
        kind = (meta.get("instrumentType") or "").replace("_", " ").title()
        K.kv_list([("Exchange", " · ".join(x for x in (ex_name, kind) if x) or "—"), *day_facts(),
                   ("Currency", meta.get("currency") or "—"), ("As of", as_of_txt or "—"),
                   ("Prices", ("Zerodha Kite, live" if KITE else "Zerodha Kite, at its last trade") if SRC == "Kite" else "Zerodha Kite and Yahoo Finance, delayed" if FORMULA and "Kite" in FORMULA["froms"] else "Yahoo Finance, delayed")])

# ── bottom panel ───────────────────────────────────────────────────────────
# Two desks, the security's first. The security's: what it is, what the business earns and owes, how it moves, what is
# being said and what is due, and the numbers themselves. Anumaan's: how far can it go, what do I do about it, has it been
# honest here, what fired. A tab that cannot speak of this instrument (the statements of an index or a coin) is hidden, not
# removed: removing it would change the row of tabs and throw the viewer back to the first one at every such symbol.
run.step(95, "Drawing the Desk", f"{ss.get('desk_open', 'Overview').lower()}; the other tabs are drawn when opened")
with st.container(key="desk"):
    st.html('<style>.st-key-desk [data-baseweb="tab-list"] button[data-baseweb="tab"]:nth-of-type(2){display:' +
            ("flex" if (meta.get("instrumentType") or "").upper() == "EQUITY" else "none") + '}</style>')
    TABS = ("Overview", "Financials", "Risk", "News", "Data", "Forecast", "Plan", "Audit", "Signals")
    tabs = st.tabs(list(TABS))
# The Overview's inputs: daily bars for performance (whatever the interval), and Yahoo's statistics for stocks and funds. Each is
# asked for by the tab that shows it, once for this chart: a request for the statements held every change of symbol up.
kind_q = (meta.get("instrumentType") or "").upper()
is_company = kind_q == "EQUITY"


@functools.cache
def statistics() -> tuple:
    """(the key statistics, whether they came: ok | failed | none, the day the kept copy is from)."""
    if kind_q not in ("EQUITY", "ETF", "MUTUALFUND"):
        return {}, "none", None
    try:
        return load_fundamentals(ticker), "ok", None
    except LookupError as exc:    # what came by the quote's route (market cap, shares, volume), shown while Yahoo refuses the rest
        fund = exc.args[1] if len(exc.args) > 1 else {}
    except Exception:
        fund = {}
    kept, when = last_good("fundamentals", ticker)      # Yahoo refused: the last good copy from the store, with the live quote's numbers over it
    return ({**kept, **{k: v for k, v in fund.items() if v is not None}}, "ok", when) if kept else (fund, "failed", when)


@functools.cache
def statements() -> tuple:
    """(the statements, whether they came, the day the kept copy is from)."""
    if not is_company:
        return None, "none", None
    try:
        return load_statements(ticker), "ok", None
    except Exception:
        kept, when = last_good("statements", ticker)
        return (kept, "ok", when) if kept else (None, "failed", when)


def earnings() -> dict | None:
    return (statements()[0] or {}).get("earnings")


_daily = {}


WATCH_NAMES = {w[1]: w[0] for w in D.watchlist()}


def daily_bars():
    """This symbol's daily bars, whatever the chart's interval: performance and risk are read on daily closes."""
    if "d" not in _daily:
        _daily["d"] = df if ss.tf == "D" else patiently(load_bars, ticker, "D")[0]
    return _daily["d"]


def _kept_note(what: str, when: str | None) -> None:
    if when:
        K.box(f"Yahoo refused {what} for {name} just now. Shown is the copy kept on {when}.")


def _overview():
    fund, fund_state, kept = statistics()
    if FORMULA:
        q_ = load_quotes((ticker, *F.legs(ticker)))
        PN.parts(D.formula_parts(ticker, q_), q_.get(ticker), decimals, lambda t: D.name_of(t)[0] if t not in WATCH_NAMES else WATCH_NAMES[t], lambda t: D.decimals_of(t, q_[t][0]))
    _kept_note("the key statistics", kept)
    PN.reading(e, df, name, decimals, tf=ss.tf, sec=tfo.sec)
    PN.overview(daily_bars(), df, fund, fund_state, decimals, meta.get("currency") or "", intraday, ss.tf, points=e["zero"])


def _financials():
    stm, state, kept = statements()
    _kept_note("the statements", kept)
    DK.financials(stm, state, statistics()[0], meta.get("currency") or "", tok, name)


def _risk():
    bname, btk = D.benchmark(ticker)
    try:
        bdf = patiently(load_bars, btk, "D")[0]
    except Exception as exc:
        usage.event("source", "failed", f"daily bars {btk}", once=True, why=f"{type(exc).__name__}: {exc}", instead="no benchmark")
        bdf = None
    others = {}
    for sym in ss.compare[:4]:
        cn, ctk = D.resolve(sym)[:2]
        try:
            others[cn] = load_bars(ctk, "D")[0]
        except Exception as exc:
            usage.event("source", "failed", f"daily bars {ctk}", once=True, why=f"{type(exc).__name__}: {exc}", instead="left out of Risk")
    DK.risk(daily_bars(), bdf, bname, others, name, tok, meta.get("currency") or "")


def _news():
    try:
        items = load_news(ticker, (meta.get("longName") or meta.get("shortName") or "") if kind_q == "EQUITY" else "")
    except Exception:
        items = []
    acts = None
    if kind_q in ("EQUITY", "ETF", "MUTUALFUND"):
        try:
            acts = load_actions(ticker)
        except Exception:
            acts = None
    DK.news(items, acts, earnings(), last, meta.get("currency") or "", tok, name,
            of=D.news_name(ticker))


def next_earnings():
    return DK.earnings_dates(earnings())[0]


def bar_forming() -> bool:
    """Whether the last bar can still change: its period has not ended, or the market is open on its day."""
    t0 = df.index[-1]
    t0 = t0.tz_convert(tz) if t0.tzinfo is not None else t0.tz_localize(tz)
    if intraday:
        return is_open is not False and now < t0 + pd.Timedelta(seconds=tfo.sec)
    if ss.tf == "M":
        return now < t0 + pd.DateOffset(months=1)
    if ss.tf == "W":
        return now < t0 + pd.Timedelta(days=7) and (now.dayofweek < 5 or bool(is_open))
    return t0.date() == now.date() and is_open is not False


def _stop_alert(px, op) -> None:
    add_alert(name, ticker, px, op, "the Plan's first stop")
    ss.desk_page = True               # the alert is drawn on the chart and listed: the whole page has news, not this tab alone


def _plan():
    if FORMULA:
        K.box(f"One unit here is the whole formula, {name}. No exchange lists it: it is one order for each of its symbols, in their own lots.")
    PN.plan(e, vp, df, decimals, meta.get("currency") or "", intraday, tok, ticker=ticker, kind=kind_q, tf=ss.tf, earnings=next_earnings(),
            equities=ss.equities, on_equity=lambda cur, v: ss.update(equities={**ss.equities, cur: v}),
            on_alert=_stop_alert)


DRAW = dict(zip(TABS, (_overview, _financials, _risk, _news, lambda: DK.data(df, e, decimals, intraday, name, ss.tf, tok, profile_txt),
                       lambda: PN.forecast(e, df, tok, decimals, tf=ss.tf, sec=tfo.sec, earnings=next_earnings(), key=f"{ticker}_{ss.tf}"), _plan,
                       lambda: PN.audit(e, df, tok, intraday=intraday),
                       lambda: PN.events(e, df, intraday, decimals, forming=bar_forming(),
                                         nse_daily=ss.tf == "D" and kind_q == "EQUITY" and ticker.endswith(".NS")))))


def _open_tab(label: str) -> None:
    ss.desk_open = label
    ss.desk_drawn = {*ss.desk_drawn, label}


@st.fragment
def desk_tab(label: str) -> None:
    """One tab, drawn when it is opened. A change of symbol used to draw all nine, eight of them out of sight, and that took
    longer than the chart. A tab not drawn yet holds one button, which the page presses the moment the tab comes on show
    (bridge/palette.js, openTab); it can be pressed by hand if it ever has to be. What is changed inside a tab draws that tab
    again and nothing else. One that fails says so in its place, and the others still draw."""
    if ss.pop("desk_page", False):
        st.rerun(scope="app")
    if label not in ss.desk_drawn:
        st.button(f"Show {label}", key=f"opentab_{label}", on_click=_open_tab, args=(label,))
        return
    try:
        if label in ("Forecast", "Plan", "Audit", "Signals") and e["zero"]:
            K.box(PN.NO_PERCENT.format(name))
            return
        if label == "Risk" and FORMULA and (e["zero"] or not float(daily_bars().close.min()) > 0):
            K.box(f"{name} is a difference that stays near zero or goes below it. Volatility, drawdown and beta are measured on moves in percent, which say nothing of such a price.")
            return
        DRAW[label]()
    except Exception as exc:
        usage.broken(label, exc)
        K.box(f"<b>The {label} tab could not be drawn for {H.escape(name)}'s {say.bars(ss.tf)}.</b> The other tabs are not affected. "
              f"The details ({H.escape(type(exc).__name__)}) are in the terminal's log.", "error", markup=True)


if moved_on():
    run.stop("another chart was asked for")
    st.rerun()              # takes the waiting request with it; st.stop() lost it
ss.setdefault("desk_open", "Overview")
ss.desk_drawn = {ss.desk_open}            # the tab last opened is drawn with the chart; the rest wait to be opened
ss.pop("desk_page", None)
for label, tab in zip(TABS, tabs):
    with tab:
        desk_tab(label)
if KITE:
    benchmark_ahead(D.benchmark(ticker)[1])

made = (f" · a formula's bars are made of its symbols' {'daily' if not intraday else (D.FORMULA_FROM if SRC == 'Kite' else D.FORMULA_FROM_YAHOO)[ss.tf]} bars, and it has no volume") if FORMULA else ""
refill = (f" · {SRC} has no intraday volume for {name} on {say.count(ib_info['volume_refilled'], 'bar')}: there the profile shares each bar's own "
          "volume over its range") if ib_info.get("volume_refilled") else ""
st.markdown(
    '<div class="t-foot">Anumaan · anumaan.pine ported to Python bar for bar · data: ' + (f"Zerodha Kite, {'live' if KITE else 'at its last trade'}; company figures and news from Yahoo Finance" if SRC == "Kite" else "Zerodha Kite and Yahoo Finance (delayed)" if FORMULA and "Kite" in FORMULA["froms"] else "Yahoo Finance (delayed)") + made + refill + ' · charts by '
    '<a href="https://www.tradingview.com/" target="_blank" rel="noopener">TradingView Lightweight Charts™</a>, Apache-2.0</div>',
    unsafe_allow_html=True)
app_footer()

# The run's record in the terminal: what was built, and what the page says about it.
s_, t_ = e["series"], e["n"] - 1
warm = s_["sig"][t_] != s_["sig"][t_]
run.finish({
    "Symbol": f"{name} · {ex_name or exchange or '—'} · {ss.tf}",
    "Last": f"{last:,.{decimals}f} ({(last - prev) / (abs(prev) or 1) * 100:+.2f}%)",
    "Bars": f"{len(df):,} of {P.CALC_BARS:,} · last {df.index[-1]:%d %b %Y}",
    "History": {"full": "Yahoo, in full", "tail": "the store, and Yahoo for the sessions since",
                "kept": "the store only (Yahoo refused)", "kite": "Kite, in full"}.get(meta.get("barsFrom"), "Yahoo"),
    "Exposure": "warming up" if warm else f"{100 * s_['E'][t_]:.0f}%",
    "Risk": "warming up" if warm else f"±{100 * s_['sH'][t_]:.1f}% over {inp.H} bars",
    "Cone": "warming up" if warm else f"{s_['lower'][t_]:,.{decimals}f} – {s_['upper'][t_]:,.{decimals}f}",
    "Profile": profile_txt or "off",
    "Watchlist": f"{len(tickers) - unquoted} of {len(tickers)} quoted",
}, notices)
if ss.pop("refreshed", False):
    notify(f"Data refreshed from {SRC} · {pd.Timestamp.now(tz=tz):%H:%M:%S %Z}.", "ok")
flush_notes()
usage.page("Chart", _t0)
