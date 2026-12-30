"""Anumaan terminal - the way in: one password in front of the terminal, as Nivesa has.

The password is read from ``ANUMAAN_PASSWORD`` (environment) or ``[auth] password`` in the app's secrets, never from
the repository. Signed out, the page is the name and the form: no symbol is looked up, no bar is asked for and no
workspace is read until the password is right. With none set the terminal runs open, and the Workspace dialog says so.

  - compared in constant time; after three wrong tries on this server each further one waits longer;
  - every sign-in leaves a cookie on the device, an expiry date and its signature, never the password: for 30 days with
    "Keep me signed in", else until the browser is closed. A new password ends every one, and "Sign out" (Workspace
    dialog) ends this device's.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time

import streamlit as st

import boot
from ui import components as K, usage

_OK, _KEEP, _LEFT = "_auth_ok", "_auth_keep", "_auth_left"
_FREE_TRIES, _PENALTY_S, _MAX_PENALTY_S, _WINDOW_S = 3, 2.0, 10.0, 900
_RECENT: list[float] = boot.kept("wrong passwords", list)      # this server's failed tries, whichever session made them
_COOKIE, _LOOK, _DAYS = "anumaan_device", "anumaan_appearance", 30


def _recent_fails() -> int:
    _RECENT[:] = [t for t in _RECENT[-200:] if time.time() - t < _WINDOW_S]
    return len(_RECENT)


def configured_password() -> str | None:
    """The password the terminal is locked with, or None when it runs open."""
    env = os.environ.get("ANUMAAN_PASSWORD")
    if env:
        return env
    try:
        pw = st.secrets.get("auth", {}).get("password")
    except Exception:  # noqa: BLE001 - no secrets file is the ordinary local case
        pw = None
    return str(pw) if pw else None


def is_locked() -> bool:
    return configured_password() is not None


@st.cache_resource(show_spinner=False, max_entries=2)
def _key(pw: str) -> bytes:
    """The signing key, from the password alone. Slow to derive on purpose, so a copied cookie is no quick way to guess it."""
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), b"anumaan device sign-in", 600_000)


def _token(pw: str, until: int) -> str:
    return f"{until}.{hmac.new(_key(pw), str(until).encode(), hashlib.sha256).hexdigest()}"


def _token_ok(token: str | None, pw: str) -> bool:
    until = (token or "").partition(".")[0]
    if not (pw and until.isascii() and until.isdigit() and len(until) <= 12
            and time.time() < int(until) <= time.time() + (_DAYS + 1) * 86400):
        return False
    return hmac.compare_digest(str(token).encode("utf-8"), _token(pw, int(until)).encode("utf-8"))


def _cookie(name: str) -> str | None:
    try:
        return st.context.cookies.get(name)
    except Exception:  # noqa: BLE001 - no browser behind this run
        return None


def last_look() -> str:
    """The look this device wore last (bridge/palette.js, look): a new visit opens in it. The workspace, which keeps it too, is read a
    moment later, and a page kept in Slate opened light and turned dark."""
    kept = _cookie(_LOOK)
    return kept if kept in ("Paper", "Slate") else "Slate"


def look(now: str) -> str:
    """The theme to draw this run in. The workspace keeps it, and is not read before sign-in: the form goes by the last
    one this device used."""
    kept = _cookie(_LOOK)
    return now if signed_in() or st.session_state.get(_LEFT) or kept not in ("Paper", "Slate") else kept


def signed_in() -> bool:
    """Whether this session may use the terminal (always, when no password is set)."""
    ss = st.session_state
    pw = configured_password()
    if pw is None or ss.get(_OK):
        return True
    if not ss.get(_LEFT) and _token_ok(kept := _cookie(_COOKIE), pw):
        ss[_OK] = True
        _from_cookie(kept)
        usage.event("sign-in", "ok", "by this device's cookie", kept="30 days" if ss[_STAY] else "this visit")
        return True
    return False


# ── what the browser keeps ──
# As in Samhita. Every sign-in leaves a cookie, or a refresh, a lost connection or an update of the app asks for the
# password again. Asked to stay: 30 days. Not asked: a cookie without an age, which goes when the browser is closed, and
# whose token lasts half a day from the last use.
_STAY, _SINCE = "_auth_stay", "_auth_since"
_VISIT_S, _RENEW_S, _STANDS_S = 43200, 1800, 60


def _put(token: str, until: int = 0, renew: bool = False) -> None:
    """What the browser is to be given. ``renew``: only over a cookie of ours that ends no later, so a tab left open
    neither undoes a sign-out in another tab nor cuts short a longer stay."""
    left = until - time.time()
    st.session_state[_KEEP] = {"token": token, "since": time.time(), "until": until if renew else 0,
                               "age": "" if token and left <= _VISIT_S else f" max-age={max(int(left), 0)};"}


def _remember(pw: str, stay: bool, renew: bool = False) -> None:
    ss = st.session_state
    until = int(time.time()) + (_DAYS * 86400 if stay else _VISIT_S)
    ss[_STAY], ss[_SINCE] = stay, time.time()
    _put(_token(pw, until), until, renew)


def _from_cookie(token: str) -> None:
    """This device was let in by its cookie. A stay is written again to the same day (Safari drops after a week what a
    script wrote); a visit is renewed by the next page."""
    ss, until = st.session_state, int(token.partition(".")[0])
    ss[_STAY] = until - time.time() > _VISIT_S
    if ss[_STAY]:
        _put(token, until, renew=True)


def _script() -> str:
    """The line that writes the cookie. It stands on the page for a minute: one that the next drawing took away at once
    was not always run, and the device was forgotten."""
    ss = st.session_state
    if ss.get(_OK) and is_locked() and not ss.get(_STAY) and time.time() - ss.get(_SINCE, 0) > _RENEW_S:
        _remember(configured_password() or "", False, renew=True)       # in use still
    put = ss.get(_KEEP)
    if not put or time.time() - put["since"] > _STANDS_S:
        ss[_KEEP] = None
        return ""
    only = (f"if (document.cookie.split('; ').some(function (c) {{ return c.indexOf('{_COOKIE}=') === 0 && "
            f"+c.slice({len(_COOKIE) + 1}).split('.')[0] <= {put['until']}; }})) ") if put["until"] else ""
    return (f"{only}document.cookie = '{_COOKIE}={put['token']}; path=/;{put['age']} SameSite=Lax' + "
            "(location.protocol === 'https:' || parent.location.protocol === 'https:' ? '; Secure' : '');")


def render_cookies(appearance: str) -> None:
    """Write what this device is to remember: the theme, and the stay it was asked for or its end. The browser does it,
    as Streamlit gives an app no way to send a cookie. Every value is made here."""
    if not is_locked():
        return
    from streamlit.components.v1 import html
    look_ = (f"document.cookie = '{_LOOK}={appearance}; path=/; max-age={365 * 86400}; SameSite=Lax' + "
             "(location.protocol === 'https:' || parent.location.protocol === 'https:' ? '; Secure' : '');"
             ) if signed_in() and appearance in ("Paper", "Slate") else ""
    with st.container(key="device-cookie"):         # always there, so what follows keeps its place on the page
        if js := look_ + _script():
            html(f"<script>{js}</script>", height=0)
        else:
            st.empty()


def render_sign_in(product: str) -> None:
    """The name and the form, and nothing else. The right password reruns the page, which then opens the terminal."""
    ss, pw = st.session_state, configured_password() or ""
    with st.container(key="gate"):
        # What the page keeps outside Streamlit's own part (the search, a phone's bar, the line at the top) is out of sight while this form stands
        st.html("<style>:is(.an-pal, .an-dock, .an-busy) { display: none !important; }</style>")
        st.markdown(f'<div class="nav-brand"><div class="mark">{product.upper()[:3]}<span class="accent-ink">{product.upper()[3:]}</span></div>'
                    '<div class="tagline"><span>अनुमान</span> <span>· Chart Terminal</span></div></div>', unsafe_allow_html=True)
        with st.form("signin", border=True):
            given = st.text_input("Password", type="password", key="signin_pw", autocomplete="current-password",
                                  help="The one set by whoever runs this terminal. After a few wrong tries, each further one is answered more slowly.")
            keep = st.checkbox("Keep me signed in", key="signin_keep",
                               help=f"For {_DAYS} days on this device, or until you sign out. Without it you stay signed in until the browser is closed, or for half a day without use.")
            sent = st.form_submit_button("Sign in", type="primary", width="stretch")
        if not sent:
            return
        fails = _recent_fails()
        if fails >= _FREE_TRIES:
            time.sleep(min(_MAX_PENALTY_S, _PENALTY_S * (fails - _FREE_TRIES + 1)))
        if pw and hmac.compare_digest(given.encode("utf-8"), pw.encode("utf-8")):
            ss[_OK], ss[_LEFT] = True, False
            _remember(pw, keep)
            _RECENT.clear()
            usage.event("sign-in", "ok", kept=f"{_DAYS} days" if keep else "this visit")
            st.rerun()
        _RECENT.append(time.time())
        usage.event("sign-in", "refused", "password", why="wrong password", tries=len(_RECENT))
        K.box("<b>Not signed in.</b> That password is not right.", "error", markup=True)


def sign_out() -> None:
    ss = st.session_state
    ss[_OK], ss[_LEFT] = False, True
    _put("")
    usage.event("sign-in", "reset", "signed out")
