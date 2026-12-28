"""1.27.0: every note stands in a box, in plain words, and says what the code does."""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import anumaan as P  # noqa: E402
from ui import desk, panels, say  # noqa: E402

PAGES = [ROOT / "app.py", ROOT / "ui" / "panels.py", ROOT / "ui" / "desk.py", ROOT / "ui" / "auth.py", ROOT / "ui" / "say.py"]
BANNED = re.compile(r"\b[Dd]ial\b|\bbp\b|[Tt]erm structure|\bVs plain\b|\bNaked\b|[Aa]nnuali[sz]ed\b|shrunk|bootstrap|\bredeploy|intrabars|^Ok$|[a-z]{2} - [a-z]{2}")
INPUTS = {"text_input", "number_input", "selectbox", "checkbox", "toggle", "file_uploader", "slider", "multiselect", "date_input"}


def said(tree: ast.AST) -> list[str]:
    """Every string in the code but docstrings, names looked up, and what goes to the log."""
    skip = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Subscript):
            skip |= {id(c) for c in ast.walk(n.slice)}
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and (
                n.func.attr in {"get", "replace"} or getattr(n.func.value, "id", "") in {"console", "usage"}):
            skip |= {id(c) for a in [*n.args, *(k.value for k in n.keywords)] for c in ast.walk(a)}
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip]


def parsed(path: Path) -> ast.AST:
    return ast.parse(path.read_text(encoding="utf-8"))


def loose(tree: ast.AST) -> list[int]:
    """Lines that put a note on the bare page: a caption, or a box written by hand."""
    return [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "caption"] + \
           [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and 'class="notice ' in n.value]


@pytest.mark.parametrize("path", PAGES, ids=lambda p: p.stem)
def test_plain_words(path):
    allowed = {"dial"}       # a key of the engine's
    assert not [s for s in said(parsed(path)) if BANNED.search(s) and s not in allowed]


@pytest.mark.parametrize("path", PAGES, ids=lambda p: p.stem)
def test_no_note_on_the_bare_page_and_every_input_explains_itself(path):
    tree = parsed(path)
    assert not loose(tree)
    assert not [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") in INPUTS
                and not {"help", None} & {k.arg for k in n.keywords}]     # None: help comes in **kw (Settings)


def test_the_scans_can_fail():
    bad = ast.parse('st.caption("x")\nst.markdown(\'<div class="notice notice-info">y</div>\')\nx = "The dial, at 5 bp"')
    assert len(loose(bad)) == 2 and any(BANNED.search(s) for s in said(bad))


def test_a_programs_error_is_not_printed():
    for exc in (KeyError("Close"), ConnectionError("HTTPSConnectionPool(host='x')"), RuntimeError("Too Many Requests. Rate limited.")):
        assert str(exc) not in say.trouble(exc)
    assert "limits" in say.trouble(RuntimeError("Too Many Requests")) and "reached" in say.trouble(TimeoutError("timed out"))
    assert "disk" not in say.unsaved(OSError("No space left on disk"))
    assert say.unsaved(ValueError("This workspace is full")) == "This workspace is full."
    import json
    bad = json.JSONDecodeError("Expecting value", "", 0)       # a ValueError too, and not the store's own sentence
    assert "Expecting" not in say.unsaved(bad)
    assert "secrets" in say.store_trouble("GitHub answered 401 saving a/b") and "a/b" not in say.store_trouble("GitHub answered 500 saving a/b")


def test_counts_bars_and_costs():
    assert (say.count(1, "bar"), say.count(1200, "bar"), say.bars("D"), say.bars("4h")) == ("1 bar", "1,200 bars", "daily bars", "4-hour bars")
    assert (panels._cost(5), panels._cost(10), panels._cost(12.5), panels._cost(100)) == ("0.05%", "0.1%", "0.125%", "1%")


def test_a_lakh_crore_fits_a_card():
    assert desk._card_money(1.057219e13, "INR") == "10.57 L Cr" and desk._card_money(-2e12, "INR").startswith("−")
    assert desk._card_money(8e11, "INR") == desk._big(8e11, "INR") and desk._card_money(5e12, "USD") == desk._big(5e12, "USD")


@pytest.mark.parametrize("lo, hi", [(0.4, 6.0), (0.9, 700.0), (0.97, 1.06), (1.0, 1.0), (0.02, 1.1)])
def test_growth_ticks(lo, hi):
    t = panels._growth_ticks(np.array([lo, 1.0, hi]))
    assert 1 <= len(t["tickvals"]) <= 7 and all(lo * 0.999 <= x <= hi * 1.001 for x in t["tickvals"])
    assert all(s.endswith("×") for s in t["ticktext"]) and (hi / lo < 1.01 or len(t["tickvals"]) >= 2)


def test_the_first_reading_comes_when_the_page_says():
    import pandas as pd
    rng, n = np.random.default_rng(1), 300
    c = 100 * np.exp(np.cumsum(rng.normal(0, .01, n)))
    o = c * np.exp(rng.normal(0, .003, n))
    df = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.004, low=np.minimum(o, c) * .996, close=c, volume=1e6),
                      index=pd.date_range("2025-01-01", periods=n, freq="B", tz="Asia/Kolkata"))
    s = P.run(df, P.Inputs())["series"]
    assert int(np.argmax(np.isfinite(np.asarray(s["sig"], float)))) == P.WARM and panels._need() == f"{P.WARM + 1} bars"


def test_the_panel_note_opens_without_a_mouse():
    css = (ROOT / "ui" / "terminal.css").read_text(encoding="utf-8")
    assert 'tabindex="0"' in (ROOT / "ui" / "components.py").read_text(encoding="utf-8") and ".ph-help:focus .ph-help-text" in css
