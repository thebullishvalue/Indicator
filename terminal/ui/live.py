"""The live line from the terminal to the open pages, where prices are Kite's (engine/kite.py): each trade as it comes, the bars a
chart missed, and the script read again on the newest bars.

Streamlit answers a page when the page asks. A trade has to reach it by itself, so the terminal keeps one WebSocket server of its own
beside Streamlit's, on the same address and another port. It starts when Kite is first connected, never otherwise. A page is let in
with a key made at each start, which only a signed-in page is given.

    page -> {"sub": [tickers]}                          what this page watches
         -> {"tail": ticker, "tf", "since", "id"}       the bars from `since` (the exchange's clock) on
         -> {"read": reading, "id"}                     the script on the newest bars, as the chart was first sent it
    page <- {"names": [...]}                              India's futures, for the quick search
    page <- {"off": 1}                                  Kite was lost: the page asks to be drawn again
    page <- {"k": [[ticker, price, clock, volume, open, high, low, close before], ...]}
"""
from __future__ import annotations

import asyncio
import functools
import hmac
import json
import os
import secrets
import socket
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

import boot
from engine import anumaan as P, data as D, formula as F, kite as KT, profile as PR, table as TB
from engine.palette import palette
from logger_config import console

from . import chart as C


def drawing(df, e, meta: dict, ib: dict, inputs: dict, tfk: str, dark: bool, dark_app: bool, volume: bool, mt: float, dec: int):
    """(profile, table rows, the chart's payload as it is sent: C.pack) for these bars and this appearance."""
    inp, sec, pal = P.Inputs(**inputs), D.TIMEFRAMES[tfk].sec, palette(dark)
    vp = PR.build(df, inp, sec, mt, pal, ib, cone_on=inp.cone)
    vp["state"]["decimals"] = dec
    tones = {k: pal[k] for k in ("CONE", "DN", "UP", "GOLD", "NEUT", "TEXT")}
    rows = TB.rows(e, float(df.close.iloc[-1]), dec)
    for r in rows:
        r["color"] = tones[r["tone"]]
    return vp, rows, C.pack(C.payload(df, e, vp, meta, pal, dark, C.tokens(dark_app), sec, dec, 10.0 ** -dec, show_volume=volume, table_rows=rows))


@functools.lru_cache(maxsize=64)
def _spec(text: str) -> dict:
    return json.loads(text)


def read_again(text: str) -> tuple[str, float, dict]:
    """The payload of a chart on Kite's newest bars, the day's volume its last bar already counts, and the compared symbols' closes."""
    s = _spec(text)
    tk, tfk, inputs = s["t"], s["tf"], s["inputs"]
    x = KT.instrument(tk) or {}
    seen = (KT.last_of(tk) or {}).get("v") or 0
    df, meta = KT.bars(tk, tfk, fresh=1.0)
    df = df.iloc[-P.CALC_BARS:]
    if tfk in ("D", "W", "M") and x.get("seg") == "INDICES":
        df = D.index_volume(tk, df, tfk)
    inp = P.Inputs(**inputs)
    ib = {}
    if inp.vp and inp.vp_intrabar:
        try:
            ib = D.fetch_intrabars(tk, D.TIMEFRAMES[tfk], df, inp.vp_naked_age)[0]
        except Exception:  # noqa: BLE001 - the profile from the bars' own ranges, as on the page
            pass
    return drawing(df, P.run(df, inp), meta, ib, inputs, tfk, s["dark"], s["app"], s["vol"], D.mintick_of(meta, df),
                   D.decimals_of(tk, float(df.close.iloc[-1])))[2], seen, {c: got for c in s.get("cmp") or [] if (got := _closes(c, tfk, df.index))}


_YAHOO: dict = {}          # (ticker, interval) -> (asked at, bars): a compared symbol Kite does not have


def _closes(tk: str, tfk: str, index) -> list | None:
    """A compared symbol's closes on a chart's bars, as the page works them out; None leaves the line as it is."""
    try:
        if KT.serves(tk):
            df = KT.bars(tk, tfk)[0]
        else:
            at, df = _YAHOO.get((tk, tfk), (0.0, None))
            if time.monotonic() - at > 300 or not at:
                df = D.fetch(tk, D.TIMEFRAMES[tfk])[0]
                _YAHOO[(tk, tfk)] = (time.monotonic(), df)
                while len(_YAHOO) > 40:
                    _YAHOO.pop(next(iter(_YAHOO)))
        got = D.align_close(index, df, D.TIMEFRAMES[tfk].sec < 86400)
        return [None if c is None or c != c else float(c) for c in got] if sum(c is not None for c in got) > 1 else None
    except Exception:  # noqa: BLE001 - the chart itself is what matters
        return None


def _clock(at: float) -> int:
    return int(at) + KT.IST


class Line:
    def __init__(self) -> None:
        self.key, self.port, self.loop, self.pages, self.lock = secrets.token_urlsafe(24), 0, None, {}, threading.Lock()
        self.tickers: dict[int, tuple[str, ...]] = {}         # token -> the tickers pages know it by
        self.readings: OrderedDict = OrderedDict()            # id -> what to read again for one chart
        self.pool = ThreadPoolExecutor(3, thread_name_prefix="anumaan-live")
        self.ahead = ThreadPoolExecutor(2, thread_name_prefix="anumaan-ahead")
        self.warmed: dict = {}                               # (ticker, interval) -> when it was asked for ahead
        self.told: list = []
        self.failed = 0.0

    def start(self) -> bool:
        with self.lock:
            if self.port or time.monotonic() - self.failed < 60 and self.failed:
                return bool(self.port)
            ready = threading.Event()
            threading.Thread(target=self._serve, args=(ready,), daemon=True, name="anumaan-line").start()
            ready.wait(5)
            if not self.port:
                self.failed = time.monotonic()
            return bool(self.port)

    def warm(self, page, w: tuple) -> None:
        """The pointer rests on a symbol or an interval: its bars are asked for before the click (engine/data.py, warm)."""
        still = lambda: self.pages.get(page, {}).get("warm") == w      # noqa: E731
        try:
            sym = D.clean_symbol(w[0])
            if not sym or not still() or time.monotonic() - self.warmed.get(w, -1e9) < 60:
                return
            if D.warm(D.resolve(sym)[1], w[1], still):
                self.warmed[w] = time.monotonic()
                if len(self.warmed) > 400:
                    self.warmed.pop(next(iter(self.warmed)))
        except Exception:  # noqa: BLE001 - the click asks again, and says what went wrong
            pass

    def _serve(self, ready: threading.Event) -> None:
        import tornado.httpserver
        import tornado.web
        import tornado.websocket
        line = self

        class Page(tornado.websocket.WebSocketHandler):
            def check_origin(self, origin: str) -> bool:
                return True                                    # the key is what lets a page in

            def prepare(self):
                if not hmac.compare_digest(self.get_query_argument("k", "").encode(), line.key.encode()):
                    self.set_status(403)
                    self.finish()

            def open(self, *a, **k) -> None:
                self.set_nodelay(True)
                line.pages[self] = dict(sess=self.get_query_argument("s", ""), sub=())
                line._send(self, {"names": KT.names()})

            def on_close(self) -> None:
                line.pages.pop(self, None)
                line.watch()

            def on_message(self, text) -> None:
                try:
                    m = json.loads(text)
                    if isinstance(m.get("sub"), list) and self in line.pages:
                        line.pages[self]["sub"] = tuple(str(t)[:1400] for t in m["sub"][:400])
                        line.watch(self)
                    elif isinstance(m.get("warm"), list) and len(m["warm"]) == 2 and self in line.pages:
                        line.pages[self]["warm"] = w = (str(m["warm"][0])[:1400], str(m["warm"][1])[:4])
                        line.ahead.submit(line.warm, self, w)
                    elif m.get("tail") or m.get("read"):
                        line.pool.submit(line.answer, self, m)
                except (ValueError, AttributeError):
                    pass

        async def main() -> None:
            app = tornado.web.Application([(r"/live", Page)], websocket_ping_interval=20, websocket_max_message_size=65536)
            for port in _ports():
                try:
                    app.listen(port, address=_address())
                    break
                except OSError:
                    continue
            else:
                raise OSError("no free port for live prices")
            line.loop, line.port = asyncio.get_running_loop(), port
            KT.FEED.hands.append(line.tick)
            KT.LINK.hands.append(line.off)
            console.event("source", "ok", "live prices", once="kite|line", port=port)
            ready.set()
            while True:                                        # a new day can mean a new nearest contract: what is watched is named again
                try:
                    return await asyncio.wait_for(self.end.wait(), 60)
                except asyncio.TimeoutError:
                    line.watch()

        async def whole() -> None:
            self.end = asyncio.Event()
            await main()
        try:
            asyncio.run(whole())
        except Exception as e:  # noqa: BLE001 - the page keeps its minute's quotes
            console.event("source", "failed", "live prices", once="kite|line", why=f"{type(e).__name__}: {e}", instead="quotes each minute")
        finally:
            self.port = 0
            if self.tick in KT.FEED.hands:
                KT.FEED.hands.remove(self.tick)
            if self.off in KT.LINK.hands:
                KT.LINK.hands.remove(self.off)
            ready.set()

    def stop(self) -> None:
        if self.loop and self.port:
            self.loop.call_soon_threadsafe(self.end.set)

    # ── what the pages watch ──
    def watch(self, page=None) -> None:
        """The stream carries what any page watches; a page that asks for a symbol hears its last price at once."""
        names: dict[int, set] = {}
        for p in list(self.pages.values()):
            for t in p["sub"]:
                for leg in F.legs(t) if F.is_(t) else (t,):        # a formula moves with each symbol in it
                    x = KT.instrument(leg)
                    if x:
                        names.setdefault(x["token"], set()).add(t)
        self.tickers = {k: tuple(v) for k, v in names.items()}
        KT.FEED.watch(self.tickers)
        if page is not None:
            self._send(page, {"k": [_tick(t, q) for t in self.pages[page]["sub"] if KT.serves(t) and (q := KT.last_of(t))]})

    def tick(self, token: int, q: dict) -> None:
        """On the reader's thread: gathered for a moment, so a busy market is a few messages and not hundreds."""
        ts = self.tickers.get(token)
        if not ts or not self.pages:
            return
        told = [_tick(t, x) for t in ts if (x := KT.last_of(t) if F.is_(t) else q)]
        if not told:
            return
        with self.lock:
            first = not self.told
            self.told += told
        if first and self.loop:
            self.loop.call_soon_threadsafe(self.loop.call_later, 0.03, self._flush)

    def off(self) -> None:
        """Kite was lost: every page is told now, and is drawn again on Yahoo's prices."""
        def tell() -> None:
            for page in list(self.pages):
                self._send(page, {"off": 1})
        if self.loop:
            self.loop.call_soon_threadsafe(tell)

    def _flush(self) -> None:
        with self.lock:
            k, self.told = self.told, []
        for page, p in list(self.pages.items()):
            sub = set(p["sub"])
            if mine := [x for x in k if x[0] in sub]:
                self._send(page, {"k": mine})

    @staticmethod
    def _send(page, msg: dict) -> None:
        try:
            page.write_message(json.dumps(msg, separators=(",", ":"), allow_nan=False))
        except Exception:  # noqa: BLE001 - the page has gone
            pass

    # ── a chart's questions, answered off the line's own thread ──
    def remember(self, spec: dict) -> str:
        text = json.dumps(spec, sort_keys=True)
        rid = hmac.new(self.key.encode(), text.encode(), "sha256").hexdigest()[:20]
        with self.lock:
            self.readings[rid] = text
            self.readings.move_to_end(rid)
            while len(self.readings) > 200:
                self.readings.popitem(last=False)
        return rid

    def answer(self, page, m: dict) -> None:
        out = {"id": m.get("id")}
        try:
            if m.get("read"):
                out["p"], out["v"], out["m"] = read_again(self.readings[m["read"]])
            else:
                t, tfk = str(m["tail"]), m.get("tf")
                out["v"] = (KT.last_of(t) or {}).get("v") or 0
                df = KT.bars(t, tfk, fresh=1.0)[0]
                w = df.index.tz_localize(None).asi8 // 10 ** 9
                df = df[w >= float(m.get("since") or 0)].iloc[-1500:]
                out["b"] = [[int(a), *map(float, r)] for a, r in zip(df.index.tz_localize(None).as_unit("ns").asi8 // 10 ** 9, df.to_numpy())]
        except Exception as e:  # noqa: BLE001 - asked again after the next bar
            out["e"] = type(e).__name__
            console.event("source", "failed", "a live reading", once=f"kite|read|{type(e).__name__}", why=f"{type(e).__name__}: {e}")
        if self.loop:
            self.loop.call_soon_threadsafe(self._send, page, out)

    def has(self, sess: str) -> bool:
        return any(p["sess"] == sess for p in list(self.pages.values()))


def _tick(t: str, q: dict) -> list:
    return [t, q["p"], _clock(q["at"] or time.time()), q.get("v") or 0, q.get("o") or 0, q.get("h") or 0, q.get("l") or 0, q.get("c") or 0]


def _address() -> str:
    """Streamlit's own address: a terminal kept to this computer keeps its live prices there too."""
    try:
        from streamlit import config
        return config.get_option("server.address") or ""
    except Exception:  # noqa: BLE001
        return "127.0.0.1"


def _ports():
    """ANUMAAN_LIVE_PORT, else the port 100 above Streamlit's, else any free one."""
    if want := os.environ.get("ANUMAAN_LIVE_PORT", "").strip():
        return [int(want)]
    try:
        from streamlit import config
        near = int(config.get_option("server.port")) + 100
    except Exception:  # noqa: BLE001
        near = 8601
    with socket.socket() as s:
        s.bind(("", 0))
        free = s.getsockname()[1]
    return [near, free]


LINE = Line()
_before = boot.kept("kite line", list)          # the code read again under a running server: the line of the copy before is closed
while _before:
    _before.pop()()
_before.append(LINE.stop)


def offer(sess: str, active: str, tickers: list[str], alerts: list[dict]) -> dict | None:
    """What the page's bridge needs to join the line: None while no price of this page is Kite's."""
    subs = [t for t in dict.fromkeys(tickers) if KT.serves(t)]
    if not subs or not LINE.start():
        return None
    return dict(port=LINE.port, key=LINE.key, active=active, subs=subs, alerts=[dict(id=a["id"], t=a["t"], op=a["op"], px=a["px"]) for a in alerts if not a.get("hit")])
