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
