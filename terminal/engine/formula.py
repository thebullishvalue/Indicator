"""Arithmetic of symbols: GOLDM + SILVERM - CRUDEOILM, NIFTY / BANKNIFTY, GOLD * USDINR / 31.1035 * 10.

A formula has + - * / and brackets, numbers, and up to thirty symbols (TradingView stops at ten). Inside the terminal it is one ticker,
written "=(MCX:GOLDM1! + MCX:SILVERM1! - MCX:CRUDEOILM1!)", so that everything that takes a ticker takes a formula.

A hyphen or a slash can belong to a symbol (BAJAJ-AUTO, BTC-USD, USD/INR). With a space on either side it is an operator. Without one it is
read as an operator only between two symbols the terminal knows, or beside a number: TCS-INFY is a difference, Coca-Cola is not.
"""
from __future__ import annotations

import functools
import re

import numpy as np

MOST = 30
SIGNS = str.maketrans({"\u2212": "-", "\u2013": "-", "\u2014": "-", "\u00d7": "*", "\u00f7": "/"})
NUMBER = re.compile(r"\d+(\.\d+)?|\.\d+")
CURRENCY = {"USD", "INR", "EUR", "GBP", "JPY", "CHF", "AUD", "CAD", "NZD", "CNY", "SGD", "HKD", "AED"}
COIN = {"BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA"}


class FormulaError(ValueError):
    """What is wrong with a formula, for the person who typed it."""


def is_(ticker: str) -> bool:
    return ticker.startswith("=(")


def _pair(w: str) -> str | None:
    """USD/INR as the symbol it is, or None."""
    a, s, b = w.partition("/")
    if s and b in CURRENCY and a != b:
        if a in COIN and b == "USD":
            return f"{a}-USD"
        if a in CURRENCY:
            return f"FX:{a}{b}"
    return None


@functools.lru_cache(maxsize=4096)
def known(w: str) -> bool:
    """Whether these letters are a symbol by themselves, without asking anyone."""
    from . import data as D, kite as KT
    from .listed import LISTS
    if NUMBER.fullmatch(w) or _pair(w) or any(w in (r[0], r[1].upper()) for r in D.WATCHLIST) or w in KT.COMMODITY:
        return True
    ex, _, s = w.rpartition(":")
    if ex:
        return bool(s) and "/" not in s and (s in (LISTS.bse if ex == "BSE" else LISTS.names) or s in LISTS.names or s in LISTS.indices if ex in ("NSE", "BSE") and not s.endswith("!") else "-" not in s)
    return w in LISTS.names or w in LISTS.bse or bool(re.fullmatch(r"[^-/]+(!|=[FX])|\^[^-/]+|[^-/]+\d\d[A-Z]{3}FUT|[^/]+\.[A-Z]{1,3}|[A-Z0-9]{2,6}-USD|[A-Z]{1,4}-[AB]", w))


def _word(w: str, loose: bool) -> list[str]:
    """A run of letters without spaces, as operands and operators."""
    if not re.search(r"[-/]", w) or known(w):
        return [_pair(w) or w]
    cuts = [m.start() for m in re.finditer(r"[-/]", w)]
    for i in reversed(cuts):
        a, b = w[:i], w[i + 1:]
        if a and b and (loose or known(a)):
            rest = _word(b, loose)
            if loose or NUMBER.fullmatch(a) or all(known(x) for x in rest if x not in "-/"):
                return [*(_word(a, loose) if loose else [_pair(a) or a]), w[i], *rest]
    i = cuts[-1]
    if NUMBER.fullmatch(w[i + 1:]) and w[:i]:              # AAPL/2
        return [*_word(w[:i], loose), w[i], w[i + 1:]]
    return [w]


def _tokens(text: str, strict: bool, loose: bool) -> list[str]:
    out, name = [], []

    def end() -> None:
        if name:
            out.append(" ".join(name))
            name.clear()
    for part in re.findall(r"[()+*]|[^\s()+*]+", text):
        if part in "()+*-/":
            end()
            out.append(part)
            continue
        lead = re.match(r"[-/]*", part)[0] if not strict else ""
        trail = re.search(r"[-/]*$", part[len(lead):])[0] if not strict else ""
        core = part[len(lead):len(part) - len(trail)]
        if lead:
            end()
            out += lead
        ws = [core] if strict else _word(core, loose)
        if len(ws) > 1:
            end()
            out += ws[:-1]
            name.append(ws[-1])
        else:
            name.append(ws[0])
        if trail:
            end()
            out += trail
    end()
    return out


def parse(text: str, strict: bool = False, loose: bool = False):
    """The formula in a text as a tree: ("n", 2.0) · ("s", "GOLDM") · (op, left, right). A text that is one symbol is ("s", ...).
    strict: as this module writes one, where only a sign between spaces is an operator. loose: every hyphen and slash is one."""
    text = re.sub(r"\s+", " ", str(text or "").translate(SIGNS)).strip().upper()
    toks = _tokens(text.lstrip("="), strict, loose) if text.startswith("=(") or not text.startswith("=") else [text]
    at = 0

    def peek():
        return toks[at] if at < len(toks) else None

    def level(ops, below):
        nonlocal at
        a = below()
        while peek() in ops:
            op = toks[at]
            at += 1
            a = (op, a, below())
        return a

    def atom():
        nonlocal at
        t = peek()
        if t is None:
            raise FormulaError("it ends with a sign: a symbol or a number is missing")
        at += 1
        if t == "(":
            x = add()
            if peek() != ")":
                raise FormulaError("a bracket is not closed")
            at += 1
            return x
        if t == "-":
            return ("-", ("n", 0.0), atom())
        if t == "+":
            return atom()
        if t in "*/)":
            raise FormulaError(f"a symbol or a number is missing before {t}")
        return ("n", float(t)) if NUMBER.fullmatch(t) else ("s", t)

    def add():
        return level(("+", "-"), lambda: level(("*", "/"), atom))
    tree = add()
    if at < len(toks):
        raise FormulaError("a bracket is closed that was not opened" if toks[at] == ")" else f"a sign is missing before {toks[at]}")
    if tree[0] in "+-*/":
        n = len(symbols(tree))
        if not n:
            raise FormulaError("it has no symbol in it")
        zero(tree)
        if n > MOST:
            raise FormulaError(f"it has {n} symbols, and {MOST} is the most")
    return tree


def zero(tree) -> None:
    if tree[0] in "+-*/":
        zero(tree[1])
        zero(tree[2])
        if tree[0] == "/" and not symbols(tree[2]) and value(tree[2], {}) == 0:
            raise FormulaError("it divides by zero")


def symbols(tree) -> list[str]:
    if tree[0] == "n":
        return []
    return [tree[1]] if tree[0] == "s" else list(dict.fromkeys(symbols(tree[1]) + symbols(tree[2])))


def replace(tree, f):
    """The same formula with each symbol s as f(s)."""
    return tree if tree[0] == "n" else ("s", f(tree[1])) if tree[0] == "s" else (tree[0], replace(tree[1], f), replace(tree[2], f))


def write(tree, nice: bool = False) -> str:
    """The formula as text, with only the brackets it needs. nice: with the signs a reader expects."""
    sign = {"-": "\u2212", "*": "\u00d7"} if nice else {}

    def go(t, need: int) -> str:
        if t[0] == "n":
            return np.format_float_positional(t[1], trim="-")
        if t[0] == "s":
            return t[1]
        lv = 1 if t[0] in "+-" else 2
        s = f"{go(t[1], lv)} {sign.get(t[0], t[0])} {go(t[2], lv + (t[0] in '-/'))}"
        return f"({s})" if lv < need else s
    return go(tree, 0)


def ticker(tree) -> str:
    return f"=({write(tree)})"


@functools.lru_cache(maxsize=512)
def tree(ticker_: str):
    return parse(ticker_, strict=True)


@functools.lru_cache(maxsize=512)
def legs(ticker_: str) -> tuple[str, ...]:
    return tuple(symbols(tree(ticker_)))


def value(t, of: dict):
    """The formula's value: `of` holds each symbol's price, or an array of them."""
    if t[0] == "n":
        return t[1]
    if t[0] == "s":
        return of[t[1]]
    a, b = value(t[1], of), value(t[2], of)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        return a + b if t[0] == "+" else a - b if t[0] == "-" else a * b if t[0] == "*" else np.divide(a, b)


def candle(t, of: dict) -> tuple:
    """Open, high, low and close of the formula over one stretch, from each symbol's own four. When within the stretch each symbol
    met its high is not known, so the high is the largest of the formula's values at the four prices, and the low the smallest."""
    o, h, l, c = (value(t, {k: v[i] for k, v in of.items()}) for i in range(4))
    return o, np.maximum.reduce([o, h, l, c]), np.minimum.reduce([o, h, l, c]), c


def linear(t) -> bool:
    """Whether the formula is a sum of its symbols, each times a number: its unit is theirs, and so are its decimals."""
    if t[0] in "ns":
        return True
    if t[0] in "+-":
        return linear(t[1]) and linear(t[2])
    return not symbols(t[2]) and linear(t[1]) or t[0] == "*" and not symbols(t[1]) and linear(t[2])


def gross(t, of) -> object:
    """The size of what a formula adds up, all of it counted as positive: 52,250 for a future at 26,150 less an index at 26,100."""
    if t[0] in "ns":
        return abs(value(t, of))
    a, b = gross(t[1], of), gross(t[2], of)
    return a + b if t[0] in "+-" else a * b if t[0] == "*" else a / b


def whole(t) -> bool:
    """Whether every number in a sum is a whole one that multiplies: its result has no more decimals than its symbols."""
    if t[0] == "n":
        return t[1] == int(t[1])
    return t[0] == "s" or t[0] != "/" and whole(t[1]) and whole(t[2])


def unit(t, of: dict) -> tuple[str, bool]:
    """(the currency the formula comes out in, "" for a plain number; whether it adds two different ones). `of` gives each symbol's
    currency, or a pair ("INR", "USD") for a rate: dollars times rupees a dollar are rupees."""
    mixed = False

    def go(x) -> dict | None:                                # {currency: power}; None for a bare number, which takes any unit
        nonlocal mixed
        if x[0] == "n":
            return None
        if x[0] == "s":
            u = of.get(x[1]) or ""
            return {u[0]: 1, u[1]: -1} if isinstance(u, tuple) else {u: 1} if u else {}
        a, b = go(x[1]), go(x[2])
        if x[0] in "+-":
            if a is not None and b is not None and a != b:
                mixed = True
            return a if a is not None else b
        if a is None and b is None:
            return None
        s = 1 if x[0] == "*" else -1
        out = dict(a or {})
        for k, v in (b or {}).items():
            out[k] = out.get(k, 0) + s * v
        return {k: v for k, v in out.items() if v}
    u = go(t) or {}
    return ("" if mixed else next(iter(u)) if len(u) == 1 and list(u.values()) == [1] else ""), mixed
