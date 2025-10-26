import json
import os
import sys

# Ensure the backend package dir is on sys.path so `import src` works when tests run
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient

from src.api import app


def test_ws_success(monkeypatch):
    # Mock get_bot_reply to return an echoed message
    import src.rag as rag
    import src.api as api

    # monkeypatch the function used inside the running app module
    monkeypatch.setattr(api, "get_bot_reply", lambda msg: f"echo_ok: {msg}")

    client = TestClient(api.app)
    with client.websocket_connect("/ws") as ws:
        ws.send_text("hello-e2e")
        data = ws.receive_text()
        assert data == "echo_ok: hello-e2e"


def test_ws_upstream_error(monkeypatch):
    # Mock get_bot_reply to raise UpstreamError and ensure WS receives structured JSON error
    import src.rag as rag

    def raise_err(msg):
        raise rag.UpstreamError(502, "Model service unavailable", retry_after=30, error_id="deadbeef")

    import src.api as api
    monkeypatch.setattr(api, "get_bot_reply", raise_err)

    client = TestClient(api.app)
    with client.websocket_connect("/ws") as ws:
        ws.send_text("cause-error")
        data = ws.receive_text()
        # should be JSON string with type:error
        obj = json.loads(data)
        assert obj.get("type") == "error"
        assert obj.get("code") == 502
        assert obj.get("message") == "Model service unavailable"
        assert obj.get("retry_after") == 30
        assert obj.get("error_id") == "deadbeef"
