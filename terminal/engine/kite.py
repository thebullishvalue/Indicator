"""Prices from Zerodha's Kite CLI, where it is installed and signed in: candles, quotes and live ticks for NSE, BSE, their
futures and options, currency futures and MCX.

The CLI (github.com/zerodha/kite-cli) keeps the sign-in on the computer it was made on, until about 06:00 IST the next day.
The terminal never sees the password, the code or the token: it runs `kite` and reads what it prints. So this works where the
terminal runs on that same computer. Anywhere else (Streamlit's cloud) no `kite` is found, and every price is Yahoo's as before.
Only commands that read are run here: nothing in this file can place an order.

Kite's prices are for the person signed in: they are kept in this process and are never written to the workspace's store.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

import boot
from logger_config import console

from . import formula as F
from .listed import LISTS

TZ = "Asia/Kolkata"
IST = 19800                       # the exchange's clock, in seconds ahead of UTC (India keeps no summer time)

# Yahoo's name for an index -> Kite's. One Kite does not list by this name stays with Yahoo.
INDEX = {"^NSEI": "NSE:NIFTY 50", "^BSESN": "BSE:SENSEX", "^NSEBANK": "NSE:NIFTY BANK", "NIFTY_MIDCAP_100.NS": "NSE:NIFTY MIDCAP 100",
         "^CNXSC": "NSE:NIFTY SMLCAP 100", "NIFTY_MICROCAP250.NS": "NSE:NIFTY MICROCAP250", "^INDIAVIX": "NSE:INDIA VIX", "^CNXIT": "NSE:NIFTY IT",
         "NIFTY_FIN_SERVICE.NS": "NSE:NIFTY FIN SERVICE", "^CNXAUTO": "NSE:NIFTY AUTO", "^CNXPHARMA": "NSE:NIFTY PHARMA", "^CNXFMCG": "NSE:NIFTY FMCG",
         "^CNXMETAL": "NSE:NIFTY METAL", "^CNXENERGY": "NSE:NIFTY ENERGY", "^CNXREALTY": "NSE:NIFTY REALTY", "^CNXPSUBANK": "NSE:NIFTY PSU BANK",
         "^CNXINFRA": "NSE:NIFTY INFRA", "^CNXMEDIA": "NSE:NIFTY MEDIA"}
ONLY = ("MCX", "NCO", "NFO", "BFO", "CDS", "BCD")        # exchanges Yahoo has nothing of
EXCHANGE = {"MCX": "MCX", "NCO": "NSE Commodity", "NFO": "NSE F&O", "BFO": "BSE F&O", "CDS": "NSE Currency", "BCD": "BSE Currency"}
# interval of the terminal -> (Kite's interval, seconds, days one request may span, days asked for: enough for the script's 5,000 bars)
# The spans are Kite Connect's (kite.trade/docs/connect/v3/historical); 4h is built from the hourly bars.
CANDLES = {"1m": ("minute", 60, 60, 30), "3m": ("3minute", 180, 100, 100), "5m": ("5minute", 300, 100, 100), "15m": ("15minute", 900, 200, 400),
           "30m": ("30minute", 1800, 200, 600), "1h": ("60minute", 3600, 400, 1200), "4h": ("60minute", 3600, 400, 2000), "D": ("day", 86400, 2000, 10000)}


class KiteError(RuntimeError):
    """What the CLI said went wrong."""


class KiteUnreachable(KiteError):
    """The request never got an answer: the network, not the sign-in and not the instrument."""


# ── the program and its sign-in ────────────────────────────────────────────
def program() -> str | None:
    """Where `kite` is on this computer, or None. ANUMAAN_KITE names another place for it, or `off` to leave it alone."""
    want = os.environ.get("ANUMAAN_KITE", "").strip()
    if want.lower() in ("off", "0", "no"):
        return None
    if want:
        return want if os.path.isfile(want) else shutil.which(want)
    found = shutil.which("kite")
    for d in () if found else ("~/.local/bin", "~/.cargo/bin", "/usr/local/bin", "/opt/homebrew/bin"):
        for n in ("kite", "kite.exe"):
            p = os.path.expanduser(os.path.join(d, n))
            if os.path.isfile(p):
                return p
    return found


_QUIET = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)} if os.name == "nt" else {}


class _Pace:
    """No more than `n` requests in any `per` seconds: Kite allows 3 a second for candles and 1 for quotes."""

    def __init__(self, n: int, per: float = 1.05) -> None:
        self.n, self.per, self.at, self.lock = n, per, deque(), threading.Lock()
        self.first = 0                       # how many are waiting that somebody asked for

    def wait(self, ahead=False) -> None:
        """ahead: asked for before anyone needs it (warm). It gives way to every request somebody is waiting for. A function says whether it
        still is: the pointer rested on a symbol, and now somebody clicked it."""
        early = ahead if callable(ahead) else lambda: ahead
        ahead = bool(ahead)
        with self.lock:
            self.first += not ahead
        try:
            while True:
                with self.lock:
                    now = time.monotonic()
                    while self.at and now - self.at[0] >= self.per:
                        self.at.popleft()
                    if len(self.at) < self.n and not (ahead and self.first and early()):
                        self.at.append(now)
                        return
                    left = self.per - (now - self.at[0]) if len(self.at) >= self.n else 0.05
                time.sleep(max(0.01, left))
        finally:
            with self.lock:
                self.first -= not ahead


_CANDLE_PACE, _QUOTE_PACE = _Pace(3), _Pace(1)


def _signed_out(kind: str, text: str) -> bool:
    return kind in ("MissingSession", "TokenException") or "auth login" in text or "session expired" in text.lower()


_NO_ANSWER = re.compile(r"error sending request|client error \(connect\)|connection (refused|reset|closed)|timed out|dns error|network is unreachable", re.I)


def run(*args: str, timeout: float = 30, pace: _Pace | None = None, ahead: bool = False, again: bool = True):
    """What `kite --json <args>` answers, as Python data. KiteError with the CLI's own words when it fails. A connection that did not
    open is tried once more (every request made here only reads), unless again is False: the caller has something to show meanwhile."""
    exe = program()
    if not exe:
        raise KiteError("Kite CLI is not on this computer")
    for left in (2, 1, 0):
        if pace:
            pace.wait(ahead)
        try:
            r = subprocess.run([exe, "--json", *args], capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL, **_QUIET)
        except subprocess.TimeoutExpired:
            raise KiteUnreachable(f"no answer in {timeout:.0f} seconds") from None
        except OSError as e:
            raise KiteError(f"could not run {exe}: {e}") from None
        try:
            got = json.loads(r.stdout.decode("utf-8", "replace") or "null")
        except ValueError:
            got = None
        if r.returncode == 0 and got is not None:
            return got
        err = got.get("error") if isinstance(got, dict) else None
        kind, text = (err.get("type", ""), err.get("message", "")) if isinstance(err, dict) else ("", r.stderr.decode("utf-8", "replace").strip()[-300:])
        if left and ("HTTP 429" in text or "Too many requests" in text):
            time.sleep(1.1)
            continue
        if _signed_out(kind, text):
            LINK.lost("signed out", text)
        elif _NO_ANSWER.search(text):
            if again and left:
                again = False
                time.sleep(0.5)
                continue
            raise KiteUnreachable(text)
        raise KiteError(text or f"kite ended with code {r.returncode}")


class Link:
    """Whether Kite can be used now, looked at from beside the page: absent, signed out, down, starting or on."""

    def __init__(self) -> None:
        self.lock, self.state, self.why, self.at = threading.Lock(), "absent", "", 0.0
        self.checking: threading.Thread | None = None
        self.insts: dict[str, dict] = {}              # EXCHANGE:SYMBOL -> instrument, without the options
        self.fronts: dict[str, list[dict]] = {}       # EXCHANGE:NAME -> its futures not yet expired, nearest first
        self.day = ""                                 # the day the instruments are of
        self.busy = False
        self.hands: list = []                         # called when Kite is lost

    def lost(self, state: str, why: str) -> None:
        if self.state != state:
            console.event("source", "failed", "Kite", once=f"kite|{state}|{time.strftime('%d%H')}", why=why, instead="Yahoo")
        was, self.state, self.why, self.at = self.state, state, why, time.monotonic()
        for f in list(self.hands) if was == "on" else ():
            f()

    def look(self, wait: float = 0.0, again: bool = False) -> str:
        """The state, checked again when it is old. Every page that comes before the first answer waits up to `wait` seconds for it; a later
        check goes on beside the page, which keeps the last answer, unless it says `again` (its prices just failed)."""
        if not program():
            self.state = "absent"
            return self.state
        old = 300 if self.state == "on" and self.day == _master_day() else 30
        with self.lock:
            due = not self.busy and (self.at == 0 or time.monotonic() - self.at > old)
            if due:
                self.busy = True
                self.checking = threading.Thread(target=self._check, daemon=True, name="anumaan-kite")
                self.checking.start()                         # under the lock: another page can only wait for one that runs
        if wait and (self.at == 0 or again and self.busy) and (t := self.checking):
            t.join(wait)
        return self.state

    def _check(self) -> None:
        try:
            if not self.insts:
                self._instruments(kept_only=True)
            run("market", "ltp", "NSE:NIFTY 50", timeout=12, pace=_QUOTE_PACE)
            if self.state != "on":
                self.state = "on" if self.insts else "starting"      # yesterday's list will do while today's comes
            if self.day != _master_day():
                try:
                    self._instruments()
                except Exception as e:  # noqa: BLE001 - yesterday's list still names nearly everything
                    if not self.insts:
                        raise KiteError(f"its list of instruments did not load: {e}") from None
            console.event("source", "ok", "Kite", once="kite|ready", instruments=len(self.insts))
            self.state, self.why = "on", ""
        except KiteError as e:
            if self.state != "signed out" or not _signed_out("", str(e)):
                self.lost("down", str(e))
        except Exception as e:  # noqa: BLE001
            self.lost("down", f"{type(e).__name__}: {e}")
        finally:
            self.at, self.busy = time.monotonic(), False

    def _instruments(self, kept_only: bool = False) -> None:
        """Kite's list of instruments without its options (nine in ten of them), once a day; a small copy is kept in the temp folder."""
        small = Path(tempfile.gettempdir()) / f"anumaan-kite-{os.getuid() if hasattr(os, 'getuid') else 'me'}.json"
        rows, day = None, _master_day()
        try:
            kept = json.loads(small.read_text(encoding="utf-8"))
            if kept.get("v") == 1 and (kept["day"] == day or kept_only):
                rows, day = kept["rows"], kept["day"]
        except (OSError, ValueError, KeyError):
            pass
        if rows is None:
            if kept_only:
                return
            with tempfile.TemporaryDirectory(prefix="anumaan-kite-") as d:
                out = os.path.join(d, "all.json")
                run("market", "instruments", "--out", out, timeout=240)
                rows = [r for r in map(_short, _records(out)) if r]
            if not rows:
                raise KiteError("Kite's list of instruments is empty")
            try:
                tmp = small.with_suffix(f".{os.getpid()}")
                tmp.write_text(json.dumps({"v": 1, "day": day, "rows": rows}, separators=(",", ":")), encoding="utf-8")
                os.replace(tmp, small)
            except OSError:
                pass
        insts, fronts = {}, {}
        for tok, ex, sym, name, kind, seg, expiry, tick, lot in rows:
            x = dict(token=tok, ex=ex, sym=sym, name=name, kind=kind, seg=seg, expiry=expiry, tick=tick, lot=lot)
            insts[f"{ex}:{sym}"] = x
            if kind == "FUT":
                fronts.setdefault(f"{ex}:{name}", []).append(x)
        for v in fronts.values():
            v.sort(key=lambda x: x["expiry"] or "")
        self.insts, self.fronts, self.day = insts, fronts, day


def _master_day() -> str:
    """Kite's list is made each morning about 07:00 IST: the day of the last one."""
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() + IST - 7 * 3600))


def _records(path: str):
    """The records of Kite's instrument file one by one: whole, it is near a gigabyte in memory."""
    with open(path, encoding="utf-8") as f:
        part: list[str] = []
        for line in f:
            s = line.strip()
            if s == "{":
                part = ["{"]
            elif s in ("}", "},") and part:
                part.append("}")
                yield json.loads("".join(part))
                part = []
            elif part:
                part.append(s)


def _short(r: dict) -> list | None:
    if r.get("instrument_type") in ("CE", "PE") or not r.get("tradingsymbol"):
        return None
    return [int(r["instrument_token"]), r.get("exchange") or "", r["tradingsymbol"], (r.get("name") or "").strip('" '), r.get("instrument_type") or "",
            r.get("segment") or "", (r.get("expiry") or "")[:10], float(r.get("tick_size") or 0), int(r.get("lot_size") or 0)]


LINK = Link()


def on(wait: float = 0.0, again: bool = False) -> bool:
    return LINK.look(wait, again) == "on"


# ── symbols ────────────────────────────────────────────────────────────────
_OPTIONS: dict[str, dict | None] = {}


def instrument(ticker: str) -> dict | None:
    """Kite's instrument for one of the terminal's tickers, or None. MCX:GOLD1! is the nearest contract that has not expired,
    with the contracts before it behind (`cont`)."""
    if not LINK.insts:
        return None
    t = ticker.upper()
    key = INDEX.get(t) or (f"NSE:{t[:-3]}" if t.endswith(".NS") else f"BSE:{LISTS.of.get(t) or t[:-3]}" if t.endswith(".BO") else t)
    ex, _, sym = key.partition(":")
    if ex not in ("NSE", "BSE", *ONLY) or not sym:
        return None
    m = re.fullmatch(r"(.+?)([12])!", sym)
    if m:
        today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + IST))
        live = [x for x in LINK.fronts.get(f"{ex}:{m[1]}", []) if x["expiry"] >= today]
        i = int(m[2]) - 1
        return dict(live[i], cont=i == 0) if len(live) > i else None
    x = LINK.insts.get(key)
    if x is None and ex in ONLY and re.search(r"\d(CE|PE)$", sym):           # an option: asked for by name, not kept by the hundred thousand
        if key not in _OPTIONS:
            try:
                got = run("market", "resolve", key, timeout=60).get("matches") or []
                r = next((r for r in got if r.get("exchange") == ex and r.get("tradingsymbol") == sym), None)
                _OPTIONS[key] = dict(token=int(r["instrument_token"]), ex=ex, sym=sym, name=r.get("name") or sym, kind=r["instrument_type"], seg=r.get("segment") or "",
                                     expiry=(r.get("expiry") or "")[:10], tick=float(r.get("tick_size") or 0.05), lot=int(r.get("lot_size") or 0)) if r else None
            except Exception:  # noqa: BLE001 - asked again next time
                return None
        x = _OPTIONS[key]
    return x


def serves(ticker: str) -> bool:
    """True where this ticker's prices are Kite's now."""
    if F.is_(ticker):
        return LINK.state == "on" and all(instrument(t) is not None for t in F.legs(ticker))
    return LINK.state == "on" and instrument(ticker) is not None


def only(ticker: str) -> bool:
    """True for a ticker no other source has: MCX, futures, options."""
    if F.is_(ticker):                    # one such symbol in a formula is enough
        return any(only(t) for t in F.legs(ticker))
    return ticker.partition(":")[0].upper() in ONLY


def nice(name: str) -> str:
    return name if not name.isupper() else " ".join(w if len(w) < 3 or any(c.isdigit() for c in w) else w.capitalize() for w in name.split())


COMMODITY = {"GOLD": "Gold", "GOLDM": "Gold Mini", "GOLDPETAL": "Gold Petal", "GOLDGUINEA": "Gold Guinea", "GOLDTEN": "Gold Ten", "SILVER": "Silver", "SILVERM": "Silver Mini",
             "SILVERMIC": "Silver Micro", "CRUDEOIL": "Crude Oil", "CRUDEOILM": "Crude Oil Mini", "NATURALGAS": "Natural Gas", "NATGASMINI": "Natural Gas Mini",
             "COPPER": "Copper", "ZINC": "Zinc", "ZINCMINI": "Zinc Mini", "ALUMINIUM": "Aluminium", "ALUMINI": "Aluminium Mini", "LEAD": "Lead", "LEADMINI": "Lead Mini",
             "NICKEL": "Nickel", "MENTHAOIL": "Mentha Oil", "COTTONCNDY": "Cotton Candy"}


def describe(ticker: str) -> str:
    """'Gold futures · MCX · Feb 2027'."""
    x = instrument(ticker)
    if x is None:
        ex, _, sym = ticker.partition(":")
        m = re.fullmatch(r"(.+?)[12]!", sym)
        return f"{COMMODITY.get(m[1], m[1])} futures · {EXCHANGE.get(ex, ex)}" if m else sym or ticker
    nm = COMMODITY.get(x["name"], x["name"])
    when = pd.Timestamp(x["expiry"]).strftime("%b %Y" if x["kind"] == "FUT" else "%d %b %Y") if x["expiry"] else ""
    what = {"FUT": "futures", "CE": "call", "PE": "put"}.get(x["kind"], "")
    return " · ".join(s for s in (f"{nm} {what}".strip(), EXCHANGE.get(x["ex"], x["ex"]), when) if s)


def decimals(ticker: str) -> int | None:
    x = instrument(ticker) if only(ticker) else None
    if x is None:
        return None
    s = f"{x['tick']:.6f}".rstrip("0").partition(".")[2]
    return len(s)                     # as TradingView prints them: MCX gold moves in whole rupees


def front_rows() -> list[tuple]:
    """The futures the watchlist adds while Kite is connected, as WATCHLIST rows."""
    want = [("MCX", s) for s in ("GOLD", "SILVER", "CRUDEOIL", "NATURALGAS", "COPPER", "ZINC", "ALUMINIUM", "LEAD")] + [("NFO", "NIFTY"), ("NFO", "BANKNIFTY")]
    if LINK.state != "on":
        return []
    return [(f"{s}1!", t, EXCHANGE[ex], describe(t), "Futures", 2) for ex, s in want if instrument(t := f"{ex}:{s}1!")]


MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
_FULL = ("JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER")


def listed(front: str) -> list[dict]:
    """A future's contracts that have not expired, the nearest first."""
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + IST))
    return [x for x in LINK.fronts.get(front, []) if x["expiry"] >= today]


def contract(text: str) -> str | None:
    """A contract said by its name and month: "crude oil mini feb", "CRUDEOILM FEB 27", "goldm april futures" -> MCX:CRUDEOILM27FEBFUT.
    Its own name does too (CRUDEOILM27FEBFUT). Of two years the nearer; of two names that fit the words, the one spelt so, else the
    shorter. None where it names no future; ValueError, with the months there are, where that future has no such contract."""
    ex, _, rest = re.sub(r"\s+", " ", text.strip().upper()).rpartition(":")
    if re.fullmatch(r"\S+FUT", rest):
        return next((f"{e}:{rest}" for e in ONLY if ex in ("", e) and instrument(f"{e}:{rest}")), None)
    words = [w for w in rest.split(" ") if w not in ("FUT", "FUTURE", "FUTURES", "CONTRACT")]
    if len(words) == 1 and (m := re.fullmatch(rf"(.+?)(\d\d)?({'|'.join(MONTHS)})", words[0])) and any(f"{e}:{m[1]}" in LINK.fronts for e in ONLY):
        words = [m[1], m[3], *([m[2]] if m[2] else [])]                    # CRUDEOILMFEB
    month = next((i for i in range(len(words) - 1, 0, -1) if words[i] in MONTHS or words[i] in _FULL), None)
    if month is None or any(not re.fullmatch(r"(20)?\d\d", w) for w in words[month + 1:]) or len(words) > month + 2:
        return None
    mon, year, name = words[month][:3], words[-1][-2:] if len(words) > month + 1 else "", " ".join(words[:month])
    fits = []
    for k in LINK.fronts:
        e, _, nm = k.partition(":")
        full = COMMODITY.get(nm, "").upper() if e == "MCX" else ""
        if e not in ONLY or ex and e != ex:
            continue
        rank = 0 if name in (nm, full) or name.replace(" ", "") == nm else 1 if full and all(f" {full} {nm}".find(f" {w}") >= 0 for w in name.split(" ")) else None
        if rank is not None:
            fits.append((rank, ONLY.index(e), len(nm), k))
    for *_, k in sorted(fits):
        for x in listed(k):
            if x["expiry"][5:7] == f"{MONTHS.index(mon) + 1:02d}" and x["expiry"][2:4] == (year or x["expiry"][2:4]):
                return f"{x['ex']}:{x['sym']}"
    if fits and (have := listed(min(fits)[3])):
        _, _, nm = min(fits)[3].partition(":")
        raise ValueError(f"{COMMODITY.get(nm, nm)} has no {f'{mon.title()} 20{year}' if year else _FULL[MONTHS.index(mon)].title()} contract. "
                         f"It has {', '.join(pd.Timestamp(x['expiry']).strftime('%b %Y') for x in have)}")
    return None


def search(query: str, limit: int = 12) -> list[dict]:
    """Futures (and the shares and indices Yahoo's search would miss) whose symbol or name begins with, or holds, what was typed."""
    q = re.sub(r"\s+", " ", query.strip().upper())
    if not q or LINK.state != "on":
        return []
    ex, _, rest = q.rpartition(":")
    q = rest.strip().rstrip("!12") if rest.endswith("!") else rest.strip()
    out, seen = [], set()

    def add(symbol: str, name: str, exch: str, kind: str) -> None:
        if symbol not in seen and len(out) < limit:
            seen.add(symbol)
            out.append(dict(symbol=symbol, ticker=symbol.partition(":")[2], name=name, exchange=exch, kind=kind))
    try:
        c = contract(query)
    except ValueError:                                        # no such month: the ones there are
        c, q = None, re.sub(rf"\s+({'|'.join(MONTHS)})[A-Z]*(\s+\d+)?$", "", q)
    if c:
        add(c, describe(c), EXCHANGE.get(c.partition(":")[0], ""), "Futures")
    names = [(k, COMMODITY.get(k.partition(":")[2], "").upper()) for k in LINK.fronts if not ex or k.startswith(ex + ":")]
    hits = [k for k, full in names if q and (k.partition(":")[2].startswith(q) or full.startswith(q))]
    hits.sort(key=lambda k: (k.partition(":")[2] != q, ONLY.index(k.partition(":")[0]) if k.partition(":")[0] in ONLY else 9, len(k)))
    for k in hits[:6]:
        if instrument(f"{k}1!"):
            add(f"{k}1!", describe(f"{k}1!"), EXCHANGE.get(k.partition(":")[0], ""), "Futures")
    for k in hits[:2]:
        for x in listed(k)[:6]:
            add(f"{x['ex']}:{x['sym']}", describe(f"{x['ex']}:{x['sym']}"), EXCHANGE.get(x["ex"], ""), "Futures")
    if ex in ONLY and re.search(r"\d\w*FUT$|\d(CE|PE)$", q) and instrument(f"{ex}:{q}"):
        add(f"{ex}:{q}", describe(f"{ex}:{q}"), EXCHANGE[ex], "Futures")
    return out


def names() -> list[list[str]]:
    """India's futures for the quick search, MCX's first: [symbol, short name, description, exchange, its contracts as [name, month]]."""
    out = []
    for k in sorted(LINK.fronts, key=lambda k: (not k.startswith("MCX:"), k)):
        ex, _, nm = k.partition(":")
        if ex not in ONLY or not nm or instrument(f"{k}1!") is None:
            continue
        what = EXCHANGE[ex]
        out.append([f"{k}1!", f"{nm}1!", describe(f"{k}1!"), what, [[x["sym"], pd.Timestamp(x["expiry"]).strftime("%b %Y")] for x in listed(k)]])
    return out


# ── candles ────────────────────────────────────────────────────────────────
_KEPT: OrderedDict = OrderedDict()          # (token, interval, continuous) -> [bars, asked at (monotonic), the whole asked at, days asked for]
_KLOCK = threading.Lock()
_WANTED: dict = {}                          # key -> how many are waiting for it that somebody asked for
_ONE: dict = {}                             # key -> the lock of whoever is asking for it now
_POOL = ThreadPoolExecutor(6, thread_name_prefix="anumaan-candles")
_BEHIND = ThreadPoolExecutor(6, thread_name_prefix="anumaan-ahead")      # requests that give way have threads of their own: six of them waiting held every thread, and a click behind them


def _frame(candles: list) -> pd.DataFrame:
    from .data import _clean
    if not candles:
        return _clean(None).set_index(pd.DatetimeIndex([], tz=TZ))
    ix = pd.DatetimeIndex(pd.to_datetime([c[0] for c in candles], utc=True)).tz_convert(TZ).as_unit("ns")
    df = pd.DataFrame([[float(v or 0) for v in c[1:6]] for c in candles], index=ix, columns=["open", "high", "low", "close", "volume"])
    return _clean(df)


def _ask(token: int, interval: str, a: pd.Timestamp, b: pd.Timestamp, cont: bool, ahead: bool = False, again: bool = True) -> pd.DataFrame:
    got = run("historical", "candles", "--instrument-token", str(token), "--interval", interval, "--from", a.strftime("%Y-%m-%d %H:%M:%S"),
              "--to", b.strftime("%Y-%m-%d %H:%M:%S"), *(["--continuous"] if cont else []), timeout=40, pace=_CANDLE_PACE, ahead=ahead, again=again)
    return _frame(got.get("candles") or [])


def _spans(token: int, interval: str, end: pd.Timestamp, days: int, span: int, cont: bool, ahead: bool = False) -> pd.DataFrame:
    """The candles of the `days` before `end`, in as many requests as Kite's longest span makes of them."""
    # each earlier request runs to the end of its last day: cut at the present hour, that day lost whatever traded later in it
    ends = [end if k == 0 else (end - pd.Timedelta(days=k)).normalize() + pd.Timedelta(hours=23, minutes=59) for k in range(0, days, span)]
    parts = [(_BEHIND if ahead else _POOL).submit(_ask, token, interval, max(e - pd.Timedelta(days=span - 1), end - pd.Timedelta(days=days)).normalize(), e, cont, ahead) for e in ends]
    got = [g for p in parts if len(g := p.result())]
    if not got:
        return _frame([])
    df = pd.concat(got[::-1])
    return df[~df.index.duplicated(keep="last")].sort_index()


def days_for(x: dict, bars_: int, sec: int) -> int:
    """How many days back `bars_` bars of `sec` seconds reach, at this instrument's hours: weekends and holidays counted, and some to spare."""
    a, b = hours(x, pd.Timestamp.now(tz=TZ))
    a_day = 1 if sec >= 86400 else max(1, -(-int((b - a).total_seconds()) // sec))
    return int(bars_ / a_day * 7 / 5 * 1.08) + 8


def candles(x: dict, tfk: str, fresh: float = 20.0, days: int | None = None, ahead: bool = False) -> pd.DataFrame:
    """Kite's own candles for an instrument, oldest first. The history is asked for once and kept; after `fresh` seconds the last
    few bars are asked for again, and the whole again when they no longer agree (a split)."""
    interval, sec, span, want = CANDLES[tfk]
    want = days or min(want, days_for(x, 5000, 14400 if tfk == "4h" else sec))      # the script reads 5,000 bars: MCX's long day needs half the days of NSE's
    cont = bool(x.get("cont")) and interval == "day"          # Kite joins the expired contracts for daily candles only
    if x["kind"] in ("FUT", "CE", "PE") and not cont:
        want = min(want, 400)                                 # a contract is listed for a year at most
    key = (x["token"], interval, cont)
    with _KLOCK:
        one = _ONE.setdefault(key, threading.Lock())
        _WANTED[key] = _WANTED.get(key, 0) + (not ahead)
    try:
        with one:                                             # two that want the same bars at once: the second takes what the first brought
            return _candles(x, tfk, fresh, want, ahead and (lambda: not _WANTED.get(key)), key)
    finally:
        with _KLOCK:
            _WANTED[key] -= not ahead


def _candles(x: dict, tfk: str, fresh: float, want: int, ahead: bool, key: tuple) -> pd.DataFrame:
    (interval, sec, span, _), cont = CANDLES[tfk], key[2]
    now, clock = pd.Timestamp.now(tz=TZ), time.monotonic()
    with _KLOCK:
        kept = _KEPT.get(key)
        if kept:
            _KEPT.move_to_end(key)
    if LINK.state != "on":                                   # Kite was lost: what is kept stays on the screen
        if kept and len(kept[0]):
            return kept[0]
        raise KiteError("Kite is not connected")
    if kept and clock - kept[2] < 6 * 3600 and len(kept[0]):
        old = kept[0]
        if kept[3] < want:                                   # a longer history than the one kept: only what is before it is asked for
            more = _spans(x["token"], interval, now - pd.Timedelta(days=kept[3] - 1), want - kept[3] + 1, span, cont, ahead)
            more = more[more.index < old.index[0]]
            old = pd.concat([more, old]) if len(more) else old
            with _KLOCK:
                kept = _KEPT[key] = [old, kept[1], kept[2], want]
        if clock - kept[1] < fresh:
            return old
        back = max(4 * sec, 86400 * 5 if interval == "day" else 0)
        try:
            tail = _ask(x["token"], interval, max(old.index[-1] - pd.Timedelta(seconds=back), now - pd.Timedelta(days=span - 1)), now, cont, ahead, again=False)
        except KiteError as e:
            if fresh < 5:                                    # a live reading asks for the newest bar or nothing, and asks again by itself
                raise
            kept[1] = clock
            console.event("source", "failed", f"Kite's newest {tfk} bars of {x['sym']}", once=f"kite|tail|{x['sym']}|{tfk}", why=str(e), instead="the bars already here")
            return old
        if not len(tail):
            kept[1] = clock
            return old
        both = old.index.intersection(tail.index)
        both = both[both < old.index[-1]]
        if len(both) and (tail.close[both] / old.close[both] - 1).abs().max() < 0.003:
            df = pd.concat([old[old.index < tail.index[0]], tail])
            with _KLOCK:
                _KEPT[key] = [df, clock, kept[2], kept[3]]
            return df
    try:
        df = _spans(x["token"], interval, now, want, span, cont, ahead)
    except KiteError as e:
        if not cont or isinstance(e, KiteUnreachable):
            raise
        return candles({**x, "cont": False}, tfk, fresh, want, ahead)      # no joined history for this one: its own contract's
    if not len(df):
        return df
    with _KLOCK:
        _KEPT[key] = [df, clock, clock, want]
        while len(_KEPT) > 80:
            _KEPT.popitem(last=False)
    return df


def held(ticker: str, tfk: str) -> bool:
    """Whether bars of this symbol are kept, to be shown while Kite is lost."""
    if F.is_(ticker):
        from .data import FORMULA_FROM
        return all(held(t, FORMULA_FROM.get(tfk, tfk)) for t in F.legs(ticker))
    x = instrument(ticker)
    if x is None:
        return False
    interval = CANDLES["D" if tfk in ("W", "M") else tfk][0]
    return any((x["token"], interval, c) in _KEPT for c in (False, True))


INDICES = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "SENSEX", "BANKEX", "SENSEX50"}      # what index futures and options are on
# MCX's farm contracts close early (zerodha.com/marketintel/bulletin/459705): cotton and kapas at 21:00, the others at 17:00
FARM = {"COTTON": "21:00", "COTTONCNDY": "21:00", "COTTONOIL": "21:00", "KAPAS": "21:00", "MENTHAOIL": "17:00", "CARDAMOM": "17:00"}


def hours(x: dict | str, day: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The session of an instrument (or of an exchange's shares) on a day. MCX closes at 23:30, or 23:55 while New York is on winter time.
    Futures and options on shares and indices go on after the shares' 15:30: to 15:40 from 3 August 2026 and to 15:45 from 7 December
    2026, but an index contract stops at 15:30 on the day it expires (nseindia.com/static/products-services/closing-auction-session)."""
    x = x if isinstance(x, dict) else dict(ex=x)
    ex, d = x["ex"], day.tz_convert(TZ).normalize()
    on_ = d.strftime("%Y-%m-%d")
    a, b = ("09:15", "15:30") if ex in ("NSE", "BSE", "NFO", "BFO") else ("09:00", "17:00")
    if ex in ("NFO", "BFO"):
        if on_ >= "2026-12-07":
            b = "15:30" if x.get("name") in INDICES and x.get("expiry") == on_ else "15:45"
        elif on_ >= "2026-08-03":
            b = "15:40"
    elif ex in ("MCX", "NCO"):
        summer = (d + pd.Timedelta(hours=20)).tz_convert("America/New_York").dst() != pd.Timedelta(0)
        b = FARM.get(x.get("name") or "") or ("23:30" if summer else "23:55")
    at = lambda s: d + pd.Timedelta(hours=int(s[:2]), minutes=int(s[3:]))      # noqa: E731
    return at(a), at(b)


def auction(ticker: str, now: pd.Timestamp) -> bool:
    """Whether a share with futures is in its closing auction, which sets the day's closing price: 15:30 to 15:40 and matched by 15:45,
    from 7 December 2026."""
    x = instrument(ticker)
    if x is None or x["ex"] not in ("NSE", "BSE") or f"NFO:{x['sym']}" not in LINK.fronts:
        return False
    t = now.tz_convert(TZ)
    return t.strftime("%Y-%m-%d") >= "2026-12-07" and t.dayofweek < 5 and "15:30" <= t.strftime("%H:%M") < "15:45"


def session(x: dict, traded: pd.Timestamp | None) -> tuple[pd.Timestamp, pd.Timestamp]:
    """Today's session on a weekday that is not over with nothing traded (a holiday), else the last one that traded."""
    now = pd.Timestamp.now(tz=TZ)
    a, b = hours(x, now)
    if traded is not None and traded.date() < now.date() and (now.dayofweek > 4 or now > a + pd.Timedelta(minutes=10)):
        return hours(x, traded)
    return a, b


def bars(ticker: str, tfk: str, fresh: float = 20.0, days: int | None = None, ahead: bool = False) -> tuple[pd.DataFrame, dict]:
    """The chart's bars and what the page needs to know of the instrument, in the shape of Yahoo's (engine/data.py, fetch)."""
    from .data import _resample, _rollup, formula_kite
    if F.is_(ticker):
        return formula_kite(ticker, tfk, fresh, days, ahead)
    x = instrument(ticker)
    if x is None:
        raise KiteError(f"Kite does not list {ticker}")
    q = LAST.get(x["token"])
    if tfk in ("D", "W", "M"):
        df = candles(x, "D", fresh, days, ahead)
        if q and q.get("o") and q.get("at") and len(df):              # today's bar, where Kite's history does not have it yet
            day = pd.Timestamp(q["at"], unit="s", tz="UTC").tz_convert(TZ).normalize()
            # before the open Kite still gives the last session's prices, stamped with this morning's time
            if day > df.index[-1] and day.dayofweek < 5 and q["at"] >= hours(x, day)[0].timestamp():
                df = pd.concat([df, pd.DataFrame(dict(open=float(q["o"]), high=float(q["h"]), low=float(q["l"]), close=float(q["p"]), volume=float(q.get("v") or 0)),
                                                 index=pd.DatetimeIndex([day]).as_unit("ns"))])
        if tfk != "D":
            df = _rollup(df, {"W": "1wk", "M": "1mo"}[tfk])
    else:
        df = candles(x, tfk, fresh, ahead=ahead)
        if tfk == "4h":
            df = _resample(df, "4h")
    return df, facts(ticker, df, tfk)


def facts(ticker: str, df: pd.DataFrame, tfk: str = "") -> dict:
    """What a page needs to know of an instrument beside its bars."""
    x = instrument(ticker)
    q = LAST.get(x["token"])
    seen = pd.Timestamp(q["at"], unit="s", tz="UTC").tz_convert(TZ) if q and q.get("at") else None
    traded = max([t for t in (seen, df.index[-1] if len(df) and tfk not in ("W", "M") else None) if t is not None], default=None)
    a, b = session(x, traded)
    index = x["seg"] == "INDICES"
    kind = "INDEX" if index else "FUTURE" if x["kind"] == "FUT" else "OPTION" if x["kind"] in ("CE", "PE") else "EQUITY"
    nm = LISTS.company(x["ex"], x["sym"]) if x["ex"] in ("NSE", "BSE") else describe(ticker)
    return dict(source="Kite", priceHint=len(f"{x['tick']:.6f}".rstrip("0").partition(".")[2]) if only(ticker) else 2, tick=x["tick"] if only(ticker) else None, exchangeName=x["ex"], fullExchangeName=EXCHANGE.get(x["ex"], x["ex"]),
                    longName=nm or nice(x["name"]) or x["sym"], currency="INR", exchangeTimezoneName=TZ, instrumentType=kind, lot=x["lot"],
                    regularMarketTime=seen if seen is not None else (df.index[-1] if len(df) and tfk not in ("D", "W", "M") else None),
                    currentTradingPeriod={"regular": {"start": a, "end": b}}, barsFrom="kite")


# ── quotes ─────────────────────────────────────────────────────────────────
LAST: dict[int, dict] = {}            # token -> the last price known, from a tick or a quote: {p, c, v, o, h, l, at (epoch s), got (monotonic)}


def quotes(tickers) -> dict:
    """{ticker: (last, change, change %)} on the previous close, from the live ticks where they flow, else asked for."""
    want = {t: x for t in tickers if (x := instrument(t))}
    if LINK.state != "on":                 # a symbol no one else has keeps its last price while Kite is lost
        return {t: (q["p"], q["p"] - q["c"], (q["p"] / q["c"] - 1) * 100) for t, x in want.items() if only(t) and (q := LAST.get(x["token"])) and q.get("c")}
    if not want:
        return {}
    now = time.monotonic()
    live = FEED.flowing()
    ask = {f"{x['ex']}:{x['sym']}": x["token"] for x in want.values()
           if not ((q := LAST.get(x["token"])) and q.get("c") and (now - q["got"] < 45 or live and x["token"] in FEED.on))}
    keys = list(ask)
    for i in range(0, len(keys), 400):
        try:
            got = run("market", "quote", *keys[i:i + 400], timeout=20, pace=_QUOTE_PACE)
        except KiteError as e:
            console.event("source", "failed", "Kite's quotes", once=f"kiteq|{e}", why=str(e), instead="the last ones known")
            break
        for k, r in got.items() if isinstance(got, dict) else ():
            if k not in ask or not isinstance(r, dict) or not r.get("last_price"):
                continue
            o = r.get("ohlc") or {}
            at = r.get("last_trade_time") or r.get("timestamp")
            try:
                at = int(pd.Timestamp(at).tz_localize(TZ).timestamp()) if at else None
            except (ValueError, TypeError):
                at = None
            LAST[ask[k]] = dict(p=float(r["last_price"]), c=float(o.get("close") or 0), v=r.get("volume"), o=o.get("open"), h=o.get("high"), l=o.get("low"), at=at, got=now)
    out = {}
    for t, x in want.items():
        q = LAST.get(x["token"])
        if q and q.get("c"):
            out[t] = (q["p"], q["p"] - q["c"], (q["p"] / q["c"] - 1) * 100)
    return out


def last_of(ticker: str) -> dict | None:
    """The last price known, as a tick has it. A formula's is worked out from its symbols' own: its value now, at the previous closes, and
    at the day's four prices (engine/formula.py, candle)."""
    if not F.is_(ticker):
        return LAST.get(x["token"]) if (x := instrument(ticker)) else None
    of = {}
    for t in F.legs(ticker):
        q = last_of(t)
        if not q or not q.get("c"):
            return None
        of[t] = q
    tree = F.tree(ticker)
    v = lambda k: round(float(F.value(tree, {t: q[k] for t, q in of.items()})), 8)      # noqa: E731
    p, c = v("p"), v("c")
    if not (math.isfinite(p) and math.isfinite(c)):
        return None
    out = dict(p=p, c=c, v=0, o=None, h=None, l=None, at=max((q.get("at") or 0 for q in of.values())), got=max(q.get("got") or 0 for q in of.values()))
    if all(q.get(k) for q in of.values() for k in "ohl"):
        o, h, l, _ = (round(float(x), 8) for x in F.candle(tree, {t: [q[k] for k in "ohlp"] for t, q in of.items()}))
        if all(math.isfinite(x) for x in (o, h, l)):
            out.update(o=o, h=h, l=l)
    return out


def priced_at(ticker: str) -> int | None:
    x = instrument(ticker)
    return (LAST.get(x["token"]) or {}).get("at") if x else None


# ── ticks ──────────────────────────────────────────────────────────────────
class Feed:
    """One `kite stream ticks` for the whole terminal. Kite allows few connections at a time and the command's symbols are fixed when it
    starts, so everything any open page watches shares one; when a page needs a symbol it lacks, a wider one is started and the old
    one is ended once the new one speaks."""
    MOST = 1000

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.on: frozenset[int] = frozenset()       # what the running stream was started with
        self.want: frozenset[int] = frozenset()
        self.proc = None
        self.last = None                            # the stream started last: `proc` once it speaks
        self.next = 0.0                             # not started again before this (monotonic), after one that failed
        self.heard = 0.0                            # when the last tick came (monotonic)
        self.hands: list = []                       # called with each tick
        self.wake = threading.Event()
        self.thread = None
        self.fails = 0
        self.ended = False

    def watch(self, tokens) -> None:
        w = frozenset(sorted(tokens)[:self.MOST])
        with self.lock:
            if w == self.want:
                return
            self.want = w
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._keep, daemon=True, name="anumaan-ticks")
                self.thread.start()
        self.wake.set()

    def flowing(self) -> bool:
        return self.proc is not None and self.proc.poll() is None and self.heard > 0 and time.monotonic() - self.heard < 90

    def stop(self) -> None:
        self.ended = True
        self.wake.set()
        _end(self.proc)

    def _keep(self) -> None:
        """Keeps the stream what the pages want, and brings it back when it ends."""
        idle = None
        while not self.ended:
            self.wake.wait(2.0)
            if self.wake.is_set():
                self.wake.clear()
                time.sleep(0.25)                     # a page opening asks for its charts one after another
            if self.ended:
                break
            want, alive = self.want, self.proc is not None and self.proc.poll() is None
            if not want:
                idle = idle or time.monotonic()
                if alive and time.monotonic() - idle > 30:      # nobody has looked for half a minute
                    _end(self.proc)
                    self.proc, self.on, self.heard = None, frozenset(), 0.0
                continue
            idle = None
            if alive and want <= self.on and (len(self.on) < 40 or len(want) * 2 > len(self.on)):
                continue
            if LINK.look() != "on":
                continue
            if time.monotonic() < self.next:
                continue
            self._start(want if not alive else want | (self.on if len(self.on) < 400 else frozenset()))

    def _start(self, tokens: frozenset[int]) -> None:
        exe = program()
        if not exe:
            return
        args = [exe, "--json", "stream", "ticks", "--mode", "full", "--limit", "0", "--timeout-seconds", "0"]
        for t in sorted(tokens):
            args += ["--token", str(t)]
        try:
            p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **_QUIET)
        except OSError as e:
            self.fails += 1
            console.event("source", "failed", "Kite's ticks", once=f"kitet|{e}", why=str(e))
            return
        old, spoke, self.last = self.proc, threading.Event(), p
        threading.Thread(target=self._read, args=(p, spoke), daemon=True, name="anumaan-tick-reader").start()
        spoke.wait(6 if old is not None and old.poll() is None else 0.5)
        if p.poll() is not None:                     # it ended at once: the one before goes on, if there is one
            return
        self.proc, self.on = p, tokens
        if old is not None:
            _end(old)

    def _read(self, p, spoke: threading.Event) -> None:
        tail = b""
        for line in p.stdout:
            try:
                k = json.loads(line)
                token, px = k["instrument_token"], k.get("last_price")
            except (ValueError, KeyError, TypeError):
                tail = (tail + line)[-600:]
                continue
            if not px:
                continue
            spoke.set()
            self.fails, self.next, self.heard = 0, 0.0, time.monotonic()
            was = LAST.get(token) or {}
            q = LAST[token] = dict(p=px, c=k.get("close") or was.get("c") or 0, v=k.get("volume"), o=k.get("open"), h=k.get("high"), l=k.get("low"),
                                   at=k.get("last_trade_time") or k.get("exchange_time") or int(time.time()), got=self.heard)
            for f in list(self.hands):
                try:
                    f(token, q)
                except Exception:  # noqa: BLE001 - one listener's trouble is not the feed's
                    pass
        p.wait()
        if p in (self.proc, self.last) and self.want and not self.ended:
            self.fails += 1
            self.next = time.monotonic() + min(60, 2 ** self.fails)
            try:
                why = json.loads(tail).get("error", {}).get("message", "")
            except ValueError:
                why = tail.decode("utf-8", "replace").strip()
            if _signed_out("", why):
                LINK.lost("signed out", why)
            console.event("source", "failed", "Kite's ticks", once=f"kitet|{why}", why=why or f"the stream ended ({p.returncode})")
        spoke.set()


def _end(p) -> None:
    if p is None or p.poll() is not None:
        return
    try:
        p.terminate()
        p.wait(2)
    except Exception:  # noqa: BLE001
        try:
            p.kill()
        except OSError:
            pass


# The code can be read again under a running server (boot.py): the stream of the copy before is ended, or two would run.
FEED = Feed()
_before = boot.kept("kite feed", list)
while _before:
    _before.pop()()
_before.append(FEED.stop)
import atexit  # noqa: E402

atexit.register(FEED.stop)


def forget() -> None:
    """Refresh: ask for everything again."""
    with _KLOCK:
        _KEPT.clear()
    LINK.at = 0.0 if LINK.state != "on" else LINK.at
