import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from src.api import app


@pytest.fixture
def client():
    return TestClient(app)


def test_post_chat(client, monkeypatch):
    # Mock the get_bot_reply to avoid network calls
    import src.rag as rag
    import src.api as api

    monkeypatch.setattr(rag, "get_bot_reply", lambda msg: f"echo: {msg}")
    # also patch the reference imported in the API module
    monkeypatch.setattr(api, "get_bot_reply", lambda msg: f"echo: {msg}")

    res = client.post("/chat", json={"user_message": "hello"})
    assert res.status_code == 200
    data = res.json()
    assert data["reply"] == "echo: hello"


def test_post_chat_upstream_error(client, monkeypatch):
    # ensure HTTP endpoint returns structured error payload when UpstreamError is raised
    import src.rag as rag
    import src.api as api

    def raise_err(msg):
        raise rag.UpstreamError(502, "Model service unavailable", retry_after=30, error_id="cafebabe")

    monkeypatch.setattr(api, "get_bot_reply", raise_err)

    res = client.post("/chat", json={"user_message": "will-fail"})
    assert res.status_code == 502
    data = res.json()
    assert data.get("error_type") == "upstream"
    assert data.get("error_id") == "cafebabe"
    assert data.get("retry_after") == 30


def test_ws_echo(client, monkeypatch):
    import src.rag as rag
    import src.api as api

    monkeypatch.setattr(rag, "get_bot_reply", lambda msg: f"echo_ws: {msg}")
    monkeypatch.setattr(api, "get_bot_reply", lambda msg: f"echo_ws: {msg}")

    with client.websocket_connect("/ws") as ws:
        ws.send_text("ping")
        data = ws.receive_text()
        assert data == "echo_ws: ping"
