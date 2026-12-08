"""Retrieval accuracy and the chunking experiment (no LLM needed).

Usage:  python -m eval.retrieval_eval            -> prints tables, writes eval/retrieval_results.json
"""

import json
import sys

from app.retrieval.kb import KnowledgeBase
from eval.common import EVAL_DIR, chapter_of, load_questions, principal_for

KS = (1, 3, 5)


def evaluate(granularity: str, questions: list[dict]) -> dict:
    kb = KnowledgeBase(granularity=granularity)
    # Measure raw ranking quality: switch the production relevance cutoff off.
    kb.settings = kb.settings.model_copy(update={"min_rerank_score": -1e9})
    rows, answer_scores, refuse_scores = [], [], []
    for q in questions:
        hits = kb.search(principal_for(q["key"]), q["q"], top_k=max(KS))
        top_score = hits[0].score if hits else None
        if q["kind"] == "refuse":
            if top_score is not None:
                refuse_scores.append(top_score)
            continue
        expected = [tuple(e.split(":", 1)) for e in q["expected"]]
        exp_sections = {(d, s) for d, s in expected}
        exp_chapters = {(d, chapter_of(s)) for d, s in expected}

        def rank_of(match) -> int | None:
            for i, h in enumerate(hits):
                if match(h.section):
                    return i + 1
            return None

        # exact: the retrieved chunk IS the cited section; loose: right chapter or section
        exact = rank_of(lambda s: (s.doc_id, s.section_id) in exp_sections)
        loose = rank_of(lambda s: (s.doc_id, s.section_id) in exp_sections
                        or (s.doc_id, chapter_of(s.section_id)) in exp_chapters)
        answer_scores.append(top_score if top_score is not None else -99)
        rows.append({"id": q["id"], "exact_rank": exact, "loose_rank": loose})

    def hit(field: str, k: int, subset=None) -> float:
        rs = [r for r in rows if subset is None or subset(r["id"])]
        return sum(1 for r in rs if r[field] and r[field] <= k) / len(rs) if rs else 0.0

    return {
        "granularity": granularity, "chunks": len(kb.chunks), "n": len(rows),
        "exact": {k: hit("exact_rank", k) for k in KS},
        "loose": {k: hit("loose_rank", k) for k in KS},
        "handbook_15_35_exact": {k: hit("exact_rank", k, lambda i: 15 <= i <= 35) for k in KS},
        "handbook_15_35_loose": {k: hit("loose_rank", k, lambda i: 15 <= i <= 35) for k in KS},
        "misses": [r["id"] for r in rows if not r["exact_rank"] or r["exact_rank"] > 5],
        "min_answer_top_score": min(answer_scores) if answer_scores else None,
        "max_refuse_top_score": max(refuse_scores) if refuse_scores else None,
        "rows": rows,
    }


def main() -> None:
    questions = load_questions()
    results = {g: evaluate(g, questions) for g in ("subsection", "chapter")}
    (EVAL_DIR / "retrieval_results.json").write_text(json.dumps(results, indent=2))
    for g, r in results.items():
        print(f"\n== {g} chunks ({r['chunks']} chunks, {r['n']} answerable questions) ==")
        for label in ("exact", "loose", "handbook_15_35_exact", "handbook_15_35_loose"):
            print(f"  {label:24s}", "  ".join(f"hit@{k}={r[label][k]:.2f}" for k in KS))
        print("  questions not found in top 5 (exact):", r["misses"])
        print("  lowest top score (answerable):", r["min_answer_top_score"],
              "| highest top score (refusal):", r["max_refuse_top_score"])


if __name__ == "__main__":
    sys.exit(main())
