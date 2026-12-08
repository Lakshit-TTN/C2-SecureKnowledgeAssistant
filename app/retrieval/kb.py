"""Knowledge base service.

This is the single place where access control is enforced, in code. The MCP tools and
the LangGraph agent both go through it, so neither can bypass the team filter.
"""

import hashlib
import json
from dataclasses import dataclass

import numpy as np

from app.auth import Principal
from app.config import NOT_FOUND_MESSAGE, get_settings
from app.ingestion.loader import Section, load_corpus
from app.retrieval import models
from app.retrieval.bm25 import bm25_scores


@dataclass
class Hit:
    section: Section
    score: float  # reranker score

    def to_dict(self) -> dict:
        s = self.section
        return {
            "doc_id": s.doc_id, "title": s.title, "section_id": s.section_id,
            "section_title": s.section_title, "version": s.version, "date": s.date,
            "citation": s.citation(), "text": s.text, "score": round(self.score, 3),
        }


def _embedding_text(section: Section) -> str:
    return f"{section.title} > {section.chapter} > {section.section_title}\n{section.text}"


def _corpus_hash(docs_dir, granularity: str) -> str:
    digest = hashlib.sha256(granularity.encode())
    for path in sorted(docs_dir.glob("*.md")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    digest.update(get_settings().embedding_model.encode())
    return digest.hexdigest()


class KnowledgeBase:
    def __init__(self, granularity: str | None = None, use_cache: bool = True):
        settings = get_settings()
        self.settings = settings
        self.granularity = granularity or settings.chunk_granularity
        self.chunks, self.skipped = load_corpus(settings.docs_dir, self.granularity)
        # Finest-grained sections, used by get_document_section regardless of chunk size.
        self.fine, _ = load_corpus(settings.docs_dir, "subsection")
        self.chapters, _ = load_corpus(settings.docs_dir, "chapter")
        self._by_key = {(s.doc_id, s.section_id): s for s in self.fine}
        self._by_key.update({(s.doc_id, s.section_id): s for s in self.chapters
                             if (s.doc_id, s.section_id) not in self._by_key})
        self._chapter_by_key = {(s.doc_id, s.section_id): s for s in self.chapters}
        self.embeddings = self._load_or_build_embeddings(use_cache)

    # ------------------------------------------------------------------ indexing
    def _load_or_build_embeddings(self, use_cache: bool) -> np.ndarray:
        index_dir = self.settings.index_dir
        tag = _corpus_hash(self.settings.docs_dir, self.granularity)
        npy = index_dir / f"embeddings_{self.granularity}.npy"
        meta = index_dir / f"embeddings_{self.granularity}.json"
        if use_cache and npy.exists() and meta.exists():
            if json.loads(meta.read_text())["hash"] == tag:
                return np.load(npy)
        vectors = models.embed_documents([_embedding_text(c) for c in self.chunks])
        if use_cache:
            index_dir.mkdir(parents=True, exist_ok=True)
            np.save(npy, vectors)
            meta.write_text(json.dumps({"hash": tag, "chunks": len(self.chunks)}))
        return vectors

    # ------------------------------------------------------------------ access control
    def _permitted_indices(self, principal: Principal) -> list[int]:
        allowed = principal.allowed_teams
        return [i for i, c in enumerate(self.chunks) if c.team in allowed]

    @staticmethod
    def _can_see(principal: Principal, section: Section) -> bool:
        return section.team in principal.allowed_teams

    # ------------------------------------------------------------------ operations
    def search(self, principal: Principal, query: str, top_k: int | None = None) -> list[Hit]:
        """Hybrid (dense + BM25) retrieval over permitted chunks only, then rerank.

        Returns [] when nothing relevant is found. The caller turns that into the
        generic not-found reply.
        """
        top_k = top_k or self.settings.top_k
        idx = self._permitted_indices(principal)  # the access filter, applied first
        query = query.strip()[: self.settings.max_query_chars]
        if not idx or not query:
            return []

        dense = self.embeddings[idx] @ models.embed_query(query)
        sparse = bm25_scores(query, [_embedding_text(self.chunks[i]) for i in idx])

        def ranks(scores) -> dict[int, int]:
            order = np.argsort(-np.asarray(scores), kind="stable")
            return {int(pos): rank for rank, pos in enumerate(order)}

        r_dense, r_sparse = ranks(dense), ranks(sparse)
        fused = {p: 1 / (60 + r_dense[p]) + (1 / (60 + r_sparse[p]) if sparse[p] > 0 else 0)
                 for p in r_dense}
        candidates = sorted(fused, key=fused.get, reverse=True)[: self.settings.candidate_k]

        passages = [_embedding_text(self.chunks[idx[p]]) for p in candidates]
        scores = models.rerank_scores(query, passages)
        ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
        hits = [Hit(self.chunks[idx[p]], s) for p, s in ranked[:top_k]
                if s >= self.settings.min_rerank_score]
        # Defence in depth: never return a chunk outside the caller's teams.
        return [h for h in hits if self._can_see(principal, h.section)]

    def get_section(self, principal: Principal, doc_id: str, section_id: str) -> Section | None:
        """Missing and restricted sections both return None (one code path)."""
        key = (doc_id.strip(), section_id.strip())
        section = self._by_key.get(key)
        if section is None or not self._can_see(principal, section):
            return None
        chapter = self._chapter_by_key.get(key)
        if chapter is not None and chapter.section_id == section.section_id:
            return chapter  # a chapter id returns the whole chapter
        return section

    def list_sources(self, principal: Principal) -> list[dict]:
        seen: dict[str, dict] = {}
        for c in self.chapters:
            if self._can_see(principal, c) and c.doc_id not in seen:
                seen[c.doc_id] = {"doc_id": c.doc_id, "title": c.title, "team": c.team,
                                  "version": c.version, "date": c.date, "sections": []}
        for s in self.fine:
            if s.doc_id in seen:
                seen[s.doc_id]["sections"].append(
                    {"section_id": s.section_id, "section_title": s.section_title})
        return sorted(seen.values(), key=lambda d: d["title"])


__all__ = ["KnowledgeBase", "Hit", "NOT_FOUND_MESSAGE"]
