"""The terminal's data store: workspaces and last-good snapshots, on this server's disk and in a private repository.

What a viewer builds on a chart - drawings per symbol, indicators, the chart type and scale, My list, the layout of
charts, price alerts - is first kept in their browser (instant, and it works with no server at all). This module is its
home beyond the browser, as Vyapti keeps NSE's archive and Nivesa its book:

  * A **workspace** is one JSON document, ``workspaces/<id>.json``: ``{key: {"v": value, "t": ms}}`` where a key is the
    browser's storage key (``anumaan.draw.v1.RELIANCE.NS``) and ``t`` when it was last written. Merging two copies keeps,
    key by key, the later write, so two devices editing different symbols never lose each other's work, and nothing is
    ever replaced by an older copy. A deletion is a write of ``None``.
  * The id is a random key the browser makes on its first visit. Whoever holds it opens the same workspace (the
    terminal's Workspace dialog gives it as a link for another device), so it is treated as a password.
  * **Snapshots**, ``snapshots/<kind>/<ticker>.json``, are the last good copy of what Yahoo rations (key statistics,
    statements): when Yahoo refuses, the terminal shows the copy and says how old it is.
  * Disk first: every write lands in ``ANUMAAN_STORE_DIR`` (default ``~/.anumaan``) at once. The repository is written in
    the background, a workspace at most once every ``PUSH_DELAY`` seconds however many edits, so a burst of drawing is
    one commit. Every upload names the sha it last saw; if the file moved (another server, another device), GitHub
    refuses, the two are merged and the merge is uploaded.

Without settings (``[storage] github_repo`` / ``github_token`` in the app's secrets, or ``ANUMAAN_STORE_REPO`` /
``_TOKEN``) only the disk is used. Nothing here imports Streamlit.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import requests

from logger_config import console

API = "https://api.github.com"
_TIMEOUT = 30
PUSH_DELAY = 20.0                  # seconds a workspace's edits gather before one commit
RETRY_FIRST, RETRY_MAX = 30.0, 900.0   # a repository that did not answer is asked again: after 30 s, then twice as long each time
SNAPSHOT_EVERY = 24 * 3600         # a snapshot is uploaded again at most daily (it is a fallback, not a feed)
BARS_EVERY_SESSIONS = 5            # the repository's copy of a history is refreshed once it is this many sessions behind
MAX_VALUE = 512 * 1024             # one key's value, as the browser stores it
MAX_DOC = 4 * 1024 * 1024          # one workspace
ID_RE = re.compile(r"^[a-z0-9]{16,48}$")
KEY_RE = re.compile(r"^anumaan\.[A-Za-z0-9._:=^&%!+*/() \-]{1,1400}$")            # a symbol in it can be a future (GOLD1!) or a formula
LOCAL_ONLY = ("anumaan.ts", "anumaan.ws.")      # the browser's own bookkeeping, never synced


def _failed(event: str, what: str, e: Exception, ws: str = "") -> None:
    """Said in the log. A workspace's key opens it, so it is taken out of what GitHub answered."""
    console.event(event, "failed", what, why=str(e).replace(ws, "…") if ws else str(e), instead="this server's disk")


class StoreError(Exception):
    """The repository could not be read or written."""


class StoreConflict(StoreError):
    """The stored file changed since this server last read it; the upload was refused."""


def blob_sha(data: bytes) -> str:
    """Git's blob id for ``data`` - what the contents API calls a file's ``sha``."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


@dataclass
class GitHubStore:
    """Files in one GitHub repository, through the REST contents API."""
    repo: str                       # "owner/name" - a PRIVATE repository
    token: str                      # fine-grained: this repository only, Contents read and write
    path: str = ""                  # a folder in the repository to keep everything under ("" = its root)
    branch: str | None = None       # None = the repository's default branch
    http: object = field(default=None, repr=False)

    def __post_init__(self):
        self.http = self.http or requests.Session()
        self.path = (self.path or "").strip("/")

    def _url(self, rel: str) -> str:
        return f"{API}/repos/{self.repo}/contents/" + "/".join(p for p in (self.path, rel) if p)

    def _headers(self, accept: str) -> dict:
        return {"Authorization": f"Bearer {self.token}", "Accept": accept,
                "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "anumaan-terminal"}

    def fetch(self, rel: str) -> tuple[bytes | None, str | None]:
        """``(content, sha)``, or ``(None, None)`` when the file does not exist."""
        params = {"ref": self.branch} if self.branch else None
        try:
            r = self.http.get(self._url(rel), headers=self._headers("application/vnd.github.raw"), params=params,
                              timeout=_TIMEOUT)
        except requests.RequestException as e:
            raise StoreError(f"could not reach GitHub: {type(e).__name__}") from e
        if r.status_code == 404:
            return None, None
        if r.status_code != 200:
            raise StoreError(f"GitHub answered {r.status_code} reading {self.repo}/{rel}")
        return r.content, blob_sha(r.content)

    def put(self, rel: str, data: bytes, sha: str | None, message: str) -> str:
        """Commit ``data`` over the file whose sha is ``sha`` (None: create it). Returns the new sha."""
        body = {"message": message, "content": base64.b64encode(data).decode("ascii")}
        if sha:
            body["sha"] = sha
        if self.branch:
            body["branch"] = self.branch
        try:
            r = self.http.put(self._url(rel), headers=self._headers("application/vnd.github+json"), json=body,
                              timeout=_TIMEOUT)
        except requests.RequestException as e:
            raise StoreError(f"could not reach GitHub: {type(e).__name__}") from e
        if r.status_code == 409 or (r.status_code == 422 and not sha):
            raise StoreConflict(f"{rel} changed in the repository (GitHub {r.status_code})")
        if r.status_code not in (200, 201):
            raise StoreError(f"GitHub answered {r.status_code} saving {self.repo}/{rel}")
        return r.json()["content"]["sha"]


# ══════════════════════════════════════════════════════════════════════════════
# DOCUMENTS
# ══════════════════════════════════════════════════════════════════════════════

def now_ms() -> int:
    return int(time.time() * 1000)


def new_id() -> str:
    """A workspace key: 26 characters, 130 bits."""
    alphabet = "abcdefghijkmnpqrstuvwxyz23456789"
    return "".join(alphabet[b % 32] for b in os.urandom(26))


def valid_id(ws: str | None) -> bool:
    return bool(ws) and bool(ID_RE.match(ws))


def syncable(key: str) -> bool:
    return bool(KEY_RE.match(key or "")) and not key.startswith(LOCAL_ONLY)


def clean(docs: dict | None) -> dict:
    """Only well-formed entries: a syncable key, an integer time, a value that is a string (as the browser stores it),
    a JSON value the page wrote, or None (deleted), within the size limits."""
    out = {}
    for k, d in (docs or {}).items():
        if not syncable(k) or not isinstance(d, dict):
            continue
        t, v = d.get("t"), d.get("v")
        if not isinstance(t, (int, float)) or t <= 0 or t > now_ms() + 86_400_000:
            continue
        if v is not None and len(json.dumps(v)) > MAX_VALUE:
            continue
        out[k] = {"v": v, "t": int(t)}
    return out


# What a browser writes on any visit (which watchlist sections it has seen or folded, a layout of one chart) is not
# worth a commit: a workspace holding only that stays on this server's disk until something worth keeping arrives (a
# drawing, an indicator, a chart setting, an alert, My list, a layout of several charts), then goes up whole. Every
# visitor would otherwise add a file and a commit to the repository.
QUIET = ("anumaan.watchlist.seen", "anumaan.watchlist.folded")


def worth_keeping(docs: dict) -> bool:
    for k, d in docs.items():
        if k in QUIET:
            continue
        if k == "anumaan.layout.v1":
            try:
                if (json.loads(d.get("v") or "{}") or {}).get("layout", "1") == "1":
                    continue
            except (ValueError, AttributeError):
                pass
        return True
    return False


def merge(a: dict, b: dict) -> dict:
    """Key by key, the later write; on a tie, the larger value (so every server reaches the same merge)."""
    out = dict(a)
    for k, d in b.items():
        mine = out.get(k)
        if mine is None or (d["t"], json.dumps(d["v"], sort_keys=True)) > (mine["t"], json.dumps(mine["v"], sort_keys=True)):
            out[k] = d
    return out


def newer(theirs: dict, mine: dict) -> dict:
    """The entries of ``theirs`` that ``mine`` lacks or holds an older write of."""
    return {k: d for k, d in theirs.items() if k not in mine or d["t"] > mine[k]["t"]}


def _old_digest(f, k: int | None = None) -> str:
    """A digest of the first k closes of a bar history (default: its older half): it changes when Yahoo restates
    history (a split), not when sessions are added."""
    k = len(f) // 2 if k is None else k
    half = f["close"].iloc[:k].round(4).to_numpy().tobytes() if len(f) >= k else b"short"
    return hashlib.sha1(half).hexdigest()[:16]


def _encode(ws: str, docs: dict) -> bytes:
    return json.dumps({"format": 1, "id": ws, "saved": now_ms(), "docs": docs}, sort_keys=True, separators=(",", ":")).encode()


def _decode(raw: bytes | None) -> dict:
    if not raw:
        return {}
    try:
        return clean(json.loads(raw.decode()).get("docs"))
    except (ValueError, AttributeError):
        return {}


# ══════════════════════════════════════════════════════════════════════════════
# THE STORE
# ══════════════════════════════════════════════════════════════════════════════

@dataclass
class _WS:
    docs: dict = field(default_factory=dict)
    loaded: bool = False
    unread: bool = False              # the repository's copy could not be read yet: what is here may be less than it holds
    fails: int = 0                    # failures in a row, for the wait before the next try
    asked: float = 0.0                # when the repository was last asked for a copy it has not given (monotonic)
    sha: str | None = None            # the repository's copy as last seen
    dirty: bool = False               # holds writes the repository has not got
    timer: threading.Timer | None = None
    saved_at: float | None = None     # epoch seconds of the last upload
    error: str | None = None
    lock: threading.RLock = field(default_factory=threading.RLock)


class Store:
    def __init__(self, root: Path | str | None = None, remote: GitHubStore | None = None, push_delay: float = PUSH_DELAY,
                 retry_first: float = RETRY_FIRST):
        self.root = Path(root or os.environ.get("ANUMAAN_STORE_DIR") or Path.home() / ".anumaan")
        self.remote, self.push_delay, self.retry_first = remote, push_delay, retry_first
        self._ws: dict[str, _WS] = {}
        self._lock = threading.Lock()
        self._push_lock = threading.Lock()        # one commit at a time: concurrent ones race the branch
        self._snap: dict[str, tuple[float, str]] = {}   # snapshot path -> (uploaded at, content hash)
        self._bars_busy: set[str] = set()                # bars uploads under way
        self._threads: list[threading.Thread] = []

    # ── where things live ──
    def _disk(self, rel: str) -> Path:
        return self.root / rel

    def _write_disk(self, rel: str, data: bytes) -> None:
        f = self._disk(rel)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(f".{os.getpid()}-{threading.get_ident()}.tmp")
        tmp.write_bytes(data)
        tmp.replace(f)

    def _read_disk(self, rel: str) -> bytes | None:
        f = self._disk(rel)
        try:
            return f.read_bytes()
        except OSError:
            return None

    def _slot(self, ws: str) -> _WS:
        with self._lock:
            return self._ws.setdefault(ws, _WS())

    # ── workspaces ──
    def load(self, ws: str) -> dict:
        """The workspace as this server knows it: memory, else disk merged with the repository's copy (once)."""
        if not valid_id(ws):
            raise ValueError("not a workspace key")
        s = self._slot(ws)
        with s.lock:
            if s.loaded and not (s.unread and time.monotonic() - s.asked >= min(self.retry_first, RETRY_FIRST)):
                return dict(s.docs)
            rel = f"workspaces/{ws}.json"
            docs = merge(_decode(self._read_disk(rel)), s.docs)
            if self.remote is not None:
                try:
                    raw, s.sha = self.remote.fetch(rel)
                    theirs = _decode(raw)
                    if newer(docs, theirs):
                        s.dirty = True               # this disk holds writes the repository never got
                    docs = merge(docs, theirs)
                    s.error, s.unread, s.fails = None, False, 0
                except StoreError as e:
                    s.error, s.unread, s.asked = str(e), True, time.monotonic()
                    _failed("source", "workspace", e, ws)
            s.docs, s.loaded = docs, True
            if docs:
                self._write_disk(rel, _encode(ws, docs))
            if s.dirty:
                self._schedule(ws, s)
            return dict(docs)

    def save(self, ws: str, docs: dict) -> dict:
        """Merge ``docs`` into the workspace; returns the merged workspace. Disk now, the repository soon."""
        cur = self.load(ws)
        incoming = clean(docs)
        changed = newer(incoming, cur)
        s = self._slot(ws)
        with s.lock:
            if not changed:
                return dict(s.docs)
            merged = merge(s.docs, changed)
            # measured before it is taken in: a refused write leaves the workspace as it was, and one that makes a full
            # workspace smaller (a drawing deleted) always goes through
            size = len(_encode(ws, merged))
            if size > MAX_DOC and size >= len(_encode(ws, s.docs)):
                raise ValueError(f"This workspace is full ({MAX_DOC // 2**20} MB): the last change was not saved. Delete some drawings, then try again")
            s.docs = merged
            self._write_disk(f"workspaces/{ws}.json", _encode(ws, s.docs))
            s.dirty = True
            self._schedule(ws, s)
            return dict(s.docs)

    def _schedule(self, ws: str, s: _WS, delay: float | None = None) -> None:
        if self.remote is None or (s.timer is not None and s.timer.is_alive()):
            return
        if s.sha is None and not worth_keeping(s.docs):   # a passing visit: kept on disk, not committed
            return
        s.timer = threading.Timer(self.push_delay if delay is None else delay, self._push, args=(ws,))
        s.timer.daemon = True
        s.timer.start()

    def _push(self, ws: str) -> None:
        s = self._slot(ws)
        rel = f"workspaces/{ws}.json"
        with self._push_lock:
            with s.lock:
                if not s.dirty or self.remote is None:
                    return
                docs, sha, s.dirty = dict(s.docs), s.sha, False
            try:
                for _ in range(4):
                    try:
                        sha = self.remote.put(rel, _encode(ws, docs), sha, f"Anumaan: workspace {ws[:6]}… ({len(docs)} keys)")
                        break
                    except StoreConflict:
                        raw, sha = self.remote.fetch(rel)          # another server saved first: keep both
                        docs = merge(docs, _decode(raw))
                else:
                    raise StoreError(f"{rel} kept changing in the repository")
                with s.lock:
                    s.sha, s.saved_at, s.error, s.unread, s.fails = sha, time.time(), None, False, 0
                    s.docs = merge(s.docs, docs)
                    self._write_disk(rel, _encode(ws, s.docs))
                console.event("save", "ok", "workspace to the repository", keys=len(docs))
            except StoreError as e:
                with s.lock:
                    s.error, s.dirty, s.fails = str(e), True, s.fails + 1
                    s.timer = None                        # this one has run: the next try is set here, not left to the next edit
                    self._schedule(ws, s, min(self.retry_first * 2 ** (s.fails - 1), RETRY_MAX))
                _failed("save", "workspace", e, ws)

    def flush(self) -> None:
        """Upload every workspace now, and wait for uploads under way (tests, shutdown)."""
        while self._threads:
            self._threads.pop(0).join(30)
        for ws, s in list(self._ws.items()):
            if s.timer is not None:
                s.timer.cancel()
            if s.sha is None and not worth_keeping(s.docs):
                continue
            self._push(ws)

    def status(self, ws: str | None) -> dict:
        s = self._ws.get(ws) if ws else None
        return {"repo": self.remote.repo if self.remote else None, "disk": str(self.root),
                "loaded": bool(s and s.loaded), "keys": len(s.docs) if s else 0,
                "held": bool(s and s.sha is None and not worth_keeping(s.docs)),
                "pending": bool(s and s.dirty), "saved_at": s.saved_at if s else None, "error": s.error if s else None}

    # ── bars: Yahoo's daily history, so a cold start asks Yahoo only for what is new ──
    # bars/<interval>/<ticker>.parquet, the instrument's metadata in the frame's attrs. The disk copy is rewritten as
    # new sessions arrive; the repository's at most once every BARS_EVERY_SESSIONS sessions (the recent ones are asked of
    # Yahoo anyway), or at once when the older history changed (a split). What the repository holds is remembered on
    # disk beside the copy (<ticker>.repo.json), so a server that restarts on the same disk does not upload it again.
    @staticmethod
    def _bars_rel(interval: str, ticker: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9._=^&\-]", "_", ticker)[:120]
        return f"bars/{re.sub(r'[^a-z0-9]', '', interval)}/{safe}.parquet"

    def bars_get(self, interval: str, ticker: str):
        """The kept bars (a DataFrame, its metadata in attrs), from disk or else the repository; None if none."""
        import pandas as pd
        rel = self._bars_rel(interval, ticker)
        raw = self._read_disk(rel)
        if raw is None and self.remote is not None:
            try:
                raw, sha = self.remote.fetch(rel)
            except StoreError as e:
                _failed("source", rel, e)
                raw = None
            if raw is not None:
                self._write_disk(rel, raw)
                try:
                    f = pd.read_parquet(io.BytesIO(raw))
                    self._bars_note(rel, f, sha)
                except Exception:  # noqa: BLE001 - a copy that cannot be read is no copy
                    return None
                return f
        if raw is None:
            return None
        try:
            return pd.read_parquet(io.BytesIO(raw))
        except Exception:  # noqa: BLE001
            return None

    def _bars_note(self, rel: str, f, sha: str | None) -> None:
        """Remember what the repository holds: its sha, last session, length and a digest of its older half."""
        state = {"sha": sha, "last": str(f.index[-1]) if len(f) else None, "n": len(f), "old": _old_digest(f)}
        self._write_disk(rel + ".repo.json", json.dumps(state).encode())

    def _bars_repo(self, rel: str) -> dict | None:
        raw = self._read_disk(rel + ".repo.json")
        try:
            return json.loads(raw) if raw else None
        except ValueError:
            return None

    def bars_put(self, interval: str, ticker: str, f, meta: dict | None = None) -> None:
        """Keep ``f``: on disk now; in the repository when it is new there, BARS_EVERY_SESSIONS sessions ahead of the
        repository's copy, or its older history changed."""
        import pandas as pd
        if f is None or not len(f):
            return
        rel = self._bars_rel(interval, ticker)
        f = f.copy()
        f.attrs = {k: v for k, v in (meta or {}).items() if isinstance(v, (str, int, float)) and not isinstance(v, bool)}
        buf = io.BytesIO()
        f.to_parquet(buf, compression="zstd")
        data = buf.getvalue()
        self._write_disk(rel, data)
        if self.remote is None:
            return
        repo = self._bars_repo(rel)
        if repo is not None:
            ahead = int((f.index > pd.Timestamp(repo["last"])).sum()) if repo.get("last") else len(f)
            if ahead < BARS_EVERY_SESSIONS and repo.get("old") == _old_digest(f, int(repo.get("n") or 0) // 2):
                return
        with self._lock:
            if rel in self._bars_busy:
                return
            self._bars_busy.add(rel)

        def up():
            try:
                with self._push_lock:
                    sha = (repo or {}).get("sha")
                    for _ in range(3):
                        try:
                            sha = self.remote.put(rel, data, sha, f"Anumaan: bars {interval} {ticker} ({len(f):,} to {f.index[-1]:%d %b %Y})")
                            break
                        except StoreConflict:
                            _, sha = self.remote.fetch(rel)     # another server kept it first: ours is as new or newer
                    else:
                        raise StoreError(f"{rel} kept changing in the repository")
                    self._bars_note(rel, f, sha)
            except StoreError as e:
                _failed("save", rel, e)
            finally:
                with self._lock:
                    self._bars_busy.discard(rel)
        t = threading.Thread(target=up, daemon=True, name="anumaan-bars")
        self._threads.append(t)
        t.start()

    # ── snapshots: the last good copy of what Yahoo rations ──
    @staticmethod
    def _snap_rel(kind: str, key: str) -> str:
        safe = re.sub(r"[^A-Za-z0-9._=^&\-]", "_", key)[:120]
        return f"snapshots/{re.sub(r'[^a-z]', '', kind)}/{safe}.json"

    def snapshot_put(self, kind: str, key: str, obj) -> None:
        """Keep ``obj`` (JSON-able) as the last good copy: disk now, the repository at most daily, in the background."""
        rel = self._snap_rel(kind, key)
        body = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
        digest = hashlib.sha1(body.encode()).hexdigest()
        data = json.dumps({"saved": now_ms(), "data": json.loads(body)}, separators=(",", ":")).encode()
        self._write_disk(rel, data)
        if self.remote is None:
            return
        last = self._snap.get(rel)
        if last and (last[1] == digest or time.time() - last[0] < SNAPSHOT_EVERY):
            return
        self._snap[rel] = (time.time(), digest)

        def up():
            with self._push_lock:
                try:
                    _, sha = self.remote.fetch(rel)
                    self.remote.put(rel, data, sha, f"Anumaan: {kind} {key}")
                except StoreError as e:
                    self._snap.pop(rel, None)
                    _failed("save", rel, e)
        t = threading.Thread(target=up, daemon=True, name="anumaan-snapshot")
        self._threads.append(t)
        t.start()

    def snapshot_get(self, kind: str, key: str):
        """``(obj, saved epoch ms)`` of the last good copy, from disk or else the repository; ``(None, None)`` if none."""
        rel = self._snap_rel(kind, key)
        raw = self._read_disk(rel)
        if raw is None and self.remote is not None:
            try:
                raw, sha = self.remote.fetch(rel)
                if raw is not None:
                    self._write_disk(rel, raw)
                    self._snap[rel] = (time.time(), "")
            except StoreError:
                raw = None
        if not raw:
            return None, None
        try:
            got = json.loads(raw.decode())
            return got.get("data"), got.get("saved")
        except ValueError:
            return None, None


# ══════════════════════════════════════════════════════════════════════════════
# SETTINGS
# ══════════════════════════════════════════════════════════════════════════════

_store: Store | None = None
_conf: tuple | None = None


def configure(repo: str | None = None, token: str | None = None, path: str | None = None, branch: str | None = None,
              root: str | None = None) -> Store:
    """The process's store. Unset values fall back to ``ANUMAAN_STORE_REPO`` / ``_TOKEN`` / ``_PATH`` / ``_BRANCH`` /
    ``_DIR``. Called on every run; the store is rebuilt only when the settings change."""
    global _store, _conf
    repo = repo or os.environ.get("ANUMAAN_STORE_REPO")
    token = token or os.environ.get("ANUMAAN_STORE_TOKEN")
    path = path or os.environ.get("ANUMAAN_STORE_PATH") or ""
    branch = branch or os.environ.get("ANUMAAN_STORE_BRANCH") or None
    conf = (repo, token, path, branch, root)
    if _store is None or conf != _conf:
        remote = GitHubStore(repo=repo, token=token, path=path, branch=branch) if repo and token else None
        _store, _conf = Store(root=root, remote=remote), conf
    return _store


def store() -> Store:
    return _store or configure()
