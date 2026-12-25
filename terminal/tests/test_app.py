"""The page's own logic that a browser test would only catch by timing."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def moved_on(monkeypatch):
    """app.moved_on, lifted out of the page (importing app.py would run it), with Streamlit's real request object."""
    import streamlit.runtime.scriptrunner as SR
    from streamlit.proto.WidgetStates_pb2 import WidgetStates
    from streamlit.runtime.scriptrunner_utils.script_requests import ScriptRequests
    from streamlit.runtime.scriptrunner_utils.script_requests import RerunData
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    code = src[src.index("def moved_on()"):src.index("def _quietly(")]

    class State(dict):
        __getattr__ = dict.__getitem__
        __setattr__ = dict.__setitem__
    ss = State(ws_ack=1, cmd_seen=["old"], watch_nonce=5)
    ns = {"json": json, "ss": ss, "D": NS(clean_symbol=lambda s: s or "")}
    exec(code, ns)

    def ask(value):
        req = ScriptRequests()
        if value is not None:
            ws = WidgetStates()
            w = ws.widgets.add()
            w.id, w.json_value = "x", json.dumps(value)
            req.request_rerun(RerunData(widget_states=ws, fragment_id="frag"))
        monkeypatch.setattr(SR, "get_script_run_ctx", lambda: NS(script_requests=req))
        return ns["moved_on"]()
    return ask


@pytest.mark.parametrize("value,want", [
    (None, False),
    ({"kind": "env", "nonce": 2, "cmds": [{"cmd": "open", "n": "a"}]}, True),
    ({"kind": "env", "nonce": 2, "cmds": [{"cmd": "find", "n": "old"}]}, False),        # handled before
    ({"kind": "env", "nonce": 2, "cmds": [], "docs": {"k": 1}}, False),                 # a drawing saved: the page goes on
    ({"kind": "env", "nonce": 2, "cmds": [{"cmd": "refresh", "n": "b"}]}, False),
    ({"kind": "open", "nonce": 6, "symbol": "TCS"}, True),
    ({"kind": "open", "nonce": 5, "symbol": "TCS"}, False)])
def test_the_page_gives_way_only_to_another_chart(moved_on, value, want):
    assert moved_on(value) is want
