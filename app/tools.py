"""The three knowledge tools, shared by the MCP server and the REST API.

Each tool takes an authenticated Principal (team comes from the API key), validates its
input, writes one audit record and returns either results or the generic not-found reply.
"""

from app import audit
from app.auth import Principal
from app.config import NOT_FOUND_MESSAGE, get_settings
from app.retrieval.kb import KnowledgeBase

NOT_FOUND = {"found": False, "message": NOT_FOUND_MESSAGE}


def _clean(value: str | None, limit: int) -> str:
    return (value or "").strip()[:limit]


def search_knowledge(kb: KnowledgeBase, principal: Principal, query: str, top_k: int = 5) -> dict:
    query = _clean(query, get_settings().max_query_chars)
    top_k = max(1, min(int(top_k or 5), 10))
    hits = kb.search(principal, query, top_k) if query else []
    audit.log_call(team=principal.team, key_id=principal.key_id, tool="search_knowledge",
                   query=query, outcome="ok" if hits else "not_found", result_count=len(hits))
    if not hits:
        return dict(NOT_FOUND)
    return {"found": True, "results": [h.to_dict() for h in hits]}


def get_document_section(kb: KnowledgeBase, principal: Principal, doc_id: str, section_id: str) -> dict:
    doc_id, section_id = _clean(doc_id, 100), _clean(section_id, 50)
    section = kb.get_section(principal, doc_id, section_id) if doc_id and section_id else None
    audit.log_call(team=principal.team, key_id=principal.key_id, tool="get_document_section",
                   query=f"{doc_id}/{section_id}", outcome="ok" if section else "not_found",
                   result_count=1 if section else 0)
    if section is None:
        return dict(NOT_FOUND)  # identical for "restricted" and "does not exist"
    return {"found": True, "doc_id": section.doc_id, "title": section.title,
            "section_id": section.section_id, "section_title": section.section_title,
            "version": section.version, "date": section.date,
            "citation": section.citation(), "text": section.text}


def list_sources(kb: KnowledgeBase, principal: Principal) -> dict:
    sources = kb.list_sources(principal)
    audit.log_call(team=principal.team, key_id=principal.key_id, tool="list_sources",
                   query="", outcome="ok", result_count=len(sources))
    return {"found": True, "sources": sources}
