"""Market data for the terminal: bars from Yahoo Finance (and from Zerodha's Kite CLI where it is signed in, engine/kite.py), the timeframes the chart offers, and the lower-timeframe
bars the volume profile spreads volume with.

Yahoo limits how far back intraday bars go (1m: 7 days; 2m-30m: 60 days; 1h: 730 days). The script's intrabar
timeframe is mapped to the nearest one Yahoo serves at or below it; bars older than Yahoo's intraday history fall
back to an even spread over the bar's range, exactly as the script does where intrabar data does not reach.
"""
from __future__ import annotations

import numbers
import functools
import math
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

from logger_config import console

from . import formula as F, kite as KT
from .listed import LISTS
from .profile import ltf_seconds, session_bars


def _missed(what: str, e: Exception, instead: str = "") -> None:
    """A request to Yahoo that failed, said once per symbol until it says something else."""
    console.event("source", "failed", what, once=f"yahoo|{what}", why=f"{type(e).__name__}: {e}", instead=instead)



@dataclass(frozen=True)
class Timeframe:
    label: str          # what the toolbar shows
    sec: int            # timeframe.in_seconds()
    yf: str             # Yahoo interval fetched
    period: str         # how far back Yahoo serves it
    resample: str | None = None


TIMEFRAMES = {
    "1m": Timeframe("1m", 60, "1m", "7d"),
    "5m": Timeframe("5m", 300, "5m", "60d"),
    "15m": Timeframe("15m", 900, "15m", "60d"),
    "30m": Timeframe("30m", 1800, "30m", "60d"),
    "1h": Timeframe("1h", 3600, "60m", "730d"),
    "4h": Timeframe("4h", 14400, "60m", "730d", resample="4h"),
    "D": Timeframe("D", 86400, "1d", "max"),
    "W": Timeframe("W", 604800, "1wk", "max"),
    "M": Timeframe("M", 2628000, "1mo", "max"),
}

# Pine intrabar seconds -> the Yahoo interval used for it (the nearest Yahoo serves, never coarser).
_LTF_YF = {60: ("1m", "7d", None), 120: ("2m", "60d", None), 180: ("2m", "60d", None), 300: ("5m", "60d", None),
           600: ("5m", "60d", None), 900: ("15m", "60d", None), 1800: ("30m", "60d", None), 3600: ("60m", "730d", None),
           7200: ("60m", "730d", "2h"), 14400: ("60m", "730d", "4h"), 86400: ("1d", "max", None)}
_PINE_LTF_NAME = {60: "1", 120: "2", 180: "3", 300: "5", 600: "10", 900: "15", 1800: "30", 3600: "60", 7200: "120",
                  14400: "240", 86400: "D"}

# The watchlist, in the sections and order of the user's TradingView list:
# (display, Yahoo ticker, exchange, description, section, decimals shown).
# Yahoo serves no Nifty futures (NIFTY1!), no MCX contracts (GOLD1!, SILVER1!) and no spot gold or silver: COMEX's front-month
# futures stand in for TradingView's spot GOLD and SILVER, and the Indian futures join the list while Kite is connected (watchlist()).
WATCHLIST = [
    ("NIFTY", "^NSEI", "NSE", "Nifty 50 Index", "India", 2),
    ("SENSEX", "^BSESN", "BSE", "S&P BSE Sensex Index", "India", 2),
    ("BANKNIFTY", "^NSEBANK", "NSE", "Nifty Bank Index", "India", 2),
    ("CNXMIDCAP", "NIFTY_MIDCAP_100.NS", "NSE", "Nifty Midcap 100 Index", "India", 2),
    ("CNXSMALLCAP", "^CNXSC", "NSE", "Nifty Smallcap 100 Index", "India", 2),
    ("NIFTY_MICROCAP250", "NIFTY_MICROCAP250.NS", "NSE", "Nifty Microcap 250 Index", "India", 2),
    ("INDIAVIX", "^INDIAVIX", "NSE", "India VIX Index", "India", 4),
    ("USDINR", "INR=X", "FX", "U.S. Dollar / Indian Rupee", "India", 4),
    # NSE's sector indices, by their TradingView names
    ("CNXIT", "^CNXIT", "NSE", "Nifty IT Index", "Sectors", 2),
    ("CNXFINANCE", "NIFTY_FIN_SERVICE.NS", "NSE", "Nifty Financial Services Index", "Sectors", 2),
    ("CNXAUTO", "^CNXAUTO", "NSE", "Nifty Auto Index", "Sectors", 2),
    ("CNXPHARMA", "^CNXPHARMA", "NSE", "Nifty Pharma Index", "Sectors", 2),
    ("CNXFMCG", "^CNXFMCG", "NSE", "Nifty FMCG Index", "Sectors", 2),
    ("CNXMETAL", "^CNXMETAL", "NSE", "Nifty Metal Index", "Sectors", 2),
    ("CNXENERGY", "^CNXENERGY", "NSE", "Nifty Energy Index", "Sectors", 2),
    ("CNXREALTY", "^CNXREALTY", "NSE", "Nifty Realty Index", "Sectors", 2),
    ("CNXPSUBANK", "^CNXPSUBANK", "NSE", "Nifty PSU Bank Index", "Sectors", 2),
    ("CNXINFRA", "^CNXINFRA", "NSE", "Nifty Infrastructure Index", "Sectors", 2),
    ("CNXMEDIA", "^CNXMEDIA", "NSE", "Nifty Media Index", "Sectors", 2),
    ("ES1!", "ES=F", "CME", "E-mini S&P 500 Futures", "United States", 2),
    ("US10Y", "^TNX", "TVC", "US Government Bonds 10 YR Yield", "United States", 3),
    ("DXY", "DX-Y.NYB", "ICE", "U.S. Dollar Index", "United States", 3),
    ("SPX", "^GSPC", "SP", "S&P 500 Index", "United States", 2),
    ("NDX", "^NDX", "NASDAQ", "Nasdaq 100 Index", "United States", 2),
    ("DJI", "^DJI", "DJ", "Dow Jones Industrial Average", "United States", 2),
    ("VIX", "^VIX", "CBOE", "CBOE Volatility Index", "United States", 2),
    ("NI225", "^N225", "TVC", "Nikkei 225 Index", "World", 2),
    ("HSI", "^HSI", "HSI", "Hang Seng Index", "World", 2),
    ("UKX", "^FTSE", "FTSE", "FTSE 100 Index", "World", 2),
    ("DAX", "^GDAXI", "XETR", "DAX Index", "World", 2),
    ("CT2!", "CT=F", "ICE", "Cotton No. 2 Futures", "Commodities", 2),
    ("GOLD", "GC=F", "COMEX", "Gold · COMEX futures", "Commodities", 2),
    ("SILVER", "SI=F", "COMEX", "Silver · COMEX futures", "Commodities", 3),
    ("USOIL", "CL=F", "NYMEX", "WTI Crude Oil · NYMEX futures", "Commodities", 2),
    ("UKOIL", "BZ=F", "ICE", "Brent Crude Oil · ICE futures", "Commodities", 2),
    ("NATURALGAS", "NG=F", "NYMEX", "Natural Gas · NYMEX futures", "Commodities", 3),
    ("COPPER", "HG=F", "COMEX", "Copper · COMEX futures", "Commodities", 4),
    ("PLATINUM", "PL=F", "NYMEX", "Platinum · NYMEX futures", "Commodities", 2),
    ("EURUSD", "EURUSD=X", "FX", "Euro / U.S. Dollar", "Forex", 5),
    ("GBPUSD", "GBPUSD=X", "FX", "British Pound / U.S. Dollar", "Forex", 5),
    ("USDJPY", "USDJPY=X", "FX", "U.S. Dollar / Japanese Yen", "Forex", 3),
    ("EURINR", "EURINR=X", "FX", "Euro / Indian Rupee", "Forex", 4),
    ("BTCUSD", "BTC-USD", "CRYPTO", "Bitcoin / U.S. Dollar", "Crypto", 2),
    ("ETHUSD", "ETH-USD", "CRYPTO", "Ethereum / U.S. Dollar", "Crypto", 2),
    ("SOLUSD", "SOL-USD", "CRYPTO", "Solana / U.S. Dollar", "Crypto", 3),
    ("XRPUSD", "XRP-USD", "CRYPTO", "XRP / U.S. Dollar", "Crypto", 4),
    # The thirty ETFs of Samhita's Summary Report.xlsx, in its order, by their NSE symbols.
    ("AUTOIETF", "AUTOIETF.NS", "NSE", "ICICI Prudential Nifty Auto ETF", "ETFs", 2),
    ("COMMOIETF", "COMMOIETF.NS", "NSE", "ICICI Prudential Nifty Commodities ETF", "ETFs", 2),
    ("CONSUMIETF", "CONSUMIETF.NS", "NSE", "ICICI Prudential Nifty Consumption ETF", "ETFs", 2),
    ("CPSEETF", "CPSEETF.NS", "NSE", "CPSE ETF", "ETFs", 2),
    ("ECAPINSURE", "ECAPINSURE.NS", "NSE", "Edelweiss BSE Capital Markets & Insurance ETF", "ETFs", 2),
    ("EVINDIA", "EVINDIA.NS", "NSE", "Mirae Asset Nifty EV and New Age Automotive ETF", "ETFs", 2),
    ("FINIETF", "FINIETF.NS", "NSE", "ICICI Prudential Nifty Financial Serv. Ex-Bank ETF", "ETFs", 2),
    ("FMCGIETF", "FMCGIETF.NS", "NSE", "ICICI Prudential Nifty FMCG ETF", "ETFs", 2),
    ("HEALTHIETF", "HEALTHIETF.NS", "NSE", "ICICI Prudential Nifty Healthcare ETF", "ETFs", 2),
    ("INFRAIETF", "INFRAIETF.NS", "NSE", "ICICI Prudential Nifty Infrastructure ETF", "ETFs", 2),
    ("ITIETF", "ITIETF.NS", "NSE", "ICICI Prudential Nifty IT ETF", "ETFs", 2),
    ("MAKEINDIA", "MAKEINDIA.NS", "NSE", "Mirae Asset Nifty India Manufacturing ETF", "ETFs", 2),
    ("METALIETF", "METALIETF.NS", "NSE", "ICICI Prudential Nifty Metal ETF", "ETFs", 2),
    ("MIDCAPIETF", "MIDCAPIETF.NS", "NSE", "ICICI Prudential Nifty Midcap 150 ETF", "ETFs", 2),
    ("MNC", "MNC.NS", "NSE", "Kotak Nifty MNC ETF", "ETFs", 2),
    ("MODEFENCE", "MODEFENCE.NS", "NSE", "Motilal Oswal Nifty India Defence ETF", "ETFs", 2),
    ("MONIFTY500", "MONIFTY500.NS", "NSE", "Motilal Oswal Nifty 500 ETF", "ETFs", 2),
    ("MOREALTY", "MOREALTY.NS", "NSE", "Motilal Oswal Nifty Realty ETF", "ETFs", 2),
    ("MOSMALL250", "MOSMALL250.NS", "NSE", "Motilal Oswal Nifty Smallcap 250", "ETFs", 2),
    ("NIFTYIETF", "NIFTYIETF.NS", "NSE", "ICICI Prudential Nifty 50 ETF", "ETFs", 2),
    ("OILIETF", "OILIETF.NS", "NSE", "ICICI Prudential Nifty Oil & Gas ETF", "ETFs", 2),
    ("PSUBNKIETF", "PSUBNKIETF.NS", "NSE", "ICICI Prudential Nifty PSU Bank ETF", "ETFs", 2),
    ("PVTBANIETF", "PVTBANIETF.NS", "NSE", "ICICI Prudential Nifty Private Bank ETF", "ETFs", 2),
    ("TNIDETF", "TNIDETF.NS", "NSE", "Tata Nifty India Digital ETF", "ETFs", 2),
    ("GROWWPOWER", "GROWWPOWER.NS", "NSE", "Groww BSE Power ETF", "ETFs", 2),
    ("CHEMICAL", "CHEMICAL.NS", "NSE", "Kotak Nifty Chemicals ETF", "ETFs", 2),
    ("GOLDIETF", "GOLDIETF.NS", "NSE", "ICICI Prudential Gold ETF", "ETFs", 2),
    ("SILVERIETF", "SILVERIETF.NS", "NSE", "ICICI Prudential Silver ETF", "ETFs", 2),
    ("MASPTOP50", "MASPTOP50.NS", "NSE", "Mirae Asset S&P 500 Top 50 ETF", "ETFs", 2),
    ("MON100", "MON100.NS", "NSE", "Motilal Oswal NASDAQ 100 ETF", "ETFs", 2),
]


def watchlist() -> list[tuple]:
    """The watchlist, with India's futures after its indices while Kite is connected."""
    more = KT.front_rows()
    k = next(i for i, w in enumerate(WATCHLIST) if w[4] == "Sectors")
    return WATCHLIST[:k] + more + WATCHLIST[k:] if more else WATCHLIST


SECTIONS = ["India", "Futures", "Sectors", "United States", "World", "Commodities", "Forex", "Crypto", "ETFs"]
# Sections added after the first list start folded, so the list a viewer knows keeps its shape until they open them.
FOLDED_AT_FIRST = ["Sectors", "World", "Forex"]

# TradingView symbols Yahoo does not carry, and what to open instead.
_KITE = "comes from Zerodha's Kite, which needs the terminal running on your own computer with Kite CLI signed in"
UNAVAILABLE = {
    "NIFTY1!": f"The Nifty future {_KITE}. NIFTY, the cash index, opens without it.",
    "BANKNIFTY1!": f"The Bank Nifty future {_KITE}. BANKNIFTY, the cash index, opens without it.",
    "GOLD1!": f"MCX gold {_KITE}. GOLD (COMEX gold futures) opens without it.",
    "SILVER1!": f"MCX silver {_KITE}. SILVER (COMEX silver futures) opens without it.",
    "CRUDEOIL1!": f"MCX crude oil {_KITE}. USOIL (NYMEX WTI futures) opens without it.",
    "NATURALGAS1!": f"MCX natural gas {_KITE}. NATURALGAS (NYMEX futures) opens without it.",
    "COPPER1!": f"MCX copper {_KITE}. COPPER (COMEX futures) opens without it.",
    "XAUUSD": "Spot gold is not on Yahoo. GOLD (COMEX gold futures) is the nearest.",
    "XAGUSD": "Spot silver is not on Yahoo. SILVER (COMEX silver futures) is the nearest.",
}
# India's futures by the exchange that lists them, as TradingView writes the nearest contract: GOLD1! is MCX:GOLD1!
_NSE_FRONT = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50"}


def _on_bse(name: str) -> bool:
    """Whether BSE alone has futures of this name: one of its indices, or what Kite lists there."""
    return name not in _NSE_FRONT and (name == "SENSEX" or name in LISTS.indices or f"BFO:{name}" in KT.LINK.fronts and f"NFO:{name}" not in KT.LINK.fronts)


def _future(ex: str, tk: str) -> str | None:
    """The ticker of an Indian future or option as the terminal keeps it (MCX:GOLD1!, NFO:NIFTY1!), or None when it is not one."""
    front = re.fullmatch(r"(.+?)([12])!", tk)
    if not ex and (m := re.fullmatch(rf"(.+?)\d\d(?:{'|'.join(KT.MONTHS)})FUT", tk)):         # CRUDEOILM27FEBFUT: its name says whose it is
        return f"{'MCX' if m[1] in KT.COMMODITY else 'BFO' if _on_bse(m[1]) else 'NFO'}:{tk}"
    if ex in KT.ONLY:
        return f"{ex}:{tk}" if front or re.search(r"\d\w*FUT$|\d(CE|PE)$", tk) else f"{ex}:{tk}1!"
    if not front:
        return None
    if ex in ("NSE", "BSE", "NSEIX") or not ex and front[1] in _NSE_FRONT:
        return f"{'BFO' if ex == 'BSE' else 'NFO'}:{tk}"
    return f"MCX:{tk}" if not ex and front[1] in KT.COMMODITY else f"BFO:{tk}" if not ex and _on_bse(front[1]) else None


def hint(symbol: str) -> str:
    """Why a symbol has no data, when it is one we know about, else how to type one."""
    if (t := formula_in(clean_symbol(symbol))) is not None:
        lost = next((x for x in F.symbols(t) if KT.only(resolve(x)[1]) and not KT.serves(resolve(x)[1])), None)
        return f"There are no prices here for {lost}. {hint(lost)}" if lost else "One of its symbols has no prices, or they never trade at the same time."
    ex, _, s = symbol.strip().upper().rpartition(":")
    if s not in UNAVAILABLE and _future(ex, s):
        if KT.LINK.state == "on":
            return "Kite lists no such contract, or it has expired. Search by its name: gold, crude, nifty."
        return f"This contract {_KITE}."
    if s not in UNAVAILABLE and ex and ex not in SUFFIX and ex not in US and ex not in COINS and ex not in PAIRS:
        return f"The terminal does not know the exchange {ex}. Search by the company's name instead."
    return UNAVAILABLE.get(s, "Try the company's name, or a Yahoo ticker (AAPL, GC=F).")


SYMBOL_MAX = 1200        # a formula of thirty symbols


def clean_symbol(symbol) -> str:
    """A symbol as typed, linked or stored, holding only what a ticker or a formula can (letters, digits, . : = ^ & % ! _ - + * / ( ) and spaces):
    a link or a shared workspace cannot put markup on the page through it. '' when nothing is left."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w.:=^&%!+*/()\- ]", "", str(symbol or "").translate(F.SIGNS))).strip()[:SYMBOL_MAX]


# TradingView's exchange prefixes and the ending Yahoo gives the same exchange (help.yahoo.com/kb/SLN2310.html; one share of
# each was quoted by Yahoo on 25 Dec 2026). Without it LSE:VOD opened Vodafone's New York listing, in dollars, as London's.
SUFFIX = {"NSE": ".NS", "BSE": ".BO", "LSE": ".L", "TSX": ".TO", "TSE": ".T", "HKEX": ".HK", "ASX": ".AX", "SGX": ".SI", "KRX": ".KS", "SSE": ".SS",
          "SZSE": ".SZ", "XETR": ".DE", "MIL": ".MI", "BME": ".MC", "SIX": ".SW", "TWSE": ".TW", "OMXSTO": ".ST"}
US = {"NYSE", "NASDAQ", "AMEX", "ARCA", "NYSEARCA", "BATS", "CBOE", "OTC"}
COINS = {"CRYPTO", "BINANCE", "COINBASE", "BITSTAMP", "KRAKEN", "BITFINEX", "BYBIT", "OKX"}
PAIRS = {"FX", "FX_IDC", "OANDA", "FOREXCOM"}


def _abroad(ex: str, tk: str) -> str:
    """EXCHANGE and ticker as Yahoo writes them. A prefix not known here stays on the ticker, so Yahoo finds nothing and the
    page says so: another listing under the same letters is the wrong share."""
    if ex in SUFFIX:
        return (tk.zfill(4) if ex == "HKEX" else tk) + SUFFIX[ex]
    if ex in US:
        return tk.replace(".", "-")                 # BRK.B is BRK-B at Yahoo
    if ex in COINS:
        return re.sub(r"-?USD[TC]?$", "", tk) + "-USD"
    if ex in PAIRS and re.fullmatch(r"[A-Z]{6}", tk) and tk not in UNAVAILABLE:
        return tk + "=X"
    return f"{ex}:{tk}"


def resolve(symbol: str) -> tuple[str, str, str, str]:
    """A typed symbol to (display, Yahoo ticker, exchange, description). Accepts watchlist names, 'NSE:XYZ', Yahoo tickers and formulas."""
    s = clean_symbol(symbol)
    if (t := formula_in(s)) is not None:
        rows = {x: resolve(x) for x in F.symbols(t)}
        tk = F.ticker(F.replace(t, lambda x: rows[x][1]))
        return F.write(F.replace(F.tree(tk), _told_apart({r[1]: _short(r[1], r[0]) for r in rows.values()}).get), nice=True), tk, ", ".join(dict.fromkeys(r[2] for r in rows.values() if r[2])), formula_name(tk)
    for row in WATCHLIST:
        if s.upper() in (row[0], row[1].upper()):
            return row[:4]
    ex, tk = ([x.strip().upper() for x in s.split(":", 1)] if ":" in s else ["", s.upper()])
    if tk and (fut := _future(ex, tk)):
        ex, tk = fut.split(":", 1)
        return tk, fut, KT.EXCHANGE.get(ex, ex), KT.describe(fut)
    if ":" in s:
        for row in WATCHLIST:              # TradingView's prefixed names: NSE:NIFTY, TVC:GOLD, CME_MINI:ES1!
            if tk == row[0]:
                return row[:4]
        if ex == "BSE":
            tk = LISTS.share(tk) or tk                 # BSE:500325 is BSE:RELIANCE
            return tk, LISTS.index(tk) or _abroad(ex, tk), ex, LISTS.company("BSE", tk) or tk
        return tk, _abroad(ex, tk), ex, tk
    if code := LISTS.share(tk.removesuffix(".BO")):
        return code, f"{code}.BO", "BSE", LISTS.company("BSE", code)
    return s.upper(), s.upper(), "", s.upper()


def formula_in(s: str, loose: bool = False):
    """The formula in a cleaned text, or None where it is one symbol or no formula at all."""
    try:
        t = F.parse(s, strict=F.is_(s), loose=loose) if re.search(r"[-+*/(]", s) else None
    except F.FormulaError:
        return None
    return t if t and t[0] in "+-*/" else None


def _told_apart(names: dict[str, str]) -> dict[str, str]:
    """{ticker: name}, two of one name with their exchange before them: NSE:INFY and US:INFY."""
    seen = list(names.values())
    ex = lambda t: "NSE" if t.endswith(".NS") else "BSE" if t.endswith(".BO") else t.partition(":")[0] if ":" in t else "US"      # noqa: E731
    return {t: f"{ex(t)}:{n}" if seen.count(n) > 1 else n for t, n in names.items()}


SUM_IN: dict[str, int] = {}              # formula -> how many of its symbols' bars are in, while it is worked out (app.py, adding)


def _counted(ticker: str, load):
    """load, counting the symbols of a formula as their bars come in."""
    SUM_IN[ticker] = 0

    def one(*a):
        got = load(*a)
        SUM_IN[ticker] = SUM_IN.get(ticker, 0) + 1
        return got
    return one


def _short(ticker: str, shown: str) -> str:
    return ticker[:-3] if ticker.endswith((".NS", ".BO")) else shown


def formula_name(ticker: str) -> str:
    """A formula in words: Gold Mini + Silver Mini − Crude Oil Mini."""
    def nm(t: str) -> str:
        if (w := next((w for w in WATCHLIST if w[1] == t), None)):
            return w[3].split(" · ")[0].removesuffix(" Index")
        if KT.only(t):
            if c := re.fullmatch(rf"(.+?)(\d\d)({'|'.join(KT.MONTHS)})FUT", t.partition(":")[2]):
                return f"{KT.COMMODITY.get(c[1], c[1])} {c[3].title()} 20{c[2]}"
            m = re.fullmatch(r"(.+?)([12])!", t.partition(":")[2])
            return (KT.COMMODITY.get(m[1], m[1]) + (" future" if t[:3] != "MCX" else "") + (", next month" if m[2] == "2" else "")) if m else t.partition(":")[2]
        return re.sub(r"\s+(Limited|Ltd\.?)$", "", name_of(t)[1])
    return F.write(F.replace(F.tree(ticker), nm), nice=True)


# Which finer bars a formula's are made of. TradingView makes a spread's from the 1-minute bars of its symbols and then puts them together
# (tradingview.com/support/solutions/43000502298): a formula's high is not the sum of its symbols' highs, which seldom come together. Kite
# keeps years of them, so many bars of an hour come from 15-minute ones, which two requests bring. Yahoo keeps a week of 1-minute bars.
FORMULA_FROM = {"1m": "1m", "5m": "1m", "15m": "5m", "30m": "5m", "1h": "15m", "4h": "15m"}
FORMULA_FROM_YAHOO = {"1m": "1m", "5m": "5m", "15m": "5m", "30m": "5m", "1h": "15m", "4h": "15m"}
FORMULA_ASKS = 30                        # requests to Kite for one formula, about
QUIET = pd.Timedelta(minutes=30)         # a symbol of Yahoo's without a bar for longer than this is not trading


def _formula_of(ticker: str, tfk: str, got: dict, session: tuple | None = None) -> pd.DataFrame:
    """The formula's bars at an interval, from its symbols' {ticker: bars}: their daily bars, or the finer ones named above."""
    tree, legs = F.tree(ticker), F.legs(ticker)
    tz = got[legs[0]].index.tz
    day = tfk in ("D", "W", "M")
    cols = ["open", "high", "low", "close"]
    fr = {}
    for t in legs:
        d = got[t][cols]
        d = d.set_axis((d.index.tz_localize(None).normalize() if day else d.index.tz_convert("UTC") if d.index.tz is not None else d.index.tz_localize("UTC")).as_unit("ns"))
        fr[t] = d[~d.index.duplicated(keep="last")]
    if day:
        ix = functools.reduce(lambda a, b: a.intersection(b), (d.index for d in fr.values())).sort_values()
        fr = {t: d.reindex(ix) for t, d in fr.items()}
    else:
        # A minute without a trade has no bar. The symbol's price then is its last one, as long as its market is open.
        ix = functools.reduce(lambda a, b: a.union(b), (d.index for d in fr.values())).sort_values()
        lo, hi = max(d.index[0] for d in fr.values()), min(d.index[-1] for d in fr.values()) if session is None else ix[-1]
        ix = ix[(ix >= lo) & (ix <= hi)]
        local = ix.tz_convert(tz).tz_localize(None)
        dates = local.normalize()
        sod = ((local - dates) // pd.Timedelta(seconds=1)).to_numpy()
        for t, d in fr.items():
            at = pd.Series(d.index, index=d.index).reindex(ix, method="ffill")
            fresh = (at.dt.tz_convert(tz).dt.tz_localize(None).dt.normalize().to_numpy() == dates.to_numpy()) if session else (ix - pd.DatetimeIndex(at) <= QUIET)
            c = d.close.reindex(ix, method="ffill").where(fresh)
            fr[t] = pd.DataFrame({k: d[k].reindex(ix).fillna(c) for k in cols})
    with np.errstate(divide="ignore", invalid="ignore"):
        close = {t: d.close.to_numpy(float) for t, d in fr.items()}
        of = np.abs(np.broadcast_to(F.value(tree, close), len(ix))) / F.gross(tree, close)
    left = float(np.nanmedian(of[-5000:])) if np.isfinite(of[-5000:]).any() else 1.0
    o, h, l, c = F.candle(tree, {t: [d[k].to_numpy(float) for k in cols] for t, d in fr.items()})
    # a sum of prices to four places carries the machine's own dust in the twelfth
    df = pd.DataFrame({k: np.round(np.broadcast_to(v, len(ix)).astype(float), 8) for k, v in zip(cols, (o, h, l, c))}, index=ix)
    df["volume"] = 0.0
    df.attrs["left"] = left                                 # how much of the prices it is made of is left (THIN, engine/anumaan.py)
    keep = np.isfinite(df[cols].to_numpy()).all(axis=1)
    if day:
        df = df[keep]
        df.index = df.index.tz_localize(tz, ambiguous=np.ones(len(df), bool), nonexistent="shift_forward")
        df = df if tfk == "D" else _rollup(df, {"W": "1wk", "M": "1mo"}[tfk])
        df.attrs["left"] = left
        return df
    sec = TIMEFRAMES[tfk].sec
    if session:
        a, z = session
        keep &= (sod >= a) & (sod < z)
    else:
        first = pd.Series(sod[keep]).groupby(dates[keep]).first()
        a = int(first.mode().iloc[0]) if len(first) else 0
    if sec > 3600:
        a = 0                                               # four-hour bars are counted from midnight, as everywhere else here
    df, dates, sod = df[keep], dates[keep], sod[keep]
    df.index = pd.DatetimeIndex(dates + pd.to_timedelta(a + (sod - a) // sec * sec, "s")).as_unit("ns")
    g = df.groupby(level=0)
    df = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), volume=g.volume.sum()))
    df.index = df.index.tz_localize(tz, ambiguous=np.ones(len(df), bool), nonexistent="shift_forward")
    df.attrs["left"] = left
    return df


def _unit_of(ticker: str, meta: dict):
    if m := re.fullmatch(r"([A-Z]{3})?([A-Z]{3})=X", ticker):
        return m[2], m[1] or "USD"
    return meta.get("currency") or ""


def _formula_meta(ticker: str, metas: dict) -> dict:
    """What a page needs to know of a formula, in the shape of Yahoo's: open while all its symbols are."""
    legs = F.legs(ticker)
    ts = lambda v: None if v is None or pd.isna(v) else pd.Timestamp(v)      # noqa: E731
    cur, mixed = F.unit(F.tree(ticker), {t: _unit_of(t, metas[t]) for t in legs})
    tz = metas[legs[0]].get("exchangeTimezoneName") or "UTC"
    reg = [r for t in legs if (r := (metas[t].get("currentTradingPeriod") or {}).get("regular") or {})]
    try:
        a, z = [ts(r["start"]) for r in reg], [ts(r["end"]) for r in reg]
        period = {"regular": {"start": max(a), "end": min(z)}} if len(reg) == len(legs) else None
        apart = max(z) - min(z) > pd.Timedelta(minutes=20) if period else False
    except (KeyError, TypeError, ValueError):
        period, apart = None, False
    seen = [t for m in metas.values() if (t := ts(m.get("regularMarketTime"))) is not None]
    where = ", ".join(dict.fromkeys(str(m.get("fullExchangeName") or m.get("exchangeName") or "") for m in metas.values()))
    froms = {m.get("source") or "Yahoo" for m in metas.values()}
    return dict(source="Kite" if froms == {"Kite"} else None, tick=10.0 ** -decimals_of(ticker, None) if F.linear(F.tree(ticker)) else None, exchangeName=where, fullExchangeName=where,
                longName=formula_name(ticker), currency=cur, exchangeTimezoneName=tz, instrumentType="FORMULA",
                regularMarketTime=max(seen) if seen else None, currentTradingPeriod=period, barsFrom="kite" if froms == {"Kite"} else "formula",
                kept=max((m["kept"] for m in metas.values() if m.get("kept") is not None), default=None),
                formula=dict(mixed=mixed, apart=apart, froms=sorted(froms), of=sorted({m.get("currency") or "" for m in metas.values()} - {""})))


def formula_kite(ticker: str, tfk: str, fresh: float = 20.0, days: int | None = None, ahead: bool = False) -> tuple[pd.DataFrame, dict]:
    """A formula's bars where every symbol in it is Kite's."""
    legs = F.legs(ticker)
    # Kite answers three requests a second. A long formula makes fewer of them for each symbol:
    # one each for thirty, which is ten seconds.
    reach = lambda k: max(1, FORMULA_ASKS // len(legs)) * KT.CANDLES[k][2]      # noqa: E731
    ahead = ahead or len(legs) > 6         # its requests give way to a single symbol's: given up for another chart, thirty of them kept that chart waiting for ten seconds
    fresh = max(fresh, 2.0 * len(legs))                    # with twenty seconds the first of thirty were old when the last had come, and all were asked for again
    if tfk in ("D", "W", "M"):
        days = min(days or KT.CANDLES["D"][3], reach("D"))
        got = dict(zip(legs, _side_by_side(_counted(ticker, lambda t: KT.bars(t, "D", fresh, days, ahead)), legs)))
        return _formula_of(ticker, tfk, {t: g[0] for t, g in got.items()}), _formula_meta(ticker, {t: g[1] for t, g in got.items()})
    base, sec = FORMULA_FROM[tfk], TIMEFRAMES[tfk].sec
    xs = {t: KT.instrument(t) for t in legs}
    if None in xs.values():
        raise LookupError(f"Kite does not list {next(t for t, x in xs.items() if x is None)}")
    span = {t: min(400, days or KT.days_for(x, 5000, sec)) for t, x in xs.items()}
    got = dict(zip(legs, _side_by_side(_counted(ticker, lambda t: KT.candles(xs[t], base, fresh, min(reach(base), *span.values()), ahead)), legs)))
    if short := [t for t, d in got.items() if not len(d)]:
        raise LookupError(f"Kite has no {base} bars for {name_of(short[0])[0]}")
    hrs = [KT.hours(x, pd.Timestamp.now(tz=KT.TZ)) for x in xs.values()]
    at = lambda t: t.hour * 3600 + t.minute * 60      # noqa: E731
    return (_formula_of(ticker, tfk, got, (max(at(a) for a, _ in hrs), min(at(z) for _, z in hrs))),
            _formula_meta(ticker, {t: KT.facts(t, got[t]) for t in legs}))


def formula(ticker: str, tfk: str, load) -> tuple[pd.DataFrame, dict]:
    """A formula's bars where some of its symbols are Yahoo's. load(ticker, interval) -> (bars, meta), as `fetch` gives them."""
    legs, base = F.legs(ticker), "D" if tfk in ("D", "W", "M") else FORMULA_FROM_YAHOO[tfk]
    load = _counted(ticker, load)
    got = {t: load(t, base) for t in legs}
    if short := [t for t, g in got.items() if g[0] is None or not len(g[0])]:
        raise LookupError(f"there are no {base} bars for {name_of(short[0])[0]}")
    return _formula_of(ticker, tfk, {t: g[0] for t, g in got.items()}), _formula_meta(ticker, {t: g[1] for t, g in got.items()})


def _side_by_side(fn, items) -> list:
    from concurrent.futures import ThreadPoolExecutor
    if len(items) < 2:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(min(6, len(items))) as ex:
        return list(ex.map(fn, items))


def from_kite(ticker: str, tfk: str, days: int | None = None) -> tuple[pd.DataFrame, dict] | None:
    """Kite's bars where Kite has the symbol and is connected; None sends the caller to Yahoo. A symbol no one else has raises."""
    if not KT.serves(ticker):
        if F.is_(ticker) and not KT.held(ticker, tfk):       # a symbol of it is Yahoo's: each is asked for where it is (formula)
            return None
        if KT.held(ticker, tfk) and KT.only(ticker):
            return KT.bars(ticker, tfk)
        if KT.only(ticker):
            raise LookupError(hint(ticker))
        return None
    try:
        df, meta = KT.bars(ticker, tfk, days=days)
        if meta["instrumentType"] == "INDEX" and tfk in ("D", "W", "M"):
            df = index_volume(ticker, df, tfk)
        if len(df) >= 2:
            return df, meta
        why = "no bars"
    except Exception as e:  # noqa: BLE001 - said in the log; the chart is Yahoo's where Yahoo has it
        if KT.only(ticker):
            raise
        why = f"{type(e).__name__}: {e}"
    if KT.only(ticker):
        return df, meta
    console.event("source", "failed", f"Kite's {tfk} bars {ticker}", once=f"kite|{ticker}|{tfk}", why=why, instead="Yahoo")
    return None


_INDEX_VOLUME: dict = {}          # ticker -> (asked at, Yahoo's daily volumes)


def index_volume(ticker: str, df: pd.DataFrame, tfk: str) -> pd.DataFrame:
    """Kite gives an index no volume. Its daily, weekly and monthly bars take the exchange's from Yahoo, where Yahoo has it: the
    volume profile needs it."""
    import time
    if (df["volume"] > 0).any():
        return df
    at, v = _INDEX_VOLUME.get(ticker, (0.0, None))
    if time.time() - at > 3600:
        try:
            import yfinance as yf
            v = _clean(yf.Ticker(ticker).history(period="max", interval="1d", auto_adjust=False, actions=False))["volume"]
        except Exception as e:  # noqa: BLE001
            _missed(f"volume of {ticker}", e, "no volume")
        _INDEX_VOLUME[ticker] = (time.time(), v)
    if v is None or not len(v):
        return df
    v = v.copy()
    v.index = pd.DatetimeIndex(v.index.tz_localize(None).normalize())
    if tfk != "D":
        v = _rollup(pd.DataFrame({k: v for k in ("open", "high", "low", "close", "volume")}), {"W": "1wk", "M": "1mo"}[tfk])["volume"]
    return df.assign(volume=v.reindex(df.index.tz_localize(None).normalize()).fillna(0.0).to_numpy(float))


def fetch(ticker: str, tf: Timeframe) -> tuple[pd.DataFrame, dict]:
    """Bars for the chart: open/high/low/close/volume, oldest first, plus Yahoo's metadata (price hint, exchange, tz).

    Daily bars come from `daily()`, which repairs what Yahoo's daily series misses; weekly and monthly bars are rolled
    up from them (Monday weeks, calendar months), as TradingView builds its own."""
    if (got := from_kite(ticker, tf.label)) is not None:
        return got
    if F.is_(ticker):
        return formula(ticker, tf.label, lambda t, k: fetch(t, TIMEFRAMES[k]))
    import yfinance as yf
    if tf.yf in ("1wk", "1mo"):
        d, meta = daily(ticker)
        return _rollup(d, tf.yf), meta
    if tf.yf == "1d":
        return daily(ticker)
    t = yf.Ticker(ticker)
    df = _clean(t.history(period=tf.period, interval=tf.yf, auto_adjust=False, actions=False))
    meta = _meta(t)
    if tf.resample and len(df):
        df = _resample(df, tf.resample)
    return df, meta


def misprints(df: pd.DataFrame, factor: float = 1.8, near: float = 1.15, most: int = 3) -> list[int]:
    """The positions of daily bars Yahoo printed on another scale: a run of one to three whose close jumps by `factor` or
    more, jumps back by as much, lands within 15% of where it left, and whose whole range stays clear of the bars on either
    side. NIFTYBEES was adjusted twice for its split on 19 and 20 Dec 2019 (12 instead of 122), and 28 Jul 2005 is printed
    unadjusted for sixteen of the NSE shares scanned. A real spike fails one of the four: it trades through the prices between."""
    n = len(df)
    if n < 3:
        return []
    c, h, l = (df[k].to_numpy(float) for k in ("close", "high", "low"))
    r = c[1:] / c[:-1]
    out: list[int] = []
    for i in np.flatnonzero((r > factor) | (r < 1 / factor)) + 1:
        if out and i <= out[-1]:
            continue
        up, a = c[i] > c[i - 1], i - 1
        for j in range(i + 1, min(i + most + 1, n)):
            back = c[j] / c[j - 1]
            if not (back < 1 / factor if up else back > factor):
                continue
            if 1 / near < c[j] / c[a] < near and all(
                    l[k] > 1.25 * max(h[a], h[j]) if up else 1.25 * h[k] < min(l[a], l[j]) for k in range(i, j)):
                out += range(int(i), j)
            break
    return out


def without_misprints(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """The bars without the misprinted ones, whose dates go to meta["misprints"]. Left out, not rescaled: the price they
    should have had is not in the data."""
    bad = misprints(df)
    if not bad:
        return df
    meta["misprints"] = [df.index[i] for i in bad]
    return df.drop(df.index[bad])


def doubtful(df: pd.DataFrame, days: int) -> bool:
    """Whether the last `days` of daily bars have a weekday without a bar (a holiday, or a session Yahoo dropped) or a close
    more than 8% from the one before: worth asking the hourly bars about."""
    d = df[df.index > df.index[-1] - pd.Timedelta(days=days)]
    if len(d) < 2:
        return False
    days_ = d.index.tz_localize(None).normalize()
    return len(pd.bdate_range(days_[0], days_[-1])) > len(days_[days_.dayofweek < 5]) or bool((d.close.pct_change().abs() > 0.08).any())


def from_hourly(df: pd.DataFrame, hourly: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """Daily bars with the sessions the hourly bars have and they lack, and with those whose close lies over 2% outside what
    traded that day, taken from the hourly bars. Their dates go to meta["filled"]. The last session is left to `daily()`."""
    if not len(hourly) or not len(df):
        return df
    h = _rollup(hourly, "1d").iloc[1:]                 # the first may have begun before the request
    h = h[(h.index > df.index[0].normalize()) & (h.index < df.index[-1].normalize())]
    own = pd.Series(df.close.to_numpy(), index=df.index.normalize()).reindex(h.index)
    use = h[own.isna() | (own > h.high * 1.02) | (own < h.low * 0.98)]
    if not len(use):
        return df
    meta["filled"] = list(use.index)
    return pd.concat([df[~df.index.normalize().isin(use.index)], use]).sort_index()


def price_step(df: pd.DataFrame, bars: int = 1000) -> tuple[pd.Timestamp, float] | None:
    """The latest session in the last `bars` whose close is under 0.6 or over 1.7 times the one before: on NSE a demerger or
    a ratio Yahoo has not adjusted for, far more often than trading."""
    c = df["close"].iloc[-bars:]
    r = c / c.shift()
    r = r[(r < 0.6) | (r > 1.7)]
    return (r.index[-1], float(r.iloc[-1] - 1)) if len(r) else None


def _official(df: pd.DataFrame, rmt, rmp) -> pd.DataFrame:
    """The last daily bar at the market's own price (regularMarketPrice), when that bar is the market's day. On the day
    itself Yahoo's bar closes at the last trade it saw (SENSEX, 24 Dec 2026: 82,179.20) and the exchange publishes
    another close (82,141.19), which every quote carries: the chart and the watchlist showed two prices."""
    if not len(df) or rmt is None or not isinstance(rmp, (int, float)) or not rmp > 0:
        return df
    i = df.index[-1]
    try:
        day = (pd.Timestamp(rmt).tz_convert(i.tz) if i.tz is not None else pd.Timestamp(rmt)).date()
    except (TypeError, ValueError):
        return df
    c = float(df.at[i, "close"])
    if day != i.date() or c == rmp or abs(rmp / c - 1) > 0.05:        # another day's price, or not this bar's
        return df
    df = df.copy()
    df.loc[i, ["close", "high", "low"]] = [float(rmp), max(df.at[i, "high"], rmp), min(df.at[i, "low"], rmp)]
    return df


def daily(ticker: str, period: str = "max", behind: bool = True) -> tuple[pd.DataFrame, dict]:
    """Daily bars, with three of Yahoo's gaps repaired from its hourly bars. meta gains builtFrom / patched / filled when they apply.

    1. Some NSE indices (Midcap 100, Smallcap 100, Microcap 250) carry a single daily bar but about three years of
       hourly bars: their daily bars are built from those (closes match Yahoo's own daily closes exactly, highs and
       lows to a few hundredths of a percent).
    2. Yahoo's daily series for NSE and BSE indices runs a session behind: on 23 Nov 2026 NIFTY's last daily bar was
       20 Nov while its hourly bars and quote had 23 Nov. Sessions after the last daily bar, up to the date Yahoo's own
       market time gives, are built from the hourly bars, and the last one closes at the official close
       (regularMarketPrice). Futures and crypto, whose daily bars are current, are left as they are.
    3. NSE's funds lose whole sessions (18 and 21 Dec 2026, on ten of twelve looked at; no share did) and now and then
       carry a close that never traded (MON100, 21 Dec 2026: 252.05, where NSE has 290.04). The hourly bars have them all.
    """
    import yfinance as yf
    t = yf.Ticker(ticker)
    df = _clean(t.history(period=period, interval="1d", auto_adjust=False, actions=False))
    meta = _meta(t)
    short = len(df) < (60 if period == "max" else 3)
    rmt, rmp = meta.get("regularMarketTime"), meta.get("regularMarketPrice")

    def hourly_bars(hperiod: str) -> pd.DataFrame:
        try:      # a fund has daily bars only, and yfinance raises on its hourly request
            return _clean(t.history(period=hperiod, interval="60m", auto_adjust=False, actions=False))
        except Exception:
            return _clean(None)
    if not short and ticker in nse_funds() and doubtful(df, 30 if period == "1mo" else 90):
        df = from_hourly(df, hourly_bars("1mo" if period == "1mo" else "3mo"), meta)
    if short:
        built = _rollup(hourly_bars("730d" if period == "max" else "5d"), "1d")
        if len(built) > len(df):
            df, meta["builtFrom"] = built, "60m"
        return _official(df, rmt, rmp), meta
    # The hourly bars are asked for only when the daily series is behind the market's own date: most symbols' daily
    # bars are current, and one request instead of two is what makes the watchlist quick.
    if not len(df) or rmt is None:
        return df, meta
    try:
        mkt_day = pd.Timestamp(rmt).tz_convert(df.index.tz).normalize() if df.index.tz is not None else pd.Timestamp(rmt).normalize()
    except Exception:
        return df, meta
    last_day = df.index[-1].normalize()
    if mkt_day <= last_day:
        return _official(df, rmt, rmp), meta
    if not behind:                                # a quote takes the market's own price for the day the bars do not have yet
        return df, meta
    hourly = hourly_bars("5d")
    if not len(hourly):
        return df, meta
    hd = _rollup(hourly, "1d")
    hd = hd[(hd.index > last_day) & (hd.index <= mkt_day)]
    if not len(hd):
        return df, meta
    if isinstance(rmp, (int, float)) and rmp > 0 and hd.index[-1] == mkt_day:
        i = hd.index[-1]
        hd.loc[i, "close"] = float(rmp)
        hd.loc[i, "high"] = max(hd.loc[i, "high"], float(rmp))
        hd.loc[i, "low"] = min(hd.loc[i, "low"], float(rmp))
    meta["patched"] = dict(after=last_day, sessions=[d for d in hd.index])
    return pd.concat([df, hd]).sort_index(), meta


# ── the daily history kept in the store: Yahoo asked only for what is new ─────────────────────────────────────────
KEEP_META = ("priceHint", "exchangeName", "fullExchangeName", "longName", "shortName", "currency", "exchangeTimezoneName",
             "instrumentType")


def _raw(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """Yahoo's own daily bars, without the sessions built from hourly bars (those are provisional: rebuilt every time)."""
    pt = meta.get("patched")
    return df[df.index <= pt["after"]] if pt else df


def daily_from(ticker: str, kept: pd.DataFrame | None, now: pd.Timestamp | None = None):
    """Daily bars as `daily()` gives them, from the history the store keeps (``kept``: Yahoo's raw daily bars) and a
    short request for what came since. Returns (bars, meta, history to keep or None, how: "full" | "tail" | "kept").

    The kept history is used only where Yahoo's recent bars agree with it: the request reaches back over at least
    three kept sessions, and a close that moved by more than 0.3% there (a split, a dividend adjustment, a revision)
    means the whole history is asked for again. If Yahoo cannot be reached, the kept history is the chart, and meta
    says so (``kept``: the last kept session)."""
    def offline():
        meta = {**{k: kept.attrs.get(k) for k in KEEP_META if kept.attrs.get(k) is not None}, "kept": kept.index[-1]}
        return without_misprints(kept, meta), meta, None, "kept"

    def full():
        try:
            df, meta = daily(ticker, "max")
        except Exception as e:
            _missed(f"daily bars {ticker}", e)
            if kept is not None and len(kept) >= 60:
                return offline()
            raise
        if not len(df) and kept is not None and len(kept) >= 60:
            return offline()
        keep = None if meta.get("builtFrom") or len(df) < 60 else _raw(df, meta)
        return without_misprints(df, meta), meta, keep, "full"
    if kept is None or len(kept) < 60:
        return full()
    now = now if now is not None else pd.Timestamp.now(tz=kept.index.tz)
    behind = (now - kept.index[-1]).days
    period = "1mo" if behind <= 20 else "3mo" if behind <= 75 else "1y" if behind <= 330 else None
    if period is None:
        return full()
    try:
        tail, meta = daily(ticker, period)
    except Exception as e:
        _missed(f"recent daily bars {ticker}", e, "the kept history")
        tail, meta = _clean(None), {}
    if not len(tail):
        return offline()
    raw = _raw(tail, meta)
    common = kept.index.intersection(raw.index)
    if len(raw) == 0 or raw.index[0] > kept.index[-1] or len(common) < 3:
        return full()
    drift = (raw.close.reindex(common) / kept.close.reindex(common) - 1).abs().max()
    if not drift < 0.003:
        return full()
    head = kept[kept.index < raw.index[0]]
    bars = pd.concat([head, tail]).sort_index()
    keep = pd.concat([head, raw]).sort_index()
    bars, keep = bars[~bars.index.duplicated(keep="last")], keep[~keep.index.duplicated(keep="last")]
    return without_misprints(bars, meta), meta, keep, "tail"


def _when(x, tz: str | None):
    """A time of Yahoo's as one kind of thing: yfinance gives a Timestamp in the exchange's zone or, by version, Yahoo's bare epoch seconds."""
    try:
        if x is None or isinstance(x, bool):
            return None
        t = pd.Timestamp(float(x), unit="s", tz="UTC") if isinstance(x, numbers.Real) else pd.Timestamp(x)
        if t is pd.NaT:
            return None
        t = t.tz_localize("UTC") if t.tzinfo is None else t
        return t.tz_convert(tz) if tz else t
    except (TypeError, ValueError, KeyError, OverflowError):
        return None


def _meta(t) -> dict:
    """Yahoo's metadata for the last request, its times read into one form. yfinance's lazy mapping raises on fields some symbols lack
    (a fund has no tradingPeriods), so it is read field by field."""
    m = getattr(t, "history_metadata", None) or {}
    try:
        out = dict(m)
    except Exception:
        out = {}
        for k in list(getattr(m, "keys", lambda: [])()):
            try:
                out[k] = m[k]
            except Exception:
                pass
    tz = out.get("exchangeTimezoneName")
    if "regularMarketTime" in out:
        out["regularMarketTime"] = _when(out["regularMarketTime"], tz)
    period = out.get("currentTradingPeriod")
    if isinstance(period, dict):
        out["currentTradingPeriod"] = {k: {**v, **{e: _when(v[e], tz) for e in ("start", "end") if e in v}} if isinstance(v, dict) else v
                                       for k, v in period.items()}
    return out


def _rollup(h: pd.DataFrame, interval: str) -> pd.DataFrame:
    """Daily, weekly (Monday) or monthly bars from finer ones, on the exchange's calendar."""
    if not len(h):
        return h
    # Counted on the calendar, without the time zone: counting days back across a clock change landed an hour off the 1st
    # (or the Monday), and the sessions on each side of the change became two bars.
    tz = h.index.tz
    day = h.index.tz_localize(None).normalize()
    key = day if interval == "1d" else day - pd.to_timedelta(day.weekday, "D") if interval == "1wk" else day - pd.to_timedelta(day.day - 1, "D")
    g = h.groupby(key)
    out = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), volume=g.volume.sum()))
    if tz is not None:
        out.index = out.index.tz_localize(tz, ambiguous=np.ones(len(out), bool), nonexistent="shift_forward")
    out.index.name = None
    return out.dropna(subset=["close"])


def quote(ticker: str) -> tuple[float, float, float] | None:
    """(last, change, change %) off the same repaired daily bars the chart draws, so the watchlist and chart agree. None for a symbol
    that cannot be read, whatever went wrong: the others are asked for beside it."""
    try:
        d, m = daily(ticker, "1mo", behind=not ticker.endswith("=F"))
        c = d.close
        rmt, rmp = m.get("regularMarketTime"), m.get("regularMarketPrice")
        if ticker.endswith("=F") and len(c) and rmt is not None and isinstance(rmp, (int, float)) and rmp > 0:
            day = (rmt.tz_convert(c.index.tz) if c.index.tz is not None else rmt).date()
            if day > c.index[-1].date():      # a future's new session, before Yahoo gives it a daily bar: the market's own price against the last close
                return float(rmp), float(rmp - c.iloc[-1]), float(rmp / c.iloc[-1] - 1) * 100
        if len(c) < 2:
            return None
        return float(c.iloc[-1]), float(c.iloc[-1] - c.iloc[-2]), float(c.iloc[-1] / c.iloc[-2] - 1) * 100
    except Exception as e:  # noqa: BLE001
        _missed(f"quote of {ticker}", e, "no quote")
        return None


MARKET_TIME: dict = {}            # ticker -> when Yahoo last priced it (epoch seconds), from its latest batch quote
SPARK = "https://query1.finance.yahoo.com/v7/finance/spark"


def _lost_session(r: dict) -> bool:
    """Whether a weekday is missing just before the market's date in a spark answer: for an NSE fund, perhaps a session Yahoo dropped."""
    m = r.get("meta") or {}
    off, rmt = m.get("gmtoffset") or 0, m.get("regularMarketTime")
    if rmt is None:
        return False
    day = (rmt + off) // 86400
    before = [(t + off) // 86400 for t in r.get("timestamp") or [] if (t + off) // 86400 < day]
    return bool(before) and any((d + 3) % 7 < 5 for d in range(int(before[-1]) + 1, int(day)))      # day 0 was a Thursday


def _spark_quote(r: dict) -> tuple[float, float, float] | None:
    """(last, change, change %) from one symbol of Yahoo's spark answer, on the rules `daily()` repairs by: the last
    price is the market's own (regularMarketPrice), and the change is against the last session before the market's
    date. A daily series a session behind (NSE and BSE indices) then gives the same numbers as the repaired chart."""
    m = r.get("meta") or {}
    ts = r.get("timestamp") or []
    closes = ((r.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    last, rmt, off = m.get("regularMarketPrice"), m.get("regularMarketTime"), m.get("gmtoffset") or 0
    if not isinstance(last, (int, float)) or last <= 0 or rmt is None or len(ts) != len(closes):
        return None
    day = (rmt + off) // 86400
    prev = [c for t, c in zip(ts, closes) if c is not None and (t + off) // 86400 < day]
    if not prev or len(ts) < 2:      # one bar (an index built from hourly bars) or nothing before today: ask in full
        return None
    p = float(prev[-1])
    return float(last), float(last) - p, (float(last) / p - 1) * 100


def formula_quote(ticker: str, of: dict) -> tuple[float, float, float] | None:
    """(last, change, change %) of a formula from its symbols' own: its value now, against its value at their previous closes."""
    if any(x not in of for x in F.legs(ticker)):
        return None
    now, was = (float(F.value(F.tree(ticker), {x: f(of[x]) for x in F.legs(ticker)})) for f in (lambda q: q[0], lambda q: q[0] - q[1]))
    if not (math.isfinite(now) and math.isfinite(was)):
        return None
    now, was = round(now, 8), round(was, 8)
    return now, now - was, (now - was) / abs(was) * 100 if was else 0.0


def formula_parts(ticker: str, of: dict) -> list[dict]:
    """What each symbol did to a formula since the previous close: [{t, last, change, pct, moves}]. moves is the formula's change had only
    this symbol moved, so in a sum they add up to the whole change, and in a ratio nearly so."""
    legs = F.legs(ticker)
    if any(x not in of for x in legs):
        return []
    was = {x: of[x][0] - of[x][1] for x in legs}
    v = lambda d: float(F.value(F.tree(ticker), d))      # noqa: E731
    return [dict(t=x, last=of[x][0], change=of[x][1], pct=of[x][2], moves=v({**was, x: of[x][0]}) - v(was)) for x in legs]


def quotes(tickers, chunk: int = 20) -> dict:
    """{ticker: (last, change, change %)} for many symbols in a few requests: Yahoo's spark endpoint answers 20 symbols
    at once in about a third of a second, where `quote()` takes one or two history requests a symbol. Symbols the batch
    cannot settle (no answer, a single bar) fall back to `quote()`."""
    from concurrent.futures import ThreadPoolExecutor
    asked = list(dict.fromkeys(tickers))
    if sums := [t for t in asked if F.is_(t)]:
        out = quotes([t for t in asked if not F.is_(t)] + [x for t in sums for x in F.legs(t)], chunk)
        for t in sums:
            if (q := formula_quote(t, out)) is not None:
                out[t] = q
                if at := [MARKET_TIME[x] for x in F.legs(t) if MARKET_TIME.get(x)]:
                    MARKET_TIME[t] = max(at)
        return {t: out[t] for t in asked if t in out}
    out: dict = KT.quotes(asked)
    MARKET_TIME.update({t: at for t in out if (at := KT.priced_at(t))})
    tickers = [t for t in asked if t not in out and not KT.only(t)]

    def ask(syms: list[str]) -> list:
        """The endpoint needs no crumb: a plain request first (yfinance's session sends its crumb, and a crumb Yahoo has
        refused turns the answer into a 401), then yfinance's session, whose browser fingerprint some hosts need."""
        params = dict(symbols=",".join(syms), range="5d", interval="1d")
        try:
            import requests
            r = requests.get(SPARK, params=params, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
            if r.status_code == 200:
                return (r.json().get("spark") or {}).get("result") or []
        except Exception:
            pass
        try:
            from yfinance.data import YfData
            r = YfData().get(SPARK, params=params, timeout=8)
            return (r.json().get("spark") or {}).get("result") or []
        except Exception as e:
            _missed("quotes", e, "each symbol on its own")
            return []

    def batch(syms: list[str]) -> dict:
        res = ask(syms)
        got = {}
        for x in res:
            try:
                a = (x.get("response") or [{}])[0]
                q = None if x.get("symbol") in nse_funds() and _lost_session(a) else _spark_quote(a)
            except Exception:
                q = None
            if q:
                got[x.get("symbol")] = q
                MARKET_TIME[x.get("symbol")] = x["response"][0]["meta"]["regularMarketTime"]
        return got
    with ThreadPoolExecutor(6) as ex:
        for got in ex.map(batch, [tickers[i:i + chunk] for i in range(0, len(tickers), chunk)]):
            out.update({k: v for k, v in got.items() if k in tickers})
    rest = [t for t in tickers if t not in out]
    if rest:
        with ThreadPoolExecutor(12) as ex:
            out.update({t: q for t, q in zip(rest, ex.map(quote, rest)) if q})
    return out


# Which of the toolbar's intervals Yahoo has for a symbol: one short request per intraday resolution.
_PROBE = {"1m": "1m", "5m": "5m", "15m": "5m", "30m": "5m", "1h": "60m", "4h": "60m"}
_RES_NAME = {"1m": "1-minute", "5m": "5-minute", "60m": "hourly"}


def availability(ticker: str) -> dict[str, str]:
    """{interval: ""} where Yahoo has bars, {interval: reason} where it has none. All empty-handed: an unknown symbol."""
    if KT.serves(ticker):
        return {k: "" for k in TIMEFRAMES}
    if F.is_(ticker):
        legs = F.legs(ticker)
        if len(legs) > 6:              # four requests a symbol were 120 for thirty, and its bars waited behind them: one batch says that they exist, the bars say the rest
            q = quotes(legs)
            gone = next((t for t in legs if t not in q), None)
            return {k: f"Yahoo has no bars for {gone}" if gone else "" for k in TIMEFRAMES}
        got = _side_by_side(availability, legs)
        return {k: next((g[k] for g in got if g[k]), "") for k in TIMEFRAMES}
    if KT.only(ticker):
        return {k: "" if KT.held(ticker, k) else "Kite is not connected" for k in TIMEFRAMES}
    import yfinance as yf
    from concurrent.futures import ThreadPoolExecutor

    def probe(res: str) -> int:
        try:
            if res == "1d":
                return len(quote(ticker) or ())
            return len(_clean(yf.Ticker(ticker).history(period="5d", interval=res, auto_adjust=False, actions=False)))
        except Exception:
            return 0
    with ThreadPoolExecutor(4) as ex:
        got = dict(zip(["1d", "1m", "5m", "60m"], ex.map(probe, ["1d", "1m", "5m", "60m"])))
    out = {}
    for k in TIMEFRAMES:
        res = _PROBE.get(k, "1d")
        out[k] = "" if got[res] else (f"Yahoo has no {_RES_NAME[res]} bars for {ticker}" if res != "1d" else f"Yahoo has no bars for {ticker}")
    return out


_LO: dict = {}                    # (ticker, period, interval) -> (when asked, the answer on its way), for ask_intrabars
_LO_POOL = None


def _lo_bars(ticker: str, period: str, interval: str, reach: tuple | None = None) -> pd.DataFrame:
    if KT.serves(ticker):
        # the same bars Yahoo would give, and as far back; Kite has no 2-minute bars, so those are made of its 1-minute ones
        k = {"1m": "1m", "2m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "60m": "1h", "1d": "D"}[interval]
        x = KT.instrument(ticker)
        df = KT.candles(x, k, days=min(KT.CANDLES[k][3], KT.days_for(x, *reach)) if reach else None)      # only the bars the profile looks at
        return _resample(df, "2min") if interval == "2m" else df
    import yfinance as yf
    return _clean(yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=False, actions=False))


def ask_intrabars(ticker: str, tf: Timeframe, naked_age: int = 250):
    """Ask for the profile's intrabars now, beside the chart's own bars, instead of after them (they are the longest wait of
    a symbol change). fetch_intrabars picks the answer up; one older than four minutes is asked for again."""
    global _LO_POOL
    import time
    from concurrent.futures import ThreadPoolExecutor
    ltf = ltf_seconds(tf.sec)
    if ltf is None or F.is_(ticker):                        # a formula has no volume to share out
        return None
    yf_int, period, _ = _LTF_YF[ltf]
    if _LO_POOL is None:
        _LO_POOL = ThreadPoolExecutor(6, thread_name_prefix="anumaan-intrabars")
    k, now = (ticker, period, yf_int), time.time()
    for old in [x for x, (at, _f) in list(_LO.items()) if now - at > 240]:
        _LO.pop(old, None)
    if k not in _LO:
        _LO[k] = (now, _LO_POOL.submit(_lo_bars, *k, (2 * naked_age + 4 * session_bars(tf.sec) + 1, tf.sec)))
    return _LO[k][1]


def warm(ticker: str, tfk: str, still, naked_age: int = 250) -> bool:
    """What a chart of `ticker` at `tfk` will ask Kite for, asked for already: its bars, the profile's and the year's daily ones.
    The pointer resting on a row is the sign. It gives way to every request somebody waits for, and stops when `still()` says the
    pointer has moved on. Only Kite is asked ahead: what is kept there is kept in this process alone."""
    if F.is_(ticker) and KT.serves(ticker) and tfk in TIMEFRAMES:
        for k in dict.fromkeys((tfk, "D")):
            if not still():
                return False
            formula_kite(ticker, k, 60.0, YEAR if k != tfk else None, ahead=True)
        return True
    x = KT.instrument(ticker) if KT.serves(ticker) else None
    if x is None or tfk not in TIMEFRAMES:
        return False
    tf = TIMEFRAMES[tfk]
    asks = [("D" if tfk in ("W", "M") else tfk, None)]
    if ltf := ltf_seconds(tf.sec):
        k = next((k for k, v in KT.CANDLES.items() if v[1] == ltf), None)
        if k:
            asks.append((k, min(KT.CANDLES[k][3], KT.days_for(x, 2 * naked_age + 4 * session_bars(tf.sec) + 1, tf.sec))))
    if tfk not in ("D", "W", "M"):
        asks.append(("D", YEAR))
    for k, days in asks:
        if not still():
            return False
        KT.candles(x, k, 60.0, days, ahead=True)
    return True


YEAR = 400              # days of daily bars: the 52-week range, over any holiday


class Intrabars:
    """{bar position: its lower-timeframe bars}, as one table with where each chart bar's rows begin and end. As a DataFrame a bar,
    thousands of them came out of the cache one by one at every click, which took longer than all else before the chart."""

    def __init__(self, rows: np.ndarray, at: dict[int, tuple[int, int]]):
        self.rows, self.at = rows, at

    def get(self, pos: int, default=None):
        """(high, low, volume, close) of each bar inside chart bar `pos`."""
        ab = self.at.get(pos)
        return default if ab is None else self.rows[ab[0]:ab[1]]

    def __len__(self) -> int:
        return len(self.at)

    def __contains__(self, pos) -> bool:
        return pos in self.at

    def __iter__(self):
        return iter(self.at)


def fetch_intrabars(ticker: str, tf: Timeframe, chart: pd.DataFrame, inp_naked_age: int) -> tuple[Intrabars | dict, dict]:
    """The lower-timeframe bars inside each chart bar of the profile's stretch (Intrabars).

    Returns (intrabars, info) where info names the script's intrabar timeframe and the one Yahoo served.
    """
    ltf = ltf_seconds(tf.sec)
    info = dict(pine_ltf=_PINE_LTF_NAME.get(ltf) if ltf else None, yf_ltf=None, bars_with_intrabars=0)
    if ltf is None or not len(chart) or F.is_(ticker):
        return {}, info
    yf_int, period, res = _LTF_YF[ltf]
    info["yf_ltf"] = yf_int + (f"→{res}" if res else "")
    try:
        lo = ask_intrabars(ticker, tf, inp_naked_age).result(timeout=30)
    finally:
        _LO.pop((ticker, period, yf_int), None)          # used once: the caller keeps what it builds from it
    if res and len(lo):
        lo = _resample(lo, res)
    if not len(lo):
        return {}, info
    n = len(chart)
    reach = 2 * inp_naked_age + 3 * session_bars(tf.sec)
    first = max(0, n - 1 - reach - session_bars(tf.sec))
    starts = chart.index.asi8
    ends = np.r_[starts[1:], starts[-1] + int(tf.sec * 1e9)]
    li = lo.index.asi8
    out = {}
    cvol = chart["volume"].to_numpy(float)
    rows = lo[["high", "low", "volume", "close"]].to_numpy(float, copy=True)
    traded = np.r_[0, np.cumsum(np.nan_to_num(rows[:, 2]) > 0)].tolist()
    refilled = 0
    begin, stop = np.searchsorted(li, starts[first:], "left").tolist(), np.searchsorted(li, ends[first:], "left").tolist()
    for pos, a, b in zip(range(first, n), begin, stop):
        if b > a:
            # Yahoo reports no intraday volume for some symbols (indices) whose daily bars carry it. TradingView's
            # intrabars carry the volume; here the bar's own volume is shared evenly over its intrabars instead.
            if traded[a] == traded[b] and cvol[pos] > 0:
                rows[a:b, 2] = cvol[pos] / (b - a)
                refilled += 1
            out[pos] = (a, b)
    info["bars_with_intrabars"] = len(out)
    info["volume_refilled"] = refilled
    return Intrabars(rows, out), info


def decimals_of(ticker: str, price: float | None) -> int:
    """How many decimals a price of this instrument is shown with, wherever it is shown. The watchlist's own instruments as it
    lists them; Indian shares in paise; else two from 10 up (from 1 up for a US share, quoted in cents) and four below, and for
    a price under 0.1 enough for four figures (Shiba Inu 0.000003220)."""
    if F.is_(ticker) and F.linear(F.tree(ticker)):            # a sum has the decimals of its finest symbol; a ratio, those of its size (below)
        return max([decimals_of(x, 1000.0) for x in F.legs(ticker)] + [0 if F.whole(F.tree(ticker)) else 2])
    for w in WATCHLIST:
        if w[1] == ticker:
            return w[5]
    if ticker.endswith((".NS", ".BO")):
        return 2
    if (d := KT.decimals(ticker)) is not None:
        return d
    p = abs(price) if price and math.isfinite(price) else 0.0
    if F.is_(ticker):
        return 2 if p >= 1000 else 4 if p >= 0.1 or p == 0 else min(12, 4 - math.floor(math.log10(p)))
    if p >= (1 if ticker.replace("-", "").isalpha() and "-" not in ticker else 10):
        return 2
    return 4 if p >= 0.1 or p == 0 else min(12, 3 - math.floor(math.log10(p)))


def name_of(ticker: str) -> tuple[str, str]:
    """A Yahoo ticker as a reader knows it: (symbol, name). RELIANCE.NS is RELIANCE, Reliance Industries."""
    if F.is_(ticker):
        t = F.tree(ticker)
        shown = _told_apart({x: next((w[0] for w in WATCHLIST if w[1] == x), "") or name_of(x)[0] for x in F.symbols(t)})
        return F.write(F.replace(t, shown.get), nice=True), formula_name(ticker)
    if ticker.endswith((".NS", ".BO")):
        sym = ticker[:-3]
        if ix := LISTS.of.get(ticker):
            return ix, LISTS.indices.get(ix, ix)
        return sym, LISTS.company("BSE" if ticker.endswith(".BO") else "NSE", sym) or sym
    if KT.only(ticker):
        return ticker.partition(":")[2], KT.describe(ticker)
    return ticker, ticker


def mintick_of(meta: dict, df: pd.DataFrame) -> float:
    """syminfo.mintick: Yahoo's price hint (decimal places), else read off the prices. A hint too coarse to tell one price
    from the next (Shiba Inu at 0.000003, hint 5) is not used."""
    if meta.get("tick"):                    # the contract's own, from Kite's list
        return float(meta["tick"])
    px = abs(float(np.nanmedian(df["close"].iloc[-250:]))) if len(df) else 1.0
    ph = meta.get("priceHint")
    if isinstance(ph, (int, float)) and ph >= 0 and 10.0 ** (-int(ph)) <= 0.02 * px:
        return 10.0 ** (-int(ph))
    return 10.0 ** (math.floor(math.log10(max(px, 1e-12))) - 4)


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or not len(df):
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].astype(float)
    df = df[df.close > 0]
    # Yahoo carries the odd zero open, high or low (CT=F, the week of 25 May 2020, has a low of 0), whose log is minus
    # infinity and would end the risk forecast for good. A zero price is a missing one: open falls back to the close,
    # high and low to the larger and smaller of open and close.
    df = df.assign(open=df.open.where(df.open > 0, df.close))
    df = df.assign(high=df.high.where(df.high > 0, df[["open", "close"]].max(axis=1)),
                   low=df.low.where(df.low > 0, df[["open", "close"]].min(axis=1)))
    df = df[df.high >= df.low]
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def _resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    g = df.resample(rule, origin="start_day", label="left", closed="left")
    out = pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), volume=g.volume.sum()))
    return out.dropna(subset=["close"])


# ── search, compare and the overview ───────────────────────────────────────
# Yahoo's search, as TradingView's symbol search: what was typed, matched against names and tickers, with the
# exchange and kind of each instrument. Its kinds, grouped as the search dialog's filters.
KINDS = {"EQUITY": "Stocks", "ETF": "Funds", "MUTUALFUND": "Funds", "INDEX": "Indices", "FUTURE": "Futures",
         "CURRENCY": "Forex", "CRYPTOCURRENCY": "Crypto"}


def nse_names() -> dict[str, tuple[str, int]]:
    """{symbol: (company or fund, 0 in the Nifty 50, 1 in the Nifty 500, else 2)} from NSE's own lists (engine/listed.py), which the search in the browser reads too."""
    return LISTS.names


def nse_funds() -> frozenset[str]:
    """NSE's exchange-traded funds, as Yahoo tickers. Yahoo calls every one of them a company."""
    return LISTS.funds


def typed(text: str, quote_of=None, search_of=None) -> str | None:
    """What a trader typed, as the symbol to open; None when nothing answers to it.

    A watchlist name or anything already exact (NSE:TCS, GC=F, ^NSEI, RELIANCE.NS) is itself. Then, in order: a symbol
    NSE lists (RELIANCE is NSE:RELIANCE), a ticker Yahoo quotes (AAPL), a company whose name begins so on NSE, and the
    first answer of Yahoo's search. NSE comes before the same letters abroad (INFY); NYSE:INFY still opens the other.
    BSE's own come after NSE's: its number for a share (500325), a share listed there alone, one of its indices. Letters that are
    another company's in the United States (META) stay that company's, as BSE:META opens the other.
    A formula (engine/formula.py) is each of its symbols found so. One that cannot be read raises FormulaError, which says why."""
    quote_of, search_of = quote_of or (lambda t: quotes((t,)).get(t)), search_of or search
    s = clean_symbol(text)
    up = s.upper()
    if not s:
        return None
    if (t := formula_in(s)) is not None:
        return _typed_formula(t, quote_of, search_of)
    if re.search(r"[+*]|\s[-/]|[-/](\s|$)", s):            # meant as one: say what is wrong with it
        F.parse(s)
    if any(up in (r[0], r[1].upper()) for r in WATCHLIST):
        return up
    if re.search(r"[:=^!]|\.[A-Z]{1,3}$|-USD$", up):
        code = LISTS.share(up.removeprefix("BSE:").removesuffix(".BO"))
        return f"BSE:{code}" if code else up
    names = nse_names()
    if up in names:
        return f"NSE:{up}"
    if code := LISTS.share(up):
        return f"BSE:{code}"
    if up in LISTS.bse and LISTS.us and up not in LISTS.us or up in LISTS.indices and up not in LISTS.us and (LISTS.index(up) in LISTS.of or KT.serves(f"{up}.BO")):
        return f"BSE:{up}"
    try:
        if c := KT.contract(s):                            # crude oil mini feb
            return c
    except ValueError as e:
        raise F.FormulaError(str(e)) from None
    said = re.fullmatch(rf"(?:MCX:)?(.+?) (?:{'|'.join(KT.MONTHS)})[A-Z]*(?: \d+)?", up)
    if said and KT.LINK.state != "on" and said[1] in {*KT.COMMODITY, *(n.upper() for n in KT.COMMODITY.values())}:
        raise F.FormulaError(f"one contract of {KT.COMMODITY.get(said[1], said[1].title())} {_KITE}")
    if up in KT.COMMODITY:                                 # GOLDM is MCX's Gold Mini: nobody else has it
        return f"MCX:{up}1!"
    if " " not in s and len(up) <= 6 and quote_of(up):
        return up
    starts = [k for k, n in names.items() if n[0].upper().startswith(up)] if len(up) >= 3 else []
    if starts:
        return "NSE:" + min(starts, key=lambda k: (names[k][1], len(names[k][0]), k))
    if up in LISTS.bse:
        return f"BSE:{up}"
    alone = [k for k, v in LISTS.bse.items() if not v[3] and v[0].upper().startswith(up)] if len(up) >= 3 else []
    if alone:
        return "BSE:" + min(alone, key=lambda k: (len(LISTS.bse[k][0]), k))
    hits = search_of(s)
    if not hits and (t := formula_in(s, loose=True)) is not None:       # AAPL-MSFT: no symbol of that name, so a difference
        return _typed_formula(t, quote_of, search_of)
    return hits[0]["symbol"] if hits else None


def _typed_formula(t, quote_of, search_of) -> str | None:
    """The same formula with each symbol in it as typed() finds it."""
    found = {x: typed(x, quote_of, search_of) for x in F.symbols(t)}
    if lost := [x for x, y in found.items() if not y]:
        raise F.FormulaError(f"nothing is found for {lost[0]}")
    return F.write(F.replace(t, found.get))


def _on_bse_lists(q: str, most: int = 8) -> list[dict]:
    """What BSE's own lists have for a query: Yahoo's search misses most of its smaller shares, and does not know its numbers."""
    up, out = clean_symbol(q).upper().removeprefix("BSE:").strip(), []
    if code := LISTS.share(up):
        out = [(0, code), (1, f"NSE:{code}")] if LISTS.bse[code][3] else [(0, code)]
    elif len(up) >= 2:
        for s, (name, _, _, both) in LISTS.bse.items():
            n = 0 if s == up else 9 if both else 1 if s.startswith(up) else 2 if len(up) > 2 and f" {name.upper()}".find(f" {up}") >= 0 else 9
            if n < 9:
                out.append((n, s))
        out += [(0 if s == up else 3, s) for s, n in LISTS.indices.items() if s in LISTS.yahoo and (s == up or len(up) > 2 and up in n.upper())]
    made = []
    for _, s in sorted(out, key=lambda x: (x[0], len(x[1]), x[1]))[:most]:
        ex, _, k = ("BSE:" + s if not s.startswith("NSE:") else s).partition(":")
        kind = "Indices" if k not in LISTS.bse else "Funds" if LISTS.bse[k][1] == "F" else "Stocks"
        made.append(dict(symbol=f"{ex}:{k}", ticker=k, name=LISTS.company(ex, k) or k, exchange=ex, kind=kind))
    return made


def search(query: str, limit: int = 25) -> list[dict]:
    """[{symbol (to open), ticker, name, exchange, kind}] for a query, best match first. Empty on any failure."""
    import yfinance as yf
    q = (query or "").strip()
    if not q:
        return []
    if re.search(r"[-+*/(]", q) and (t := formula_in(clean_symbol(q))) is not None:
        try:
            sym = _typed_formula(t, lambda x: quotes((x,)).get(x), search)
        except F.FormulaError:
            return []
        nm, tk, ex, desc = resolve(sym)
        return [dict(symbol=sym, ticker=nm, name=desc, exchange=ex, kind="Formula")]
    out = KT.search(q) + _on_bse_lists(q)
    try:
        quotes = yf.Search(q, max_results=limit, news_count=0, lists_count=0).quotes
    except Exception as e:
        _missed("symbol search", e, "no results")
        return out
    for r in quotes:
        tk = r.get("symbol")
        if not tk:
            continue
        kind = KINDS.get(r.get("quoteType", ""), (r.get("typeDisp") or "Other").title())
        sym = tk
        for row in WATCHLIST:                       # a watchlist instrument opens under its TradingView name
            if row[1] == tk:
                sym = row[0]
                break
        else:
            if tk.endswith(".NS"):
                sym = "NSE:" + tk[:-3]
            elif tk.endswith(".BO"):
                sym = "BSE:" + (LISTS.of.get(tk) or tk[:-3])
        if any(x["symbol"] == sym for x in out):
            continue
        out.append(dict(symbol=sym, ticker=tk, name=r.get("longname") or r.get("shortname") or tk,
                        exchange=r.get("exchDisp") or r.get("exchange") or "", kind=kind))
    return out


def fundamentals(ticker: str) -> dict:
    """Yahoo's profile and key statistics for an instrument; an empty dict where it has none (indices, futures)."""
    import time
    import yfinance as yf
    t = yf.Ticker(ticker)
    info = {}
    for attempt in range(2):                 # Yahoo turns the statistics request away now and then: one more try
        try:
            info = t.info or {}
        except Exception as e:
            _missed(f"key statistics {ticker}", e)
            info = {}
        if len(info) > 20:
            break
        time.sleep(0.8)
    if not info.get("marketCap"):            # the quote's own figures, which come by another route
        try:
            fi = t.fast_info
            for k, src in (("marketCap", "marketCap"), ("sharesOutstanding", "shares"), ("averageVolume", "threeMonthAverageVolume")):
                v = fi.get(src)
                if v and not info.get(k):
                    info[k] = float(v)
        except Exception:
            pass
    keep = ("longName", "sector", "industry", "fullTimeEmployees", "website", "country", "longBusinessSummary", "marketCap",
            "enterpriseValue", "trailingPE", "forwardPE", "priceToBook", "trailingEps", "forwardEps", "dividendYield", "trailingAnnualDividendYield", "dividendRate", "payoutRatio",
            "beta", "averageVolume", "averageVolume10days", "sharesOutstanding", "heldPercentInsiders", "heldPercentInstitutions",
            "profitMargins", "operatingMargins", "returnOnEquity", "returnOnAssets", "revenueGrowth", "earningsGrowth", "totalRevenue",
            "debtToEquity", "currentRatio", "bookValue", "fiftyDayAverage", "twoHundredDayAverage", "quoteType", "currency",
            "financialCurrency", "category", "fundFamily", "totalAssets", "yield", "expenseRatio", "netExpenseRatio")
    return {k: info[k] for k in keep if info.get(k) not in (None, "", "Infinity")}


def align_close(chart_index: pd.DatetimeIndex, other: pd.DataFrame, intraday: bool) -> list:
    """Another instrument's closes on this chart's bars: on each bar, its last close at or before it. Daily and longer
    bars match by calendar date (exchanges in different time zones date their sessions differently); intraday bars by
    the instant. None before its history starts."""
    if other is None or other.empty:
        return [None] * len(chart_index)

    def key(ix):
        ix = pd.DatetimeIndex(ix)
        if intraday:
            return (ix.tz_convert("UTC") if ix.tz is not None else ix.tz_localize("UTC")).tz_localize(None)
        return (ix.tz_localize(None) if ix.tz is not None else ix).normalize()
    left = pd.DataFrame({"k": key(chart_index).astype("datetime64[ns]")})
    right = pd.DataFrame({"k": key(other.index).astype("datetime64[ns]"), "c": other["close"].to_numpy(float)}).dropna()
    right = right.drop_duplicates("k", keep="last").sort_values("k")
    m = pd.merge_asof(left.reset_index().sort_values("k"), right, on="k", direction="backward").sort_values("index")
    return [None if (v != v) else float(v) for v in m["c"].to_numpy()]


# ── the security's records: statements, earnings, corporate actions, news ─────────────────────────────────────────
def statements(ticker: str) -> dict:
    """Income statement, balance sheet and cash flow, annual and quarterly, as Yahoo files them (rows: line items, columns:
    period ends, newest first), and the earnings calendar (EPS estimate, reported, surprise). Each part on its own: a part
    Yahoo does not answer is an empty frame."""
    import yfinance as yf
    t = yf.Ticker(ticker)

    def get(attr):
        try:
            v = getattr(t, attr)
            return v if isinstance(v, pd.DataFrame) else pd.DataFrame()
        except Exception as e:
            _missed(f"{attr.replace('_', ' ')} {ticker}", e)
            return pd.DataFrame()
    out = {"annual": {"income": get("income_stmt"), "balance": get("balance_sheet"), "cash": get("cashflow")},
           "quarterly": {"income": get("quarterly_income_stmt"), "balance": get("quarterly_balance_sheet"), "cash": get("quarterly_cashflow")}}
    try:
        ed = t.get_earnings_dates(limit=16)
        out["earnings"] = ed if isinstance(ed, pd.DataFrame) else pd.DataFrame()
    except Exception as e:
        _missed(f"earnings dates {ticker}", e)
        out["earnings"] = pd.DataFrame()
    return out


def corporate_actions(ticker: str) -> dict:
    """Dividends and splits, each a Series by ex-date, newest last."""
    import yfinance as yf
    t = yf.Ticker(ticker)
    out = {}
    for k, attr in (("dividends", "dividends"), ("splits", "splits")):
        try:
            v = getattr(t, attr)
            out[k] = v if isinstance(v, pd.Series) else pd.Series(dtype=float)
        except Exception as e:
            _missed(f"{k} {ticker}", e)
            out[k] = pd.Series(dtype=float)
    return out


_NEWS = {"GOLD": "GC=F", "SILVER": "SI=F", "CRUDEOIL": "CL=F", "NATURALGAS": "NG=F", "NATGAS": "NG=F", "COPPER": "HG=F", "ALUMIN": "ALI=F",
         "BANKNIFTY": "^NSEBANK", "NIFTY": "^NSEI", "SENSEX": "^BSESN"}


def news_of(ticker: str) -> str:
    """Whose headlines speak of this one: Yahoo files none under an Indian future, but it does under the same metal or oil in New York, and
    under the index or the share itself."""
    if F.is_(ticker) or not KT.only(ticker):
        return ticker
    x = KT.instrument(ticker)
    nm = x["name"] if x else ticker.partition(":")[2].rstrip("!12")
    if ticker.startswith(("MCX:", "NCO:")):
        return next((y for k, y in _NEWS.items() if nm.startswith(k)), ticker)
    return _NEWS.get(nm) or (f"{nm}.NS" if nm in nse_names() else ticker)


def news_name(ticker: str) -> str:
    """What the headlines of a future are on, in words; "" where they are the symbol's own."""
    if F.is_(ticker):
        return ", ".join(news_name(x) or name_of(x)[0] for x in F.legs(ticker)[:4])
    y = news_of(ticker)
    if y == ticker:
        return ""
    got = {"ALI=F": "Aluminium \u00b7 COMEX futures"}.get(y) or next((w[3] for w in WATCHLIST if w[1] == y), "") or name_of(y)[0]
    return got.replace(" \u00b7 ", ", ")


def news(ticker: str, n: int = 12, name: str = "") -> list[dict]:
    """Yahoo's latest headlines for a symbol: [{title, publisher, time (UTC), url, summary}], newest first. Yahoo files
    few under an Indian listing's ticker; those come from its search by the company's name, kept when tagged with it."""
    if F.is_(ticker):                                         # each symbol's own, the newest first
        got = {x["url"] or x["title"]: x for g in _side_by_side(lambda t: news(t, n), F.legs(ticker)[:4]) for x in g}
        return sorted(got.values(), key=lambda x: x["time"] or pd.Timestamp(0, tz="UTC"), reverse=True)[:n]
    import yfinance as yf
    ticker = news_of(ticker)
    try:
        raw = yf.Ticker(ticker).get_news(count=n) or []
    except Exception:
        try:
            raw = yf.Ticker(ticker).news or []
        except Exception as e:
            _missed(f"news {ticker}", e)
            raw = []
    if not raw and name:
        try:
            q = re.sub(r"\s+(Limited|Ltd\.?|Inc\.?|Corporation|Corp\.?|plc)$", "", name, flags=re.I)
            raw = [x for x in yf.Search(q, news_count=n, max_results=1).news or [] if ticker in (x.get("relatedTickers") or [])]
        except Exception:
            raw = []
    out = []
    for it in raw:
        c = it.get("content") if isinstance(it.get("content"), dict) else it
        title = c.get("title")
        if not title:
            continue
        prov = c.get("provider") or {}
        url = ((c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url") or c.get("link") or "")
        when = c.get("pubDate") or c.get("displayTime")
        try:
            ts = pd.Timestamp(when) if when else pd.Timestamp(int(c.get("providerPublishTime")), unit="s", tz="UTC")
            ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
        except Exception:
            ts = None
        out.append(dict(title=title, publisher=prov.get("displayName") if isinstance(prov, dict) else c.get("publisher") or "",
                        time=ts, url=url if str(url).startswith("http") else "", summary=(c.get("summary") or "")[:400]))
    out.sort(key=lambda x: x["time"] or pd.Timestamp(0, tz="UTC"), reverse=True)
    return out


# One futures contract's size, for a ticket in whole contracts: NSE's own file (engine/lots.json), and the exchanges'
# standard contracts (CME Group's and ICE's specifications) for the futures in the watchlist.
CONTRACTS = {"ES=F": 50, "NQ=F": 20, "YM=F": 5, "RTY=F": 50, "GC=F": 100, "SI=F": 5000, "CL=F": 1000, "BZ=F": 1000, "NG=F": 10000,
             "HG=F": 25000, "PL=F": 50, "CT=F": 50000}
_NSE_FUTURE = {"^NSEI": "NIFTY", "^NSEBANK": "BANKNIFTY", "NIFTY_FIN_SERVICE.NS": "FINNIFTY"}


def nse_lots() -> dict[str, int]:
    return LISTS.lots


def future_lot(ticker: str) -> int | None:
    """Units in one futures contract on this symbol; None where none is known."""
    t = ticker.upper()
    if KT.only(t):
        return (KT.instrument(t) or {}).get("lot") if t.startswith(("NFO:", "BFO:")) else None     # MCX quotes a price per 10 g, per barrel: its lot is not units
    return CONTRACTS.get(t) or nse_lots().get(_NSE_FUTURE.get(t) or (t[:-3] if t.endswith(".NS") else ""))


def money_unit(currency: str) -> tuple[str, float]:
    """The currency an account is kept in, and one quoted unit in it: cotton trades in US cents, London shares in pence."""
    return {"USX": ("USD", 0.01), "GBP": ("GBP", 1.0), "GBX": ("GBP", 0.01), "ZAC": ("ZAR", 0.01)}.get(
        currency.upper(), (currency, 1.0)) if currency != "GBp" else ("GBP", 0.01)


def benchmark(ticker: str) -> tuple[str, str]:
    """The index a symbol's beta and correlation are measured against: Nifty 50 for Indian listings and indices, the
    S&P 500 otherwise; a benchmark is measured against the other one."""
    if F.is_(ticker):
        return benchmark(F.legs(ticker)[0])
    t = ticker.upper()
    indian = t.endswith((".NS", ".BO")) or t.startswith(("^NSE", "^BSE", "^CNX", "^INDIA", "NIFTY")) or t == "INR=X" or KT.only(t)
    if t == "^NSEI":
        return "SPX", "^GSPC"
    if t == "^GSPC":
        return "NIFTY", "^NSEI"
    return ("NIFTY", "^NSEI") if indian else ("SPX", "^GSPC")


# ── statements as JSON, for the store's last-good copy (engine/store.py) ────────────────────────────────────────────
def _frame_out(f) -> dict | None:
    if f is None or not isinstance(f, pd.DataFrame) or f.empty:
        return None
    lab = lambda x: x.isoformat() if isinstance(x, pd.Timestamp) else str(x)
    cell = lambda v: None if v is None or (isinstance(v, float) and v != v) else (v.item() if hasattr(v, "item") else v)
    return {"index": [lab(x) for x in f.index], "columns": [lab(c) for c in f.columns],
            "data": [[cell(v) for v in row] for row in f.itertuples(index=False)],
            "dt_index": isinstance(f.index, pd.DatetimeIndex), "dt_cols": isinstance(f.columns, pd.DatetimeIndex),
            "tz": str(f.index.tz) if isinstance(f.index, pd.DatetimeIndex) and f.index.tz is not None else None}


def _frame_in(o) -> pd.DataFrame:
    if not o:
        return pd.DataFrame()
    idx, cols = o["index"], o["columns"]
    if o.get("dt_index"):
        idx = pd.to_datetime(idx, utc=True).tz_convert(o["tz"]) if o.get("tz") else pd.to_datetime(idx)
    if o.get("dt_cols"):
        cols = pd.to_datetime(cols)
    f = pd.DataFrame(o["data"], index=idx, columns=cols)
    for c in f.columns:                      # a column of numbers with gaps comes back as numbers, not objects
        if f[c].dtype == object and all(v is None or isinstance(v, (int, float)) for v in f[c]):
            f[c] = pd.to_numeric(f[c], errors="coerce")
    return f


def statements_pack(s: dict) -> dict:
    return {"annual": {k: _frame_out(v) for k, v in s.get("annual", {}).items()},
            "quarterly": {k: _frame_out(v) for k, v in s.get("quarterly", {}).items()},
            "earnings": _frame_out(s.get("earnings"))}


def statements_unpack(o: dict) -> dict:
    return {"annual": {k: _frame_in(v) for k, v in (o.get("annual") or {}).items()},
            "quarterly": {k: _frame_in(v) for k, v in (o.get("quarterly") or {}).items()},
            "earnings": _frame_in(o.get("earnings"))}
