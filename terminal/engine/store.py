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
import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import requests

log = logging.getLogger("anumaan.store")

API = "https://api.github.com"
_TIMEOUT = 30
PUSH_DELAY = 20.0                  # seconds a workspace's edits gather before one commit
SNAPSHOT_EVERY = 24 * 3600         # a snapshot is uploaded again at most daily (it is a fallback, not a feed)
MAX_VALUE = 512 * 1024             # one key's value, as the browser stores it
MAX_DOC = 4 * 1024 * 1024          # one workspace
ID_RE = re.compile(r"^[a-z0-9]{16,48}$")
KEY_RE = re.compile(r"^anumaan\.[A-Za-z0-9._:=^&%\-]{1,160}$")
LOCAL_ONLY = ("anumaan.ts", "anumaan.ws.")      # the browser's own bookkeeping, never synced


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
    sha: str | None = None            # the repository's copy as last seen
    dirty: bool = False               # holds writes the repository has not got
    timer: threading.Timer | None = None
    saved_at: float | None = None     # epoch seconds of the last upload
    error: str | None = None
    lock: threading.RLock = field(default_factory=threading.RLock)


class Store:
    def __init__(self, root: Path | str | None = None, remote: GitHubStore | None = None, push_delay: float = PUSH_DELAY):
        self.root = Path(root or os.environ.get("ANUMAAN_STORE_DIR") or Path.home() / ".anumaan")
        self.remote, self.push_delay = remote, push_delay
        self._ws: dict[str, _WS] = {}
        self._lock = threading.Lock()
        self._push_lock = threading.Lock()        # one commit at a time: concurrent ones race the branch
        self._snap: dict[str, tuple[float, str]] = {}   # snapshot path -> (uploaded at, content hash)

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
            if s.loaded:
                return dict(s.docs)
            rel = f"workspaces/{ws}.json"
            docs = _decode(self._read_disk(rel))
            if self.remote is not None:
                try:
                    raw, s.sha = self.remote.fetch(rel)
                    theirs = _decode(raw)
                    if newer(docs, theirs):
                        s.dirty = True               # this disk holds writes the repository never got
                    docs = merge(docs, theirs)
                    s.error = None
                except StoreError as e:
                    s.error = str(e)
                    log.error(f"Workspace load from the repository failed: {e}")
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
            s.docs = merge(s.docs, changed)
            if len(_encode(ws, s.docs)) > MAX_DOC:
                raise ValueError("workspace too large")
            self._write_disk(f"workspaces/{ws}.json", _encode(ws, s.docs))
            s.dirty = True
            self._schedule(ws, s)
            return dict(s.docs)

    def _schedule(self, ws: str, s: _WS) -> None:
        if self.remote is None or (s.timer is not None and s.timer.is_alive()):
            return
        s.timer = threading.Timer(self.push_delay, self._push, args=(ws,))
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
                    s.sha, s.saved_at, s.error = sha, time.time(), None
                    s.docs = merge(s.docs, docs)
                    self._write_disk(rel, _encode(ws, s.docs))
                log.info(f"Workspace {ws[:6]}… saved to {self.remote.repo} ({len(docs)} keys).")
            except StoreError as e:
                with s.lock:
                    s.error, s.dirty = str(e), True       # kept dirty: the next edit tries again
                log.error(f"Workspace save failed: {e}")

    def flush(self) -> None:
        """Upload every workspace now (tests, shutdown)."""
        for ws, s in list(self._ws.items()):
            if s.timer is not None:
                s.timer.cancel()
            self._push(ws)

    def status(self, ws: str | None) -> dict:
        s = self._ws.get(ws) if ws else None
        return {"repo": self.remote.repo if self.remote else None, "disk": str(self.root),
                "loaded": bool(s and s.loaded), "keys": len(s.docs) if s else 0,
                "pending": bool(s and s.dirty), "saved_at": s.saved_at if s else None, "error": s.error if s else None}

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
                    log.error(f"Snapshot save failed ({rel}): {e}")
        threading.Thread(target=up, daemon=True, name="anumaan-snapshot").start()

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
