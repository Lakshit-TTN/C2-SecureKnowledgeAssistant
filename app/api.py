"""REST API: GET /, GET /healthz, and POST /ask (API-key protected).

Run:  uvicorn app.api:app --port 8000
"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.responses import RedirectResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from app import audit
from app.agent.graph import ask as run_agent
from app.agent.graph import build_graph
from app.agent.llm import GeminiLLM
from app.auth import Principal, extract_api_key, get_key_store
from app.config import NOT_FOUND_MESSAGE
from app.retrieval.kb import KnowledgeBase


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


class Citation(BaseModel):
    doc_id: str
    title: str
    section_id: str
    section_title: str
    citation: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    answered: bool


# Declared as a security scheme so /docs shows an "Authorize" button and sends the header.
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False,
                              description="Your API key, e.g. hr_key, finance_key or general_key")


def require_principal(request: Request, x_api_key: str | None = Security(api_key_header)) -> Principal:
    raw = x_api_key or extract_api_key(request.headers)  # also accepts Authorization: Bearer
    principal = get_key_store().authenticate(raw)
    if principal is None:
        audit.log_call(team="unknown", key_id="none", tool="ask", query="", outcome="unauthorized")
        raise HTTPException(status_code=401, detail="Unauthorized",
                            headers={"WWW-Authenticate": "Bearer"})
    return principal


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.kb = KnowledgeBase()
    app.state.graph = None  # built lazily so the API can start without an LLM key
    yield


app = FastAPI(title="Secure Knowledge Assistant", lifespan=lifespan)


def get_graph(request: Request):
    state = request.app.state
    if state.graph is None:
        state.graph = build_graph(state.kb, GeminiLLM())
    return state.graph


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs", status_code=307)


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, request: Request, principal: Principal = Depends(require_principal)):
    question = body.question.strip()
    try:
        result = run_agent(get_graph(request), principal, question)
    except Exception:
        audit.log_call(team=principal.team, key_id=principal.key_id, tool="ask",
                       query=question, outcome="error")
        raise HTTPException(status_code=503, detail="The assistant is temporarily unavailable.")
    audit.log_call(team=principal.team, key_id=principal.key_id, tool="ask", query=question,
                   outcome="answered" if result["answered"] else "not_found",
                   result_count=len(result["citations"]))
    if not result["answered"]:
        return AskResponse(answer=NOT_FOUND_MESSAGE, citations=[], answered=False)
    return AskResponse(**{k: result[k] for k in ("answer", "citations", "answered")})
