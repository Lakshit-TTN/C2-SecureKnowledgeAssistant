"""MCP server exposing search_knowledge, get_document_section and list_sources.

The caller's team is derived from the API key in the HTTP headers (`X-API-Key` or
`Authorization: Bearer`). No tool accepts a team or identity argument.

Run:  python -m app.mcp_server   (streamable HTTP on port 8001, endpoint /mcp)
"""

import json
import os

import uvicorn
from mcp.server.mcpserver import Context, MCPServer
from starlette.responses import JSONResponse

from app import audit, tools
from app.auth import Principal, extract_api_key, get_key_store
from app.retrieval.kb import KnowledgeBase

mcp = MCPServer(
    "secure-knowledge-assistant",
    instructions=(
        "Search company documents. Every result carries a citation (document and section). "
        "If nothing is found, say you don't know; do not guess."
    ),
)

_kb: KnowledgeBase | None = None


def get_kb() -> KnowledgeBase:
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb


def _principal(ctx: Context) -> Principal:
    """Resolve the caller from the request headers. Raises when the key is invalid."""
    principal = get_key_store().authenticate(extract_api_key(ctx.headers or {}))
    if principal is None:
        raise PermissionError("Unauthorized")
    return principal


@mcp.tool()
def search_knowledge(query: str, ctx: Context, top_k: int = 5) -> str:
    """Search the company knowledge base. Returns passages with document and section citations."""
    return json.dumps(tools.search_knowledge(get_kb(), _principal(ctx), query, top_k))


@mcp.tool()
def get_document_section(doc_id: str, section_id: str, ctx: Context) -> str:
    """Return the full text of one section, e.g. doc_id='all-it-security-handbook', section_id='devices'."""
    return json.dumps(tools.get_document_section(get_kb(), _principal(ctx), doc_id, section_id))


@mcp.tool()
def list_sources(ctx: Context) -> str:
    """List the documents (latest versions only) the caller is allowed to see."""
    return json.dumps(tools.list_sources(get_kb(), _principal(ctx)))


class ApiKeyMiddleware:
    """Reject any HTTP request without a valid, non-revoked key with 401, before MCP runs."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
        if get_key_store().authenticate(extract_api_key(headers)) is None:
            audit.log_call(team="unknown", key_id="none", tool="mcp", query="",
                           outcome="unauthorized")
            response = JSONResponse({"error": "unauthorized"}, status_code=401,
                                    headers={"WWW-Authenticate": "Bearer"})
            return await response(scope, receive, send)
        return await self.app(scope, receive, send)


def build_app():
    # Stateless: every request carries its own key, so no session can outlive a revoked key.
    app = mcp.streamable_http_app(stateless_http=True, json_response=True, host="0.0.0.0")
    return ApiKeyMiddleware(app)


app = build_app()

if __name__ == "__main__":
    uvicorn.run("app.mcp_server:app", host="0.0.0.0", port=int(os.getenv("MCP_PORT", "8001")))
