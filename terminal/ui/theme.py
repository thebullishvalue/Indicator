"""Anumaan terminal - the design system's CSS (Graphite / Paper, from Tattva, shared with Pragyam and Arthagati).

theme.css is the shared stylesheet, unchanged apart from its header: the dark token block, every component rule
reading var(--token). Paper is a second, smaller :root injected after it. terminal.css adds the terminal's own
layout: the toolbar, the chart frame, the rail and the bottom panel.
"""
from __future__ import annotations

import functools
import html
import re
from functools import lru_cache
from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent
VERSION = "1.33.2"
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
# Chrome on an iPad can keep the page's old width after a turn (or after a turn made while its tab was in the background):
# the window is 1180 wide, the page is still laid out at 820 and the rest is blank. Asking it to measure again, which is
# all this did before, gets the old width again. So the window's own size (outerWidth) is compared with the page's: when the window
# has changed and the page has not, the page that frames this one is given the width in numbers and its frame the height, in one
# step so that the page is drawn once, and both are taken back at the turn back. The host's ground is the page's own
# colour meanwhile, not white. A width that does not take, or that shrinks the page, is put
# back and not tried again. Touch screens only; a pinch or a chosen text size changes neither side of the comparison.
# Add ?turncheck to an app's address for a box that shows what the device reports.
_TURN_GUARD_JS = (  # no double quotes or backslashes: it is embedded in a string below
    "(function(){if(window.__turnGuard)return;window.__turnGuard=true;"
    "if(!window.matchMedia('(pointer: coarse)').matches)return;"
    "var T=window,F=null;try{if(window.top!==window&&window.top.document&&window.top.document.documentElement){"
    "T=window.top;F=window.frameElement;}}catch(e){T=window;F=null;}"
    "var R=document.documentElement,said='',tried='',busy=false,was=null,good=null,base=0;"
    "function now(){return{W:T.outerWidth||0,H:T.outerHeight||0,w:R.clientWidth,h:R.clientHeight};}"
    "function near(a,b){return Math.abs(a-b)<40;}"
    "function meta(){return T.document.querySelector('meta[name=viewport]');}"
    "function put(c){var m=meta();if(m){if(was===null)was=m.content;m.content=c;}}"
    "function back(){var m=meta();if(m&&was!==null&&m.content!==was)m.content=was;"
    "if(F)F.style.maxHeight=F.style.maxWidth='';}"
    "function level(){var s=T.document.scrollingElement;if(s&&s.scrollLeft)s.scrollLeft=0;}"
    "function ground(){var a=document.querySelector('.stApp'),c=a&&getComputedStyle(a).backgroundColor;"
    "if(c&&T.document.documentElement.style.backgroundColor!==c){"
    "T.document.documentElement.style.backgroundColor=c;"
    "if(T.document.body)T.document.body.style.backgroundColor=c;}}"
    "function keep(){good=now();tried='';busy=false;}"
    "function look(){var n=now();ground();if(busy||!n.W||!n.w)return;if(!good){good=n;base=n.w;return;}"
    "var id=n.W+'x'+n.H;if(near(n.W,good.W)){if(F&&F.style.maxHeight&&!near(n.H,good.H)){"
    "F.style.maxHeight=(n.H-good.H+good.h)+'px';good=now();}else if(near(n.w,good.w)?near(n.H,"
    "good.H):tried!==id)good=n;return;}"
    "if(!near(n.w,good.w)){if(tried!==id)good=n;return;}"
    "if(tried===id)return;busy=true;setTimeout(function(){fix(n.W,n.H);},90);}"
    "function fix(W,H){var g=good,n=now();if(!near(n.W,W)){busy=false;return look();}if(!near(n.w,g.w)){"
    "said='turned by itself';return keep();}"
    "var want=Math.round(W*g.w/g.W),h=H-(g.H-g.h),t=Date.now();"
    "if(was!==null&&near(want,base)){back();level();wait(function(ok){if(ok){"
    "said='put back in '+(Date.now()-t)+' ms';return keep();}set();});}else set();"
    "function set(){put((was||meta()&&meta().content||'').replace(/width=[0-9a-z.-]+/,'width='+want));if(F){"
    "F.style.maxHeight=h>200?h+'px':'';F.style.maxWidth=want<g.w?want+'px':'';}level();"
    "wait(function(ok){var v=T.visualViewport;if(ok&&!(v&&v.scale<0.9)){"
    "said='set to '+want+' x '+h+' in '+(Date.now()-t)+' ms';keep();return setTimeout(function(){"
    "if(near(T.outerWidth,W)&&!near(now().w,want))no();},400);}"
    "no();});}"
    "function no(){said='could not set '+want+', put back';tried=W+'x'+H;back();good=g;busy=false;}"
    "function wait(done){var k=0;(function step(){if(near(now().w,want))return done(true);"
    "if(++k>12)return done(false);setTimeout(step,40);})();}}"
    "var soon=function(){look();[60,200,500,1300].forEach(function(t){setTimeout(look,t);});};"
    "['resize','orientationchange','pageshow','focus'].forEach(function(e){T.addEventListener(e,soon);"
    "if(T!==window)window.addEventListener(e,soon);});"
    "document.addEventListener('visibilitychange',soon);"
    "if(T.visualViewport)T.visualViewport.addEventListener('resize',soon);"
    "look();setInterval(look,1000);"
    "if((T.location.search+window.location.search).indexOf('turncheck')>=0){var b=document.createElement('pre');"
    "b.id='turn-check';"
    "b.style.cssText='position:fixed;left:8px;top:8px;z-index:999999;margin:0;padding:10px;background:#fff;"
    "color:#111;border:1px solid #111;font:13px/1.5 monospace';"
    "document.body.appendChild(b);setInterval(function(){var n=now(),v=T.visualViewport||{},m=meta();"
    "b.textContent=['window '+n.W+' x '+n.H,'page '+n.w+' x '+n.h,"
    "'host '+T.document.documentElement.clientWidth+' x '+T.document.documentElement.clientHeight,"
    "'seen '+Math.round(v.width)+' x '+Math.round(v.height)+' at '+(v.scale||1).toFixed(2),"
    "'screen '+screen.width+' x '+screen.height+' '+((screen.orientation||{}).type||''),"
    "'line '+(m?m.content.slice(0,40):'none'),'guard '+(said||'waiting')].join(String.fromCharCode(10));},500);}"
    "})();"
)


# ── Touch guard ──────────────────────────────────────────────────────────────────
# A finger moved over a chart was taken for a zoom, and the page stood still. Now it moves the page, and a tap shows the
# chart's figures until the next touch (the browser says the mouse has left as the finger lifts, which took them away; so it
# is with the hint of a (?)). Zoom or Pan pressed in a chart's toolbar gives that chart to the finger, and pressed again gives
# the page back. A mouse is as it was. A page chosen from the rail closes it on a phone and on a small iPad, which calls
# itself a Mac. No button shows a mouse's hint under a finger: an iPhone may spend the first tap on it.
_TOUCH_GUARD_JS = (  # no double quotes: it is embedded in one below
    "(function(){if(window.__touchGuard)return;window.__touchGuard=true;"
    "var at=null,finger=false,held=null,HINT='[data-testid=stTooltipHoverTarget],.js-plotly-plot .nsewdrag';"
    "function near(e,q){return e.target&&e.target.closest?e.target.closest(q):null;}"
    "function chart(e){var d=near(e,'.js-plotly-plot .draglayer');return d&&!d.closest('.js-plotly-plot').__finger;}"
    "document.addEventListener('pointerdown',function(e){var h=held;at=e.target;finger=e.pointerType==='touch';held=null;"
    "if(h&&!h.contains(at))h.dispatchEvent(new MouseEvent('mouseout',{bubbles:true,relatedTarget:document.body}));},true);"
    "window.addEventListener('touchstart',function(e){if(chart(e))e.stopImmediatePropagation();},{capture:true,passive:true});"
    "window.addEventListener('mousedown',function(e){if(finger&&chart(e))e.stopImmediatePropagation();},true);"
    "window.addEventListener('mouseover',function(e){if(finger&&near(e,'button'))e.stopImmediatePropagation();},true);"
    "window.addEventListener('mouseout',function(e){var h=finger&&e.isTrusted&&near(e,HINT);"
    "if(h&&at&&h.contains(at)){held=h;e.stopImmediatePropagation();}},true);"
    "document.addEventListener('click',function(e){var b=near(e,'.js-plotly-plot .modebar-btn');"
    "if(b&&finger){var g=b.closest('.js-plotly-plot'),v=b.getAttribute('data-attr')==='dragmode'?b.getAttribute('data-val'):'';"
    "g.__finger=v&&g.__finger!==v?v:'';}"
    "if(window.innerWidth<768&&near(e,'[data-testid=stSidebarNavLink]'))setTimeout(function(){"
    "var c=document.querySelector('[data-testid=stSidebar][aria-expanded=true] [data-testid=stSidebarCollapseButton] button');"
    "if(c)c.click();},150);},true);"
    "})();"
)


def one_stays(key: str, start, then=None):
    """For a segmented control, as its ``on_change`` and in place of its ``default``: the lit segment pressed again stays lit.
    Streamlit gives None for that press, so none was marked and the page fell back to the first choice. With a ``default``
    as well Streamlit prints a developer's warning on the page, so the first choice is put in the session here."""
    ss = st.session_state
    if ss.get(key) is None:
        ss[key] = start
    ss[f"_one_{key}"] = ss[key]

    def put() -> None:
        if ss.get(key) is None:
            ss[key] = ss[f"_one_{key}"]
        if then:
            then()
    return put


def unseen(script: str) -> None:
    """Run ``script`` in the page without taking room: the mark before it lifts both out of the layout."""
    from streamlit.components.v1 import html as _html

    st.markdown('<span class="unseen"></span>', unsafe_allow_html=True)
    _html(script, height=0)


def turn_guard() -> None:
    """Puts the guard on the page once; the frame that carries it takes no room."""
    unseen(
        "<script>(function(){try{var d=window.parent.document;"
        "if(d.getElementById('turn-guard'))return;var s=d.createElement('script');s.id='turn-guard';"
        's.textContent="' + _TURN_GUARD_JS + _TOUCH_GUARD_JS + '";d.head.appendChild(s);}catch(e){}})();</script>')


@functools.lru_cache(maxsize=2)
def _plain_css(files: tuple) -> str:
    """The stylesheets without their comments and indents: these are for whoever edits them, and were 40% of what every visit was sent."""
    css = "\n".join(Path(f).read_text(encoding="utf-8") for f, _ in files)
    return re.sub(r"\n\s*", "\n", re.sub(r"/\*.*?\*/", "", css, flags=re.S))


@lru_cache(maxsize=4)
def _lean(css: str) -> str:
    """The stylesheet without its notes, which were near half of it: the browser reads it again at each page."""
    return re.sub(r"\s*\n\s*", "\n", re.sub(r"/\*.*?\*/", "", css, flags=re.S))


def inject_css(theme: str = "dark") -> None:
    files = (HERE / "theme.css", HERE / "terminal.css")
    css = _plain_css(tuple((str(f), f.stat().st_mtime_ns) for f in files))
    # Paper's colours are always on the page, switched on or off by `media`: the browser changes the look by itself at a click (bridge/palette.js, look)
    st.markdown(f"<style>{_lean(css)}</style><style class=\"an-paper\" media=\"{'all' if theme == 'light' else 'not all'}\">{_lean(LIGHT_TOKENS)}</style>",
                unsafe_allow_html=True)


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
