"""Anumaan terminal - the way in: one password in front of the terminal, as Nivesa has.

The password is read from ``ANUMAAN_PASSWORD`` (environment) or ``[auth] password`` in the app's secrets, never from
the repository. Signed out, the page is the name and the form: no symbol is looked up, no bar is asked for and no
workspace is read until the password is right. With none set the terminal runs open, and the Workspace dialog says so.

  - compared in constant time; after three wrong tries on this server each further one waits longer;
  - "Keep me signed in" leaves a cookie on the device for 30 days: an expiry date and its signature, never the
    password. A new password ends every one, and "Sign out" (Workspace dialog) ends this device's.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import time

import streamlit as st

_OK, _KEEP, _LEFT = "_auth_ok", "_auth_keep", "_auth_left"
_FREE_TRIES, _PENALTY_S, _MAX_PENALTY_S, _WINDOW_S = 3, 2.0, 10.0, 900
_RECENT: list[float] = []            # this server's failed tries, whichever session made them
_COOKIE, _LOOK, _DAYS = "anumaan_device", "anumaan_look", 30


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
    if not ss.get(_LEFT) and _token_ok(_cookie(_COOKIE), pw):
        ss[_OK] = True
        return True
    return False


def render_cookies(appearance: str) -> None:
    """Write what this device is to remember: the theme, and the stay it was asked for or its end. The browser does it,
    as Streamlit gives an app no way to send a cookie. Every value is made here."""
    if not is_locked():
        return
    from streamlit.components.v1 import html
    ss = st.session_state
    jar = [(_LOOK, appearance, 365 * 86400)] if signed_in() and appearance in ("Paper", "Slate") else []
    if ss.get(_KEEP):
        jar.append((_COOKIE, ss[_KEEP], _DAYS * 86400))
    elif ss.get(_LEFT):
        jar.append((_COOKIE, "", 0))
    if not jar:
        return
    tail = "(location.protocol === 'https:' || parent.location.protocol === 'https:' ? '; Secure' : '')"
    with st.container(key="device-cookie"):
        html("<script>" + "".join(f"document.cookie = '{k}={v}; path=/; max-age={age}; SameSite=Lax' + {tail};" for k, v, age in jar)
             + "</script>", height=0)


def render_sign_in(product: str) -> None:
    """The name and the form, and nothing else. The right password reruns the page, which then opens the terminal."""
    ss, pw = st.session_state, configured_password() or ""
    with st.container(key="gate"):
        st.markdown(f'<div class="nav-brand"><div class="mark">{product.upper()[:3]}<span class="accent-ink">{product.upper()[3:]}</span></div>'
                    '<div class="tagline"><span>अनुमान</span> <span>· Chart Terminal</span></div></div>', unsafe_allow_html=True)
        with st.form("signin", border=True):
            given = st.text_input("Password", type="password", key="signin_pw", autocomplete="current-password")
            keep = st.checkbox("Keep me signed in", key="signin_keep",
                               help=f"On this device, for {_DAYS} days or until you sign out. Leave it off on a shared one.")
            sent = st.form_submit_button("Sign in", type="primary", width="stretch")
        if not sent:
            return
        fails = _recent_fails()
        if fails >= _FREE_TRIES:
            time.sleep(min(_MAX_PENALTY_S, _PENALTY_S * (fails - _FREE_TRIES + 1)))
        if pw and hmac.compare_digest(given.encode("utf-8"), pw.encode("utf-8")):
            ss[_OK], ss[_LEFT] = True, False
            ss[_KEEP] = _token(pw, int(time.time()) + _DAYS * 86400) if keep else None
            _RECENT.clear()
            st.rerun()
        _RECENT.append(time.time())
        st.markdown('<div class="notice notice-error"><span><b>Not signed in.</b> That password is not right.</span></div>', unsafe_allow_html=True)


def sign_out() -> None:
    ss = st.session_state
    ss[_OK], ss[_KEEP], ss[_LEFT] = False, None, True
