"""What NSE and BSE list, from their own files (engine/listed.py), and how a typed name finds it."""
import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import data as D, formula as F, kite as KT, listed as L  # noqa: E402
from ui import components as K  # noqa: E402

HEAD = "TradDt,BizDt,FinInstrmId,ISIN,TckrSymb,SctySrs,FinInstrmNm\n"
DAY = HEAD + "".join(f"2026-12-30,2026-12-30,{x}\n" for x in (
    "500325,INE002A01018,RELIANCE,A,RELIANCE INDUSTRIES LTD.", "544467,INE301O01023,NSDL,A,National Securities Depository",
    "544023,INE0N6U01018,KALYANI,M,Kalyani Cast-Tech Limited", "534535,INE958L01026,META,B,STRING METAVERSE LIMITED",
    "800295,IN0020150085,SGBNOV,G,2.75% GOLD BONDS", "750001,INE002A20018,RIL-RE,R,RELIANCE RIGHTS", "935001,INE013A07QA1,875RCL28,F,A DEBENTURE",
    "543232,INE0CCU25019,MINDSPACE,IF,MINDSPACE BUSINESS PARKS REIT", "590104,INF200K01RO4,SENSEXETF,B,SBI MUTUAL FUND", "500001,INE111A01011,LONG,A,THE NATIONAL STOCK EXCHANGE OF"))


@pytest.fixture
def lists(monkeypatch):
    book = {r[0]: [r[1], r[2], r[3], r[4], "20261230"] for r in L.bse_day(DAY.encode())}
    had = L.LISTS.kept
    L.LISTS.use(dict(at=1.0, nse=[["KALYANI", "Kalyani Commercials", "S", 2], ["RELIANCE", "Reliance Industries", "S", 0], ["INFY", "Infosys", "S", 0]], isins=["INE002A01018", "INE610E01010"],
                     bse=dict(days=["20261230"], book=book), indices=[["BANKEX", "BSE BANKEX"], ["BSE CG", "BSE 500 CAPITAL GOODS"]], yahoo={"BANKEX": "BSE-BANK.BO"},
                     us={"META": "Meta Platforms"}))
    F.known.cache_clear()
    yield L.LISTS
    L.LISTS.use(had)
    F.known.cache_clear()


def test_a_days_file_gives_shares_trusts_and_funds_and_nothing_else():
    got = {r[1]: r for r in L.bse_day(DAY.encode())}
    assert set(got) == {"RELIANCE", "NSDL", "KALYANI", "META", "MINDSPACE", "SENSEXETF", "LONG"}
    assert got["RELIANCE"][2] == "Reliance Industries" and got["KALYANI"][3] == "M" and got["SENSEXETF"][3] == "F"
    assert L.bse_day(b"<!DOCTYPE html>") == []


def test_a_share_is_the_same_by_its_isin_not_its_letters(lists):
    assert lists.twin("RELIANCE.BO") == "RELIANCE.NS" and lists.twin("KALYANI.BO") is None and lists.twin("NSDL.BO") is None
    assert D.name_of("KALYANI.BO")[1] == "Kalyani Cast-Tech" and D.name_of("KALYANI.NS")[1] == "Kalyani Commercials"


def test_what_is_typed_finds_bse(lists):
    ask = lambda q, us=(): D.typed(q, quote_of=lambda t: (1, 0, 0) if t in us else None, search_of=lambda s: [])      # noqa: E731
    assert ask("RELIANCE") == "NSE:RELIANCE" and ask("KALYANI") == "NSE:KALYANI"
    assert ask("500325") == ask("BSE:500325") == ask("500325.BO") == "BSE:RELIANCE"
    assert ask("NSDL", us=("NSDL",)) == "BSE:NSDL" and ask("national securities") == "BSE:NSDL"
    assert ask("META", us=("META",)) == "META" and ask("BSE:META") == "BSE:META"
    assert ask("BANKEX") == "BSE:BANKEX" and ask("123456") is None


def test_a_number_and_an_index_resolve(lists):
    assert D.resolve("500325")[:3] == D.resolve("BSE:500325")[:3] == ("RELIANCE", "RELIANCE.BO", "BSE")
    assert D.resolve("BSE:BANKEX") == ("BANKEX", "BSE-BANK.BO", "BSE", "BSE BANKEX") and D.name_of("BSE-BANK.BO") == ("BANKEX", "BSE BANKEX")
    assert D.resolve("BANKEX1!")[1] == "BFO:BANKEX1!" and D.resolve("SENSEX1!")[1] == "BFO:SENSEX1!" and D.resolve("NIFTY1!")[1] == "NFO:NIFTY1!"


def test_kite_knows_the_index_by_bses_name(lists, monkeypatch):
    x = dict(token=1, ex="BSE", sym="BANKEX", name="BANKEX", kind="EQ", seg="INDICES", expiry="", tick=0.01, lot=0)
    monkeypatch.setattr(KT.LINK, "insts", {"BSE:BANKEX": x})
    assert KT.instrument("BSE-BANK.BO")["sym"] == "BANKEX"


def test_the_search_window_has_bse_without_yahoo(lists, monkeypatch):
    import yfinance as yf
    monkeypatch.setattr(yf, "Search", lambda *a, **k: (_ for _ in ()).throw(OSError("away")))
    of = lambda q: [h["symbol"] for h in D.search(q)]      # noqa: E731
    assert of("500325") == ["BSE:RELIANCE", "NSE:RELIANCE"] and of("nsdl") == ["BSE:NSDL"] and of("bankex") == ["BSE:BANKEX"] and of("BSE:META") == ["BSE:META"]


def test_new_names_come_by_themselves_and_a_silent_exchange_keeps_its_last_copy(lists, monkeypatch, tmp_path):
    def away():
        raise OSError("away")
    monkeypatch.setattr(L, "FOLDER", tmp_path)
    rows = [["INFY", "Infosys", "S", 0], ["KALYANI", "Kalyani Commercials", "S", 2], ["NEWCO", "New Company", "S", 2], ["RELIANCE", "Reliance Industries", "S", 0]]
    monkeypatch.setattr(L, "nse_now", lambda: (rows, ["INE002A01018"]))
    for f in ("nse_lots_now", "bse_indices_now", "us_now"):
        monkeypatch.setattr(L, f, away)
    monkeypatch.setattr(L, "bse_now", lambda kept: away())
    monkeypatch.setattr(lists, "_indices", lambda: None)
    lists.renew()
    assert "NEWCO" in lists.names and "NSDL" in lists.bse and "BANKEX" in lists.indices and not lists.ok
    assert any(r[0] == "NEWCO" for r in json.loads((tmp_path / "listed.json").read_text())["n"])
    monkeypatch.setattr(L, "nse_now", lambda: (rows[:1], []))
    lists.renew()
    assert "NEWCO" in lists.names                       # a list cut short is not believed


def test_the_page_never_waits_for_the_exchanges(lists, monkeypatch):
    gate, ran = threading.Event(), []
    monkeypatch.setattr(L, "OFF", lambda: False)
    monkeypatch.setattr(lists, "renew", lambda: (ran.append(1), gate.wait(5)))
    lists.tried, lists.thread = -1e9, None
    t = time.monotonic()
    lists.keep()
    lists.keep()
    assert time.monotonic() - t < 0.5 and len(ran) <= 1
    gate.set()
    lists.thread.join(5)
    assert ran == [1]


def test_only_sessions_not_read_yet_are_asked_for(monkeypatch):
    many = (HEAD + "".join(f"d,d,{100000 + i},INE{i:04d}01011,S{i},A,Company {i}\n" for i in range(3100))).encode()
    asked = []
    monkeypatch.setattr(L, "_days", lambda n: ["20261230", "20261229", "20261228"])
    monkeypatch.setattr(L, "_get", lambda url: asked.append(url) or many)
    monkeypatch.setattr(L.time, "time", lambda: 1798675200.0)            # 31 Dec 2026
    one = L.bse_now({})
    assert len(asked) == 3 and len(one["book"]) == 3100
    asked.clear()
    assert L.bse_now(one)["days"] == one["days"] and not asked


def test_a_note_can_open_a_symbol():
    out = K.note_chip([("info", "Few bars. [open NSE:M&M]")])
    assert 'data-open="NSE:M&amp;M"' in out and "[open" not in out


@pytest.mark.skipif(not shutil.which("node"), reason="the page's own code is run by node")
def test_the_search_in_the_browser_puts_nse_first_and_marks_bse(lists, tmp_path):
    src = (ROOT / "ui" / "static" / "bridge" / "palette.js").read_text(encoding="utf-8")
    a, b = src.index("  const sq = "), src.index("  function build() {")
    code = ("let names=[],bse=[],both=new Map(),nseOf=new Map(),us={},nav={watch:[['SENSEX','SENSEX','BSE Sensex Index','India'],['BSE:RELIANCE','RELIANCE','Reliance','Recent']]},placed='',draft='',input={value:'x'};const window={},P={matchMedia:()=>({})},COMMANDS=[],MORE=[],whole=()=>false,shown=()=>false,cmdRow=x=>x;\n"
            + src[src.index("  function take(j)"):].split("\n")[0] + "\n" + src[a:b]
            + "\ntake(JSON.parse(require('fs').readFileSync(0,'utf8')));console.log(JSON.stringify(Object.fromEntries(process.argv.slice(2).map(q=>[q,find(q).filter(r=>r.k==='sym').map(r=>r.open+'|'+r.tag)]))))")
    (tmp_path / "p.js").write_text(code, encoding="utf-8")
    ask = ["RELIANCE", "BSE:RELIANCE", "500325", "KALYANI", "NSDL", "META", "BSE:META", "BANKEX", "relianse"]
    r = json.loads(subprocess.run(["node", tmp_path / "p.js", *ask], input=json.dumps(lists.page()), capture_output=True, text=True, check=True, timeout=30).stdout)
    assert r["RELIANCE"][:2] == ["NSE:RELIANCE|NSE", "BSE:RELIANCE|BSE"] and r["BSE:RELIANCE"][0] == "BSE:RELIANCE|BSE"
    assert r["500325"] == ["BSE:RELIANCE|BSE", "NSE:RELIANCE|NSE"] and r["KALYANI"][:2] == ["NSE:KALYANI|NSE", "BSE:KALYANI|BSE"]
    assert r["NSDL"] == ["BSE:NSDL|BSE"] and r["META"][:2] == ["META|US", "BSE:META|BSE"] and r["BSE:META"][0] == "BSE:META|BSE"
    assert r["BANKEX"] == ["BSE:BANKEX|BSE · index"] and "NSE:RELIANCE|NSE" in r["relianse"]


def test_a_restart_goes_on_with_the_indices_not_looked_up_yet(lists, monkeypatch):
    ran = []
    monkeypatch.setattr(L, "OFF", lambda: False)
    monkeypatch.setattr(lists, "_indices", lambda: ran.append("indices"))
    monkeypatch.setattr(lists, "renew", lambda: ran.append("all"))
    lists.kept, lists.ok, lists.tried, lists.thread = {**lists.kept, "at": time.time()}, True, -1e9, None
    assert lists._waiting() == ["BSE CG"]
    lists.keep()
    lists.thread.join(5)
    assert ran == ["indices"]
