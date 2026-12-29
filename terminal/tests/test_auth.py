"""The password in front of the terminal: what is asked for, what a device may keep, and that nothing runs before it."""
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui import auth

PW = "correct horse"


@pytest.fixture()
def page(monkeypatch, tmp_path):
    """The real page, with every road to Yahoo and the store closed: reaching one before sign-in is the failure."""
    from streamlit.testing.v1 import AppTest

    from engine import data, store
    monkeypatch.setenv("ANUMAAN_PASSWORD", PW)
    monkeypatch.setenv("ANUMAAN_STORE_DIR", str(tmp_path))
    monkeypatch.setattr(auth, "_PENALTY_S", 0.0)
    auth._RECENT.clear()
    reached = []

    def closed(*a, **k):
        reached.append(1)
        raise RuntimeError("past the sign-in")
    monkeypatch.setattr(store, "configure", closed)
    monkeypatch.setattr(data, "resolve", closed)
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=60), reached


def test_nothing_runs_before_the_password_is_right(page):
    at, reached = page
    at.run()
    assert not at.exception and not reached
    assert [t.label for t in at.text_input] == ["Password"] and [b.label for b in at.button] == ["Sign in"]
    at.text_input[0].input("wrong")
    at.button[0].click().run()
    assert any("not right" in m.value for m in at.markdown) and not reached and not at.exception
    at.text_input[0].input(PW)
    at.button[0].click().run()
    assert reached


def test_an_empty_password_never_opens_it(page):
    at, reached = page
    at.run()
    at.button[0].click().run()
    assert not reached and [t.label for t in at.text_input] == ["Password"]


def test_a_device_token_holds_to_its_date_and_its_password():
    ok = auth._token(PW, int(time.time()) + 86400)
    assert auth._token_ok(ok, PW) and PW not in ok
    assert not auth._token_ok(ok, "another")
    assert not auth._token_ok(auth._token(PW, int(time.time()) - 1), PW)            # over
    assert not auth._token_ok(auth._token(PW, int(time.time()) + 400 * 86400), PW)  # longer than a stay is given
    for bad in (None, "", ".", "abc.def", ok[:-1], "9" + ok, "१२३.x"):
        assert not auth._token_ok(bad, PW)


@pytest.mark.parametrize("left,inside", [(False, True), (True, False)])
def test_a_kept_device_opens_unless_this_session_signed_out(monkeypatch, left, inside):
    monkeypatch.setenv("ANUMAAN_PASSWORD", PW)
    monkeypatch.setattr(auth, "_cookie", lambda n: auth._token(PW, int(time.time()) + 3600) if n == auth._COOKIE else None)
    monkeypatch.setattr(auth.st, "session_state", {auth._LEFT: left})
    assert auth.signed_in() is inside


def test_with_no_password_it_runs_open(monkeypatch):
    monkeypatch.setattr(auth, "configured_password", lambda: None)
    monkeypatch.setattr(auth.st, "session_state", {})
    assert auth.signed_in() and not auth.is_locked()


def test_signing_out_leaves_nothing_of_the_terminal_on_the_page():
    """The search, the shortcuts and a phone's bar are put on the page's body, which Streamlit does not clear."""
    gate = (ROOT / "ui" / "auth.py").read_text(encoding="utf-8").split("def render_sign_in")[1]
    assert "<style>:is(.an-pal, .an-dock, .an-busy) { display: none !important; }</style>" in gate
    assert "if ($('.st-key-gate')) return;" in (ROOT / "ui" / "static" / "bridge" / "palette.js").read_text(encoding="utf-8")
