"""A5/A6: missing, wrong and revoked keys get 401 on both the API and the MCP server."""

import pytest
from fastapi.testclient import TestClient

from app.agent.graph import build_graph
from app.api import app as api_app
from app.mcp_server import app as mcp_app
from tests.test_agent import FakeLLM

BODY = {"question": "How long must passwords be?"}
MCP_CALL = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
MCP_HEADERS = {"Accept": "application/json, text/event-stream"}


@pytest.fixture
def client(kb):
    with TestClient(api_app) as c:
        c.app.state.graph = build_graph(kb, FakeLLM())
        yield c


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "nope"}, {"X-API-Key": "revoked_key"},
                                     {"Authorization": "Bearer nope"}])
def test_ask_rejects_bad_keys(client, headers):
    assert client.post("/ask", json=BODY, headers=headers).status_code == 401


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "nope"}, {"X-API-Key": "revoked_key"}])
def test_mcp_rejects_bad_keys(headers):
    mcp_client = TestClient(mcp_app)
    r = mcp_client.post("/mcp", json=MCP_CALL, headers={**MCP_HEADERS, **headers})
    assert r.status_code == 401


def test_ask_with_valid_key(client):
    r = client.post("/ask", json=BODY, headers={"X-API-Key": "general_key"})
    assert r.status_code == 200
    data = r.json()
    assert data["answered"] and data["citations"]


def test_ask_accepts_bearer_key(client):
    r = client.post("/ask", json=BODY, headers={"Authorization": "Bearer general_key"})
    assert r.status_code == 200


def test_root_redirects_to_docs(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "/docs"
