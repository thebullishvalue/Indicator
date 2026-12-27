"""Anumaan terminal - the design system's CSS (Graphite / Paper, from Tattva, shared with Pragyam and Arthagati).

theme.css is the shared stylesheet, unchanged apart from its header: the dark token block, every component rule
reading var(--token). Paper is a second, smaller :root injected after it. terminal.css adds the terminal's own
layout: the toolbar, the chart frame, the rail and the bottom panel.
"""
from __future__ import annotations

import functools
import html
import re
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
VERSION = "1.23.3"
PRODUCT = "Anumaan"

LIGHT_TOKENS = """
:root {
    /* Counterpart to the dark block's declaration — see the note there. This
       is what keeps Paper light on a device whose system theme is dark; the
       two together mean the OS preference is never consulted in either
       direction. */
    color-scheme: light;

    /* Paper — the reporting/print theme. Not "dark inverted": a near-white
       ground reflects far more light than a graphite one, so the semantic
       hues are DEEPENED rather than reused. Every value below clears 7:1 on the
       white of a card and on the canvas, where the ratios are given. The canvas
       is grey enough to show a card's edge and no greyer: brightness is what makes
       this the easier theme to read. Red is crimson, which keeps it from amber. */
    --bg:            #EBEEF1;
    --surface-1:     #FFFFFF;
    --well:          var(--surface-1);   /* a field's fill: white (theme.css, ONE INPUT SET) */
    --surface-2:     #F3F5F8;
    --surface-3:     #E2E7EE;

    --ink:           #141920;   /* 15.2:1 */
    --ink-secondary: #2C3643;   /* 10.5:1 */
    --ink-tertiary:  #444E5B;   /*  7.3:1 */
    --spike: rgba(68, 78, 91, 0.45);

    --accent:        #114C8C; --accent-solid: #114C8C; --accent-ink: #114C8C;   /* 7.4:1 */
    --long:          #07594A;   /* 7.1:1 */
    --short:         #8A1F3B;   /* 7.7:1 */
    --caution:       #664A00;   /* 7.1:1 */

    --accent-fill:  rgba(17, 76, 140, 0.07);
    --long-fill:    rgba(7, 89, 74, 0.07);
    --short-fill:   rgba(138, 31, 59, 0.07);
    --caution-fill: rgba(102, 74, 0, 0.07);
    --system-fill:  rgba(17, 76, 140, 0.07);
    --accent-edge:  rgba(17, 76, 140, 0.32);
    --long-edge:    rgba(7, 89, 74, 0.32);
    --short-edge:   rgba(138, 31, 59, 0.32);
    --caution-edge: rgba(102, 74, 0, 0.32);
    --system-edge:  rgba(17, 76, 140, 0.32);

    --line:          rgba(15, 23, 42, 0.18);
    --line-strong:   rgba(15, 23, 42, 0.28);
    --line-faint:    rgba(15, 23, 42, 0.08);

    --violet:        #4F35A0;   /* 7.7:1 */
    --violet-fill:   rgba(79, 53, 160, 0.07);
    --violet-edge:   rgba(79, 53, 160, 0.32);

    --shadow-sm:     0 1px 2px rgba(15, 23, 42, 0.06);
    --shadow-pop:    0 10px 24px rgba(15, 23, 42, 0.12);
}
/* Two rules cannot be expressed as a token swap. On paper the primary
   button's hover needs a DARKER accent (the dark theme's is lighter), and
   the sidebar rail reads better as the tinted surface with the content
   area white — the reverse of the dark theme's arrangement. */
[data-testid="stBaseButton-primary"]:hover { background: #0D3D72 !important; border-color: #0D3D72 !important; }
[data-testid="stSidebar"] { background: var(--surface-2); }

/* ── Reclaiming Streamlit's own natives ──────────────────────────────────
   THIS is why Paper mode looked half-broken. `.streamlit/config.toml` pins
   Streamlit to `base = "dark"` with `textColor = #E1E7F0`, and that is a
   STATIC config — it cannot follow a runtime theme switch. So on Paper the
   token swap repaints every surface white while Streamlit keeps colouring
   its own internals near-white: the navigation labels, button faces, input
   text and placeholders all went white-on-white. "Some fonts or elements
   show up, some do not" is precisely a light ground wearing a dark-theme
   text colour.

   Anything the app styles through its own classes was already fine — which
   is why the effect looked arbitrary rather than total. The rules below
   claim the remainder. They live in LIGHT_TOKENS (not theme.css) because on
   the dark theme Streamlit's defaults are already correct and overriding
   them there would be noise. */
[data-testid="stSidebarNavLink"],
[data-testid="stSidebarNavLink"] span,
[data-testid="stSidebarNavLink"] p { color: var(--ink-tertiary) !important; }
[data-testid="stSidebarNavLink"]:hover,
[data-testid="stSidebarNavLink"]:hover span { color: var(--ink) !important; }
[data-testid="stSidebarNavLink"][aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"] span { color: var(--ink) !important; }
[data-testid="stNavSectionHeader"] { color: var(--ink-quaternary) !important; }

/* Buttons: Streamlit's dark-base face is a dark pill, which on paper reads
   as an inverted, "pressed" control sitting on a white rail. */
[data-testid^="stBaseButton"]:not([data-testid^="stBaseButton-primary"]) {
    background: var(--surface-1) !important;
    color: var(--ink-secondary) !important;
    border-color: var(--line-strong) !important;
}
[data-testid^="stBaseButton"]:not([data-testid^="stBaseButton-primary"]):hover {
    background: var(--surface-2) !important; color: var(--ink) !important;
}
[data-testid="stBaseButton-primary"] {
    background: var(--accent) !important; color: #FFFFFF !important;
}

/* Inputs, their text, and — the easiest one to miss — their placeholders.
   The select's own FACE needs claiming too: BaseWeb paints it from
   Streamlit's dark base, so on Paper the dropdown stayed a dark well with
   dark text while the rail around it went white. */
.stTextInput input, .stNumberInput input, .stTextArea textarea,
.stSelectbox [data-baseweb="select"] span,
.stSelectbox [data-baseweb="select"] div { color: var(--ink) !important; }
input::placeholder, textarea::placeholder { color: var(--ink-quaternary) !important; opacity: 1; }
.stSelectbox [data-baseweb="select"] > div,
.stTextInput input, .stNumberInput input, .stTextArea textarea {
    background: var(--surface-1) !important;
    border-color: var(--line-strong) !important;
}
.stSelectbox [data-baseweb="select"] svg { color: var(--ink-quaternary) !important; }
/* The open menu is a portal at the document root — it inherits nothing from
   the app, so it needs the light surface named explicitly. Selectors match
   the RENDERED markup: the popover shell and a bare `ul` (the listbox role
   lives on the option, not the list). */
[data-baseweb="popover"] > div,
[data-baseweb="popover"] ul,
[data-baseweb="popover"] [data-baseweb="menu"] {
    background: var(--surface-1) !important;
    color: var(--ink) !important;
    border-color: var(--line-strong) !important;
}
[data-baseweb="popover"] [role="option"] { color: var(--ink-secondary) !important; }
[data-baseweb="popover"] [role="option"]:hover { background: var(--surface-2) !important; }
[data-baseweb="popover"] [role="option"][aria-selected="true"] { color: var(--ink) !important; }
/* Tooltips are portalled to the document root like the menus, and Streamlit
   paints them from its static dark base — a black slab with white text on a
   white page. The inner div carries the background, so both are named. */
[data-baseweb="tooltip"], [data-baseweb="tooltip"] > div,
[role="tooltip"], [role="tooltip"] > div {
    background: var(--surface-3) !important;
    color: var(--ink) !important;
    border-color: var(--line-strong) !important;
}

/* Segmented controls and body copy. */
[data-testid="stButtonGroup"] button { color: var(--ink-tertiary) !important; }
[data-testid="stButtonGroup"] button[data-testid$="Active"] { color: var(--ink) !important; }
[data-testid="stMain"], [data-testid="stSidebar"] { color: var(--ink); }
.stMarkdown, .stMarkdown p, .stMarkdown li { color: var(--ink-secondary); }
"""


# ── Turn guard ───────────────────────────────────────────────────────────────
# Safari on an iPad sometimes keeps the zoom, or the sideways scroll, of the way it was
# held: turned to landscape, the page stays as wide as portrait was and the rest is blank.
# After a turn this asks it to measure again: the viewport line is rewritten (and put
# back), any sideways scroll is undone, and charts are told that the width changed. It acts
# on this page and, where the host lets it, on the page that frames it. Touch screens
# only. The width watched is the page's, which a pinch does not change, so nobody's zoom is undone.
_TURN_GUARD_JS = (  # no double quotes: it is embedded in one below
    "(function(){if(window.__turnGuard)return;window.__turnGuard=true;"
    "if(!window.matchMedia('(pointer: coarse)').matches)return;"
    "var wide=function(){return document.documentElement.clientWidth;},last=wide(),busy=false,docs=[document];"
    "try{if(window.top!==window&&window.top.document)docs.push(window.top.document);}catch(e){}"
    "function settle(){busy=true;docs.forEach(function(d){try{"
    "var m=d.querySelector('meta[name=viewport]');if(m){var c=m.getAttribute('data-was')||m.content;"
    "m.setAttribute('data-was',c);m.content='width=device-width, initial-scale=1, maximum-scale=1';"
    "setTimeout(function(){m.content=c;},120);}"
    "var s=d.scrollingElement;if(s&&s.scrollLeft)s.scrollLeft=0;}catch(e){}});"
    "last=wide();window.dispatchEvent(new Event('resize'));setTimeout(function(){busy=false;},200);}"
    "function turned(){[150,700].forEach(function(t){setTimeout(settle,t);});}"
    "var q=window.matchMedia('(orientation: landscape)');"
    "if(q.addEventListener)q.addEventListener('change',turned);else window.addEventListener('orientationchange',turned);"
    "if(window.visualViewport)window.visualViewport.addEventListener('resize',function(){"
    "if(!busy&&Math.abs(wide()-last)>80){last=wide();settle();}});})();"
)


def turn_guard() -> None:
    """Puts the guard on the page once; the frame that carries it takes no room."""
    from streamlit.components.v1 import html as _html

    _html(
        "<script>/* sidebar-popover-guard: lifted out of the layout */(function(){try{var d=window.parent.document;"
        "if(d.getElementById('turn-guard'))return;var s=d.createElement('script');s.id='turn-guard';"
        's.textContent="' + _TURN_GUARD_JS + '";d.head.appendChild(s);}catch(e){}})();</script>',
        height=0,
    )


@functools.lru_cache(maxsize=2)
def _plain_css(files: tuple) -> str:
    """The stylesheets without their comments and indents: these are for whoever edits them, and were 40% of what every visit was sent."""
    css = "\n".join(Path(f).read_text(encoding="utf-8") for f, _ in files)
    return re.sub(r"\n\s*", "\n", re.sub(r"/\*.*?\*/", "", css, flags=re.S))


def inject_css(theme: str = "dark") -> None:
    files = (HERE / "theme.css", HERE / "terminal.css")
    css = _plain_css(tuple((str(f), f.stat().st_mtime_ns) for f in files))
    if theme == "light":
        css += LIGHT_TOKENS
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# ── The progress card ─────────────────────────────────────────────────────────
# The family's one loading surface, in place of Streamlit's spinner: a card with the phase, the step, what it is
# working on and a bar that only moves forward. A chart is built in four phases; the percentage picks the phase.
RUN_PHASES = (
    (1, 0, 29, "Symbol & Bars"),
    (2, 30, 59, "Anumaan Engine"),
    (3, 60, 84, "Volume Profile"),
    (4, 85, 100, "Watchlist"),
)


def _phase_of(pct: int) -> "tuple[int, int, str]":
    """Which phase a percentage falls in, as ``(n, total, name)``."""
    for n, lo, hi, name in RUN_PHASES:
        if lo <= pct <= hi:
            return n, len(RUN_PHASES), name
    return len(RUN_PHASES), len(RUN_PHASES), RUN_PHASES[-1][3]


def progress_bar(slot, pct: int, label: str, sub: str = "") -> None:
    """Render the progress card into an ``st.empty()`` slot (the family's markup; theme.css styles it)."""
    state = " complete" if pct >= 100 else ""
    n, total, phase = _phase_of(pct)
    slot.markdown(
        f'<div class="progress-card{state}">'
        f'<div class="progress-phase">Phase {n} of {total}'
        f'<span class="pp-name">{html.escape(phase)}</span></div>'
        f'<div class="progress-label">'
        f'<span class="pulse-dot"></span>{html.escape(label)}'
        f'<span class="progress-pct">{int(pct)}%</span>'
        f'</div>'
        + (f'<div class="progress-sub">{html.escape(sub)}</div>' if sub else "")
        + f'<div class="progress-track"><i style="width:{int(pct)}%"></i></div>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ── The typographic minus, at the render layer ───────────────────────────────
# Every family number is signed with U+2212, never the hyphen-minus: −0.97, not
# -0.97. Formatting at each source cannot hold that across hundreds of f-strings,
# and a sentence whose number is only sometimes negative passes every test on the
# day it is positive. So the two layers every number reaches the screen through
# apply it: Streamlit's markdown (st.markdown, st.write, columns, the rail), and
# the chart panel's text (fix_hover_formats, below render_chart_panel).
# HTML-aware: only text and title="…" tooltips change; <style> and <script> are
# left alone, and so is a hyphen after a word character or a dot (2026-12-04,
# T-2, NIFTY-50, a-1). The family pins Streamlit exactly, which is what makes
# wrapping DeltaGenerator.markdown safe; a Streamlit upgrade re-checks it.
import re as _mre

_SIGN_RX = _mre.compile(r"(?<![\w.\-])-(?=\d)")
_TAG_RX = _mre.compile(r"(<[^<>]*>)")
_TITLE_RX = _mre.compile(r'(\btitle=")([^"]*)(")')
_RAW_RX = _mre.compile(r"<(style|script)\b", _mre.I)


def typographic_minus(text: str) -> str:
    """``text`` (markdown or HTML) with every hyphen-minus that signs a number made U+2212."""
    if "-" not in text:
        return text
    out, raw = [], None
    for part in _TAG_RX.split(text):
        if part.startswith("<") and part.endswith(">"):
            if raw is None:
                m = _RAW_RX.match(part)
                if m and not part.endswith("/>"):
                    raw = m.group(1).lower()
                elif 'title="' in part:
                    part = _TITLE_RX.sub(lambda t: t.group(1) + _SIGN_RX.sub("−", t.group(2)) + t.group(3), part)
            elif part.lower().startswith(f"</{raw}"):
                raw = None
            out.append(part)
        else:
            out.append(part if raw else _SIGN_RX.sub("−", part))
    return "".join(out)


def _install_typographic_minus() -> None:
    """Route every markdown call through typographic_minus (once per process)."""
    from streamlit.delta_generator import DeltaGenerator
    md = DeltaGenerator.markdown
    if getattr(md, "_typographic_minus", False):
        return

    def markdown(self, body, *args, **kwargs):
        return md(self, typographic_minus(body) if isinstance(body, str) else body, *args, **kwargs)

    markdown.__doc__, markdown.__name__ = md.__doc__, md.__name__
    markdown._typographic_minus = True
    DeltaGenerator.markdown = markdown
    st.markdown = st._main.markdown          # the module-level alias is a bound method: rebind it


def _minus_chart_text(fig) -> None:
    """Trace text labels and annotations carry the typographic minus too."""
    def conv(v):
        if isinstance(v, str):
            return typographic_minus(v)
        if isinstance(v, (list, tuple)):                 # a heatmap's text is a grid
            return [conv(x) for x in v]
        return v

    for tr in fig.data:
        if isinstance(getattr(tr, "name", None), str) and "-" in tr.name:
            tr.name = typographic_minus(tr.name)        # the legend reads the trace's name
        txt = getattr(tr, "text", None)
        if isinstance(txt, str):
            tr.text = typographic_minus(txt)
        elif txt is not None:
            try:
                vals = [list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v for v in txt]
            except TypeError:
                continue
            new = conv(vals)
            if new != vals:
                tr.text = new
    for ann in (fig.layout.annotations or ()):
        if isinstance(ann.text, str) and "-" in ann.text:
            ann.text = typographic_minus(ann.text)


_install_typographic_minus()
