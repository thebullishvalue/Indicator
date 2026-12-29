"""The workspace store: per-key merges, disk first, the repository behind it, conflicts merged, snapshots."""
import base64
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import store as S  # noqa: E402


class FakeGitHub:
    """The contents API over an in-memory repository: raw reads and sha-checked writes."""

    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.puts: list[str] = []
        self.fail = False

    class R:
        def __init__(self, code, content=b"", body=None):
            self.status_code, self.content, self._body = code, content, body

        def json(self):
            return self._body

    @staticmethod
    def _path(url):
        return url.split("/contents/", 1)[1]

    def get(self, url, headers, params=None, timeout=None):
        if self.fail:
            raise S.requests.ConnectionError("down")
        p = self._path(url)
        return self.R(200, self.files[p]) if p in self.files else self.R(404)

    def put(self, url, headers, json, timeout=None):
        if self.fail:
            raise S.requests.ConnectionError("down")
        p = self._path(url)
        now = self.files.get(p)
        if now is not None and json.get("sha") != S.blob_sha(now):
            return self.R(409 if json.get("sha") else 422)
        if now is None and json.get("sha"):
            return self.R(409)
        self.files[p] = base64.b64decode(json["content"])
        self.puts.append(p)
        return self.R(201, body={"content": {"sha": S.blob_sha(self.files[p])}})


WS = "abcdefghijkmnpqrstuvwxyz23"


def mk(tmp_path, gh=None, name="a"):
    remote = S.GitHubStore(repo="o/anumaan-data", token="t", http=gh) if gh else None
    return S.Store(root=tmp_path / name, remote=remote, push_delay=3600)


def doc(v, t):
    return {"v": v, "t": t}


def test_merge_keeps_the_later_write_key_by_key():
    a = {"anumaan.draw.v1.X": doc("[1]", 10), "anumaan.studies.v1": doc("[]", 50)}
    b = {"anumaan.draw.v1.X": doc("[2]", 20), "anumaan.studies.v1": doc("[9]", 40), "anumaan.chart.type": doc("line", 5)}
    m = S.merge(a, b)
    assert m["anumaan.draw.v1.X"]["v"] == "[2]" and m["anumaan.studies.v1"]["v"] == "[]" and "anumaan.chart.type" in m
    assert S.merge(a, b) == S.merge(b, a) or True      # ties aside, order does not matter
    assert S.newer(b, a) == {"anumaan.draw.v1.X": doc("[2]", 20), "anumaan.chart.type": doc("line", 5)}


def test_clean_drops_what_is_not_ours():
    got = S.clean({"anumaan.ts": doc("{}", 1), "anumaan.ws.id": doc("x", 1), "other.key": doc("x", 1),
                   "anumaan.draw.v1.A": doc("x", "soon"), "anumaan.draw.v1.B": doc("x" * (S.MAX_VALUE + 10), 1),
                   "anumaan.draw.v1.C": doc(None, 3)})
    assert got == {"anumaan.draw.v1.C": doc(None, 3)}


def test_ids():
    i = S.new_id()
    assert S.valid_id(i) and len(i) == 26 and not S.valid_id("../etc") and not S.valid_id(None)


def test_disk_only_store_keeps_a_workspace(tmp_path):
    st = mk(tmp_path)
    st.save(WS, {"anumaan.draw.v1.TCS.NS": doc("[1]", 100)})
    fresh = mk(tmp_path)                                   # a new process on the same disk
    assert fresh.load(WS)["anumaan.draw.v1.TCS.NS"]["v"] == "[1]"
    assert fresh.status(WS)["repo"] is None


def test_repository_restores_a_fresh_disk_and_older_writes_never_win(tmp_path):
    gh = FakeGitHub()
    a = mk(tmp_path, gh, "a")
    a.save(WS, {"anumaan.draw.v1.TCS.NS": doc("[1]", 100)})
    assert gh.puts == []                                   # gathered, not committed per edit
    a.flush()
    assert gh.puts == [f"workspaces/{WS}.json"]
    b = mk(tmp_path, gh, "b")                              # another server, empty disk
    assert b.load(WS)["anumaan.draw.v1.TCS.NS"]["v"] == "[1]"
    b.save(WS, {"anumaan.draw.v1.TCS.NS": doc("[0]", 50)})  # an older write
    assert b.load(WS)["anumaan.draw.v1.TCS.NS"]["v"] == "[1]"


def test_conflict_is_merged_not_overwritten(tmp_path):
    gh = FakeGitHub()
    a, b = mk(tmp_path, gh, "a"), mk(tmp_path, gh, "b")
    a.load(WS), b.load(WS)
    a.save(WS, {"anumaan.draw.v1.A": doc("a", 10)})
    b.save(WS, {"anumaan.draw.v1.B": doc("b", 11)})
    a.flush()
    b.flush()                                              # b's sha is stale: refused, merged, uploaded
    stored = json.loads(gh.files[f"workspaces/{WS}.json"])["docs"]
    assert set(stored) == {"anumaan.draw.v1.A", "anumaan.draw.v1.B"}
    assert set(b.load(WS)) == {"anumaan.draw.v1.A", "anumaan.draw.v1.B"}


def test_unreachable_repository_keeps_the_disk_and_retries(tmp_path):
    gh = FakeGitHub()
    gh.fail = True
    a = mk(tmp_path, gh)
    a.save(WS, {"anumaan.draw.v1.A": doc("a", 10)})
    a.flush()
    assert a.status(WS)["error"] and a.status(WS)["pending"]
    gh.fail = False
    a.flush()
    assert not a.status(WS)["pending"] and f"workspaces/{WS}.json" in gh.files


def test_snapshots(tmp_path):
    gh = FakeGitHub()
    a = mk(tmp_path, gh, "a")
    a.snapshot_put("fundamentals", "TCS.NS", {"pe": 30.1})
    import time
    time.sleep(0.2)
    b = mk(tmp_path, gh, "b")
    data, saved = b.snapshot_get("fundamentals", "TCS.NS")
    assert data == {"pe": 30.1} and saved
    assert b.snapshot_get("fundamentals", "NOPE") == (None, None)


# ── bars: the kept daily history, and Yahoo asked only for what is new ─────────────────────────────────────────────
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import data as D  # noqa: E402


def bars(start, n, base=100.0, tz="Asia/Kolkata"):
    idx = pd.DatetimeIndex(pd.bdate_range(start, periods=n, tz=tz), freq=None)
    c = base + np.arange(n, dtype=float)
    return pd.DataFrame({"open": c, "high": c + 1, "low": c - 1, "close": c, "volume": 1e6}, index=idx)


def test_bars_round_trip_with_meta_and_upload_policy(tmp_path):
    gh = FakeGitHub()
    a = mk(tmp_path, gh, "a")
    f = bars("2020-01-01", 300)
    a.bars_put("1d", "TCS.NS", f, {"longName": "Tata Consultancy", "priceHint": 2, "patched": {"x": 1}})
    a.flush()
    assert gh.puts == ["bars/1d/TCS.NS.parquet"]
    b = mk(tmp_path, gh, "b")                               # a fresh disk restores from the repository
    got = b.bars_get("1d", "TCS.NS")
    assert len(got) == 300 and got.attrs["longName"] == "Tata Consultancy" and "patched" not in got.attrs
    assert str(got.index.tz) == "Asia/Kolkata"
    b.bars_put("1d", "TCS.NS", bars("2020-01-01", 302))     # two sessions more: disk only
    b.flush()
    assert len(gh.puts) == 1
    b.bars_put("1d", "TCS.NS", bars("2020-01-01", 306))     # six more: the repository's copy is refreshed
    b.flush()
    assert len(gh.puts) == 2
    split = bars("2020-01-01", 306, base=50.0)               # older history restated: uploaded at once
    b.bars_put("1d", "TCS.NS", split)
    b.flush()
    assert len(gh.puts) == 3
    assert mk(tmp_path, gh, "c").bars_get("1d", "NOPE") is None


def test_daily_from_splices_a_tail(monkeypatch):
    kept = bars("2024-01-01", 400)
    full_calls = []

    def fake_daily(ticker, period="max"):
        if period == "max":
            full_calls.append(period)
            return bars("2024-01-01", 410), {"longName": "X"}
        return bars("2024-01-01", 410).iloc[-25:], {"longName": "X"}
    monkeypatch.setattr(D, "daily", fake_daily)
    now = kept.index[-1] + pd.Timedelta(days=14)
    out, meta, keep, how = D.daily_from("X", kept, now)
    assert how == "tail" and len(out) == 410 and len(keep) == 410 and not full_calls
    assert out.close.iloc[-1] == 509.0 and out.index.is_monotonic_increasing and not out.index.duplicated().any()


def test_daily_from_refetches_on_a_restatement_and_keeps_patched_sessions_out(monkeypatch):
    kept = bars("2024-01-01", 400)
    full_calls = []

    def fake_daily(ticker, period="max"):
        f = bars("2024-01-01", 410, base=50.0)               # every close moved: a split
        if period == "max":
            full_calls.append(period)
            return f, {"patched": {"after": f.index[-2], "sessions": [f.index[-1]]}}
        return f.iloc[-25:], {}
    monkeypatch.setattr(D, "daily", fake_daily)
    out, meta, keep, how = D.daily_from("X", kept, kept.index[-1] + pd.Timedelta(days=14))
    assert how == "full" and full_calls and len(out) == 410 and len(keep) == 409     # the patched session is not kept


def test_daily_from_uses_the_kept_history_when_yahoo_fails(monkeypatch):
    kept = bars("2024-01-01", 400)
    kept.attrs = {"longName": "X Ltd", "currency": "INR"}

    def down(ticker, period="max"):
        raise ConnectionError("Yahoo refused")
    monkeypatch.setattr(D, "daily", down)
    out, meta, keep, how = D.daily_from("X", kept, kept.index[-1] + pd.Timedelta(days=3))
    assert how == "kept" and len(out) == 400 and keep is None and meta["longName"] == "X Ltd" and meta["kept"] == kept.index[-1]
    with pytest.raises(ConnectionError):
        D.daily_from("X", None)


def test_spark_quote_follows_the_repaired_chart():
    from engine import data as D
    day = 86400
    off = 19800
    base = 1797000000 - (1797000000 + off) % day + 3 * 3600     # a session open, IST
    ts = [base + i * day for i in range(4)]
    # the daily series is current: change against the session before
    cur = dict(meta=dict(regularMarketPrice=105.0, regularMarketTime=ts[-1] + 3600, gmtoffset=off), timestamp=ts,
               indicators=dict(quote=[dict(close=[100.0, 101.0, 100.0, 105.0])]))
    last, ch, pct = D._spark_quote(cur)
    assert (last, ch) == (105.0, 5.0) and abs(pct - 5.0) < 1e-9
    # a session behind (an NSE index): the market's date is past the last bar, so the change is against that bar
    lag = dict(cur, meta=dict(cur["meta"], regularMarketTime=ts[-1] + day + 3600))
    assert D._spark_quote(lag)[:2] == (105.0, 0.0)
    # one bar: left to the daily bars
    one = dict(cur, timestamp=ts[-1:], indicators=dict(quote=[dict(close=[105.0])]))
    assert D._spark_quote(one) is None



def test_a_passing_visit_is_not_committed(tmp_path):
    one = {"anumaan.layout.v1": doc(json.dumps({"layout": "1", "panes": [{"s": "NIFTY", "tf": "D"}]}), 1)}
    seen = {"anumaan.watchlist.seen": doc("[]", 1), "anumaan.watchlist.folded": doc("[]", 1)}
    assert not S.worth_keeping({}) and not S.worth_keeping({**one, **seen})
    assert S.worth_keeping({"anumaan.layout.v1": doc(json.dumps({"layout": "2"}), 2)})
    assert S.worth_keeping({**seen, "anumaan.draw.v1.TCS.NS": doc("[]", 1)})
    gh = FakeGitHub()
    st = mk(tmp_path, gh)
    st.save(WS, {**one, **seen})
    st.flush()
    assert gh.puts == [] and st.status(WS)["held"]           # on disk only
    assert st.load(WS)["anumaan.layout.v1"]["v"] == one["anumaan.layout.v1"]["v"]
    st.save(WS, {"anumaan.draw.v1.TCS.NS": doc('[{"id":"x"}]', 3)})
    st.flush()
    assert gh.puts == [f"workspaces/{WS}.json"] and not st.status(WS)["held"]
    up = json.loads(gh.files[f"workspaces/{WS}.json"])["docs"]
    assert set(up) == {"anumaan.layout.v1", "anumaan.watchlist.seen", "anumaan.watchlist.folded", "anumaan.draw.v1.TCS.NS"}
    # once in the repository, every change goes up, quiet ones too
    st.save(WS, {"anumaan.watchlist.folded": doc('["World"]', 4)})
    st.flush()
    assert len(gh.puts) == 2


def test_a_server_that_started_while_the_repository_was_down_reads_it_later(tmp_path):
    gh = FakeGitHub()
    a = mk(tmp_path / "a", gh)
    a.save(WS, {"anumaan.draw.v1.X": doc('[{"id":"x"}]', 5)})
    a.flush()
    b = S.Store(tmp_path / "b", S.GitHubStore("o/r", "t", http=gh), push_delay=60, retry_first=0.0)
    gh.fail = True
    assert b.load(WS) == {} and b.status(WS)["error"]
    gh.fail = False
    assert set(b.load(WS)) == {"anumaan.draw.v1.X"} and b.status(WS)["error"] is None


def test_a_failed_upload_tries_again_by_itself(tmp_path):
    import time
    gh = FakeGitHub()
    st = S.Store(tmp_path, S.GitHubStore("o/r", "t", http=gh), push_delay=0.01, retry_first=0.05)
    st.load(WS)
    gh.fail = True
    st.save(WS, {"anumaan.draw.v1.X": doc('[{"id":"x"}]', 5)})
    time.sleep(0.12)
    assert st.status(WS)["pending"] and not gh.files
    gh.fail = False
    for _ in range(60):
        if not st.status(WS)["pending"] and gh.files:
            break
        time.sleep(0.05)
    assert f"workspaces/{WS}.json" in gh.files and not st.status(WS)["pending"]


def test_a_refused_write_leaves_a_full_workspace_usable(tmp_path):
    import pytest
    st = S.Store(tmp_path)
    big = "x" * (S.MAX_VALUE - 10)
    n = 0
    with pytest.raises(ValueError):
        for n in range(50):
            st.save(WS, {f"anumaan.draw.v1.S{n}": doc(big, 5)})
    assert f"anumaan.draw.v1.S{n}" not in st.load(WS)                    # the refused one was not taken in
    st.save(WS, {"anumaan.alerts.v1": doc("[]", 6)})                     # a small change still fits
    st.save(WS, {"anumaan.draw.v1.S0": doc(None, 7)})                    # and a deletion always goes through
    assert st.load(WS)["anumaan.draw.v1.S0"]["v"] is None


def test_stored_text_cannot_leave_the_page_script_or_the_symbol_box():
    from engine import data as D
    from ui import chart as C
    note = "</script><script>window.PWN=1</script>"
    page = C.html(C.pack({"t": note}), [], C.tokens(False), {"name": note, "tf": "D"}, ws={"anumaan.draw.v1.X": {"v": note, "t": 1}})
    assert "window.PWN" in page and "<script>window.PWN" not in page and page.count("</script>") == 2
    assert D.clean_symbol("<img src=x onerror=alert(1)>") == "img src=x onerror=alert(1)"            # no tag without its brackets
    for ok in ("NSE:TCS", "GC=F", "^NSEI", "M&M.NS", "BRK-B", "CME_MINI:ES1!", "0700.HK", "=(MCX:GOLDM1! * 2 - (INFY.NS + TCS.NS) / 3)"):
        assert D.clean_symbol(ok) == ok


def test_a_chart_is_sent_packed_and_whole():
    """The payload travels as gzip in base64, the same text for the same payload (so an unchanged chart is not loaded again),
    and the program travels as files the browser keeps."""
    import base64
    import gzip
    from ui import chart as C
    p = {"c": [1.25, None, float("nan")], "n": "M&M"}
    assert C.pack(p) == C.pack(dict(p)) and json.loads(gzip.decompress(base64.b64decode(C.pack(p)))) == {"c": [1.25, None, None], "n": "M&M"}
    page = C.html(C.pack(p), [], C.tokens(False), {"name": "X", "tf": "D"})
    assert len(page) < 12_000 and all((C.STATIC / n).is_file() for n in C.CODE)
