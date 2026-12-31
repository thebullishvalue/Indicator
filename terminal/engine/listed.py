"""What is listed on NSE and BSE, from the exchanges' own files, asked for again every day while the terminal runs.

NSE publishes its shares, funds, index members and futures lots as lists. BSE's is made from its daily price files: every share
that traded, with its symbol, its number (500325), its name and its ISIN. The same ISIN on both exchanges is the same share; the
same letters are not (KALYANI is one company on NSE and another on BSE). BSE's indices come from its daily index file, and what
Yahoo calls one is looked up by its name, one at a time behind the page. Nasdaq's daily list of US symbols says which letters
mean another company there (META).

Nothing here is a list kept by hand. The page never waits: it reads the last copy, and a thread asks for the next (keep). An
exchange that does not answer leaves the copy that is there. The files in the repository (symbols.json, lots.json, renewed
weekly by scripts/update_symbols.py) serve NSE until the first answer."""
from __future__ import annotations

import csv
import io
import json
import logging
import os
import re
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve()
SEED, SEED_LOTS = HERE.parents[1] / "ui" / "static" / "bridge" / "symbols.json", HERE.with_name("lots.json")
NSE = "https://nsearchives.nseindia.com/content/"
BSE = "https://www.bseindia.com/"
US = "https://www.nasdaqtrader.com/dynamic/SymDir/"
FRESH, AGAIN = 12 * 3600, 15 * 60          # seconds a copy is good for; and before asking again after a failure
PACE, NONE_FOR = 2.0, 7 * 86400            # seconds between look-ups of indices at Yahoo; and how long "Yahoo has none" is believed
FIRST_DAYS, GONE = 10, 90                  # BSE sessions read at first: a share may not trade every day; days unseen before one is let go
TIDY = re.compile(r"[\s.,]+(LIMITED|LTD\.?)$", re.I)
_log = logging.getLogger("anumaan.listed")


def _get(url: str) -> bytes:
    import requests
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    return r.content


def _table(raw: bytes, enc: str = "utf-8") -> list[dict]:
    return [{(k or "").strip(): (v or "").strip() for k, v in x.items() if not isinstance(v, list)} for x in csv.DictReader(io.StringIO(raw.decode(enc, "replace")))]


# ── NSE ────────────────────────────────────────────────────────────────────
def nse_lots_now() -> dict[str, int]:
    """{symbol: units in one futures contract}, the nearest expiry's."""
    out = {}
    for x in csv.reader(io.StringIO(_get(NSE + "fo/fo_mktlots.csv").decode("utf-8", "replace"))):
        size = next((c.strip() for c in x[2:] if c.strip().isdigit()), None)
        if len(x) > 2 and size and int(size) > 0:
            out[x[1].strip().upper()] = int(size)
    if len(out) < 100 or "NIFTY" not in out:
        raise ValueError(f"only {len(out)} futures lots")
    return dict(sorted(out.items()))


def nse_now() -> tuple[list[list], list[str]]:
    """([[symbol, name, S share | F fund, 0 in the Nifty 50 | 1 in the Nifty 500 | 2]], their ISINs)."""
    seen, isins = {}, []
    for file, sym, desc, isin, kind, enc in (("equities/EQUITY_L.csv", "SYMBOL", "NAME OF COMPANY", "ISIN NUMBER", "S", "utf-8"),
                                             ("equities/eq_etfseclist.csv", "Symbol", "Underlying Asset", "ISINNumber", "F", "cp1252")):
        for x in _table(_get(NSE + file), enc):
            if x.get(sym):
                seen.setdefault(x[sym].upper(), [x[sym].upper(), re.sub(r"\s+(Limited|Ltd\.?)$", "", re.sub(r"\s+", " ", x[desc])), kind, 2])
                isins.append(x.get(isin, ""))
    shares, funds = (sum(r[2] == k for r in seen.values()) for k in "SF")
    if shares < 1500 or funds < 100:
        raise ValueError(f"too few names ({shares} shares, {funds} funds)")
    for k, name in ((1, "ind_nifty500list.csv"), (0, "ind_nifty50list.csv")):
        got = [x["Symbol"].upper() for x in _table(_get(NSE + "indices/" + name)) if x.get("Symbol")]
        if len(got) < (450 if k else 45):
            raise ValueError(f"{name}: only {len(got)} names")
        for s in got:
            if s in seen:
                seen[s][3] = k
    return sorted(seen.values()), sorted({i for i in isins if i})


# ── BSE ────────────────────────────────────────────────────────────────────
def _said(name: str) -> str:
    """A company's name as a reader writes it. BSE's file cuts names at 30 letters and has many in capitals."""
    n = re.sub(r"\s+", " ", name).strip()
    whole = TIDY.sub("", n)
    if len(n) == 30 and whole == n:
        whole = re.sub(r"\s+(L|LI|LIM|LIMI|LIMIT|LIMITE|LT)$", "", n, flags=re.I)
        whole += "…" if whole == n else ""
    return " ".join(w if len(w) < 4 and w not in ("AND", "THE", "OF", "FOR") else w.capitalize() for w in whole.split(" ")) if whole == whole.upper() else whole


def bse_day(raw: bytes) -> list[list]:
    """[[number, symbol, name, S | M (its SME board) | F, ISIN]] of one day's price file; [] for a day without one. What a paper is stands
    in its ISIN: INF is a fund, and the two letters after the issuer are 01 for a share, 23 and 25 for the units of a trust."""
    if not raw.startswith(b"TradDt"):
        return []
    out = []
    for x in _table(raw):
        i, s = x.get("ISIN", ""), x.get("TckrSymb", "").upper()
        fund = i.startswith("INF")
        if s and x.get("FinInstrmId", "").isdigit() and (fund or i.startswith("IN") and i[2:3] != "0" and i[7:9] in ("01", "23", "25")):
            out.append([x["FinInstrmId"], s, _said(x.get("FinInstrmNm", "")), "F" if fund else "M" if x.get("SctySrs", "").startswith("M") else "S", i])
    return out


def _days(n: int) -> list[str]:
    """The last n weekdays up to today in India, newest first."""
    out, t = [], time.time() + 19800
    while len(out) < n:
        g = time.gmtime(t)
        if g.tm_wday < 5:
            out.append(time.strftime("%Y%m%d", g))
        t -= 86400
    return out


def bse_now(kept: dict) -> dict:
    """BSE's shares, {number: [symbol, name, kind, ISIN, last day seen]}, brought up to date with the sessions not read yet."""
    done, book = set(kept.get("days") or []), {k: list(v) for k, v in (kept.get("book") or {}).items()}
    want = [d for d in _days(FIRST_DAYS + 5) if d not in done]

    def one(d: str):
        try:
            return d, bse_day(_get(f"{BSE}download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{d}_F_0000.CSV"))
        except Exception as e:  # noqa: BLE001 - another day's file has most of the same names
            _log.info("BSE's file of %s: %s", d, e)
            return d, []
    with ThreadPoolExecutor(3) as pool:
        for d, rows in sorted(pool.map(one, want)):
            if len(rows) < 2000:
                continue
            done.add(d)
            for code, s, name, kind, isin in rows:
                if code not in book or d >= book[code][4]:
                    book[code] = [s, name, kind, isin, d]
    if len(book) < 3000:
        raise ValueError(f"only {len(book)} names")
    old = time.strftime("%Y%m%d", time.gmtime(time.time() - GONE * 86400))
    return dict(days=sorted(done)[-40:], book={k: v for k, v in book.items() if v[4] >= old})


def bse_indices_now() -> list[list[str]]:
    """[[symbol, name]] of BSE's indices, from the last session's index file."""
    for d in _days(8):
        try:
            rows = _table(_get(f"{BSE}bsedata/Index_Bhavcopy/INDEXSummary_{d[6:]}{d[4:6]}{d[:4]}.csv"))
        except Exception:  # noqa: BLE001 - no file yet today, or a holiday
            continue
        out = [[x["IndexID"].upper(), re.sub(r"\s+", " ", x["IndexName"])] for x in rows if x.get("IndexID") and x.get("IndexName")]
        if len(out) >= 20:
            return out
    raise ValueError("no index file in the last eight weekdays")


# ── the United States ──────────────────────────────────────────────────────
def us_now() -> dict[str, str]:
    """{symbol: name} of what is listed in the United States, from Nasdaq's daily files of its own and the other exchanges' symbols."""
    out = {}
    for file, sym in (("nasdaqlisted.txt", "Symbol"), ("otherlisted.txt", "ACT Symbol")):
        for x in csv.DictReader(io.StringIO(_get(US + file).decode("utf-8", "replace")), delimiter="|"):
            if x.get("Test Issue") == "N" and x.get(sym):
                n = re.split(r" - | (?:Class [A-Z] |American Depositary|Common St|Ordinary Sh|Common Sh)", x["Security Name"])[0]
                out[x[sym].strip()] = TIDY.sub("", re.sub(r",? Inc\.?$", "", n.strip()))
    if len(out) < 5000:
        raise ValueError(f"only {len(out)} symbols")
    return out


# ── the copy in use ────────────────────────────────────────────────────────
def folder() -> Path:
    """Where the copy lives: a folder of this user's in the temp folder. Streamlit serves it to the page (ui/components.py)."""
    p = Path(os.environ.get("ANUMAAN_LISTS") or Path(tempfile.gettempdir()) / f"anumaan-lists-{os.getuid() if hasattr(os, 'getuid') else 'me'}")
    try:
        p.mkdir(mode=0o700, parents=True, exist_ok=True)
        if hasattr(os, "getuid") and p.stat().st_uid != os.getuid():
            raise OSError("another user's folder")
        return p
    except OSError:
        return Path(tempfile.mkdtemp(prefix="anumaan-lists-"))


FOLDER = folder()


def OFF() -> bool:
    """Tests, and whoever sets ANUMAAN_LISTS_OFF, ask nobody."""
    return bool(os.environ.get("ANUMAAN_LISTS_OFF"))


def _write(name: str, obj) -> None:
    tmp = FOLDER / f".{name}.{os.getpid()}"
    tmp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, FOLDER / name)


def _read(p: Path, other):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return other


class Lists:
    """names {NSE symbol: (company, tier)} · funds · lots · bse {symbol: (name, kind, number, also on NSE)} · codes {number: symbol} ·
    indices {symbol: name} · yahoo {index symbol: Yahoo's ticker} · us {symbol: company}, for the symbols BSE has too."""

    def __init__(self) -> None:
        self.lock, self.thread, self.tried = threading.Lock(), None, -1e9
        self.asked: dict[str, float] = {}
        self.use(_read(FOLDER / "kept.json", {}))

    def use(self, kept: dict) -> None:
        rows = kept.get("nse") or _read(SEED, [])
        book, isins = (kept.get("bse") or {}).get("book") or {}, set(kept.get("isins") or [])
        names, bse = {r[0]: (r[1], r[3]) for r in rows}, {}
        for code, (s, name, kind, isin, day) in sorted(book.items(), key=lambda kv: kv[1][4]):      # a symbol used twice: the one seen last
            both = isin in isins and s in names
            bse[s] = (names[s][0] if both else name, kind, code, both)
        self.kept, self.names, self.bse = kept, names, bse
        self.funds = frozenset(f"{r[0]}.NS" for r in rows if r[2] == "F")
        self.lots = kept.get("lots") or _read(SEED_LOTS, {})
        self.codes = {v[2]: s for s, v in bse.items()}
        self.indices = {s: n for s, n in kept.get("indices") or [] if s not in bse}
        self.yahoo, self.none = dict(kept.get("yahoo") or {}), dict(kept.get("none") or {})
        self.us = kept.get("us") or {}
        self.of = {y: s for s, y in self.yahoo.items() if y}
        self.version = f"{int(kept.get('at') or 0)}.{int(kept.get('seen') or 0)}"

    def page(self) -> dict:
        """The lists as the search in the browser reads them (palette.js)."""
        return dict(n=self.kept.get("nse") or _read(SEED, []), b=[[s, v[0], v[1], v[2]] for s, v in self.bse.items() if not v[3]],
                    d=[[s, v[2]] for s, v in self.bse.items() if v[3]], i=[[s, n] for s, n in self.indices.items() if s in self.yahoo], u=self.us)

    def renew(self) -> None:
        """Ask each exchange; what one does not answer stays as it was."""
        kept, failed = dict(self.kept), []

        def ask(what: str, fn) -> None:
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                failed.append(what)
                _log.warning("%s could not be renewed, the last copy stays: %s", what, e)

        def nse() -> None:
            rows, isins = nse_now()
            if len({r[0] for r in rows} & set(self.names)) < 0.9 * len(self.names):
                raise ValueError("a tenth of the names would go: a broken list, not delistings")
            kept["nse"], kept["isins"] = rows, isins
        ask("NSE's list", nse)
        ask("NSE's lots", lambda: kept.__setitem__("lots", nse_lots_now()))
        ask("BSE's list", lambda: kept.__setitem__("bse", bse_now(kept.get("bse") or {})))
        ask("BSE's indices", lambda: kept.__setitem__("indices", bse_indices_now()))
        ask("the US symbols", lambda: kept.__setitem__("us", self._shared(us_now(), kept)))
        if len(failed) < 5:
            with self.lock:
                kept.update(at=time.time(), yahoo=self.yahoo, none=self.none)
                self._keep(kept)
        self.ok = not failed
        self._indices()

    @staticmethod
    def _shared(us: dict, kept: dict) -> dict:
        here = {v[0] for v in ((kept.get("bse") or {}).get("book") or {}).values()} | {s for s, _ in kept.get("indices") or []}
        return {s: n for s, n in us.items() if s in here}

    def _waiting(self) -> list[str]:
        return [s for s in self.indices if s not in self.yahoo and time.time() - self.none.get(s, 0) > NONE_FOR]

    def _indices(self) -> None:
        """What Yahoo calls each index, one at a time and not in a hurry: Yahoo turns away a server that asks quickly."""
        for sym in self._waiting():
            time.sleep(PACE)
            try:
                self._look_up(sym)
            except Exception as e:  # noqa: BLE001 - Yahoo is not answering: the rest another time
                _log.info("BSE's indices at Yahoo: %s", e)
                self.ok = False
                break
        if len(self.yahoo) != self.kept.get("seen"):
            with self.lock:
                self._keep({**self.kept, "seen": len(self.yahoo)})          # the pages read the list once more, not once for each index

    def _look_up(self, sym: str) -> None:
        got = yahoo_index(sym, self.indices[sym])
        with self.lock:
            if got:
                self._keep({**self.kept, "yahoo": {**self.yahoo, sym: got}, "none": self.none})
            else:
                self._keep({**self.kept, "yahoo": self.yahoo, "none": {**self.none, sym: int(time.time())}})

    def _keep(self, kept: dict) -> None:
        self.use(kept)
        try:
            _write("listed.json", self.page())
            _write("kept.json", kept)
        except OSError as e:
            _log.warning("the lists could not be written: %s", e)
        from . import formula
        formula.known.cache_clear()

    ok = True

    def keep(self) -> None:
        """Called by every page: starts the asking when the copy is old. Never waits."""
        now = time.time()
        fresh = now - float(self.kept.get("at") or 0) < FRESH and self.ok
        if fresh and not self._waiting() or time.monotonic() - self.tried < AGAIN or OFF():
            return
        with self.lock:
            if self.thread and self.thread.is_alive():
                return
            self.tried = time.monotonic()
            self.thread = threading.Thread(target=self._indices if fresh else self.renew, daemon=True, name="anumaan-lists")
            self.thread.start()

    # ── questions ──
    def company(self, ex: str, sym: str) -> str:
        """The company behind a symbol of NSE's or BSE's, "" where it is not known."""
        if ex == "BSE":
            return (self.bse.get(sym) or ("",))[0] or self.indices.get(sym, "")
        return self.names.get(sym, ("", 0))[0]

    def twin(self, ticker: str) -> str | None:
        """The same share on NSE: RELIANCE.NS for RELIANCE.BO, None for one listed on BSE alone."""
        return ticker[:-3] + ".NS" if ticker.endswith(".BO") and (self.bse.get(ticker[:-3]) or (0, 0, 0, False))[3] else None

    def share(self, text: str) -> str | None:
        """BSE's symbol for its number (500325), or None."""
        return self.codes.get(text) if re.fullmatch(r"\d{6}", text) else None

    def index(self, sym: str) -> str | None:
        """The ticker of a BSE index: Yahoo's, looked up once by the index's name, else BSE's own, which Kite knows. None for no index."""
        if sym not in self.indices:
            return None
        if sym not in self.yahoo and time.time() - self.none.get(sym, 0) > NONE_FOR and time.monotonic() - self.asked.get(sym, -1e9) > AGAIN and not OFF():
            self.asked[sym] = time.monotonic()
            try:
                self._look_up(sym)
            except Exception as e:  # noqa: BLE001 - asked again later
                _log.info("Yahoo's name for %s: %s", sym, e)
        return self.yahoo.get(sym) or f"{sym}.BO"


def _bare(name: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"\b(S&P|BSE|INDEX)\b", " ", name.upper()))


def yahoo_index(sym: str, name: str) -> str | None:
    """Yahoo's ticker of the BSE index of this name: an index on BSE whose own name is the same but for "S&P", "BSE" and "Index".
    None where Yahoo has none; raises where Yahoo does not answer."""
    import yfinance as yf
    for q in dict.fromkeys((name, sym)):
        for r in yf.Search(q, max_results=8, news_count=0, lists_count=0).quotes:
            if r.get("quoteType") == "INDEX" and str(r.get("symbol", "")).endswith(".BO") and _bare(r.get("shortname") or r.get("longname") or "") in (_bare(name), _bare(sym)):
                return r["symbol"]
    return None


LISTS = Lists()
