"""End-to-end answer evaluation: runs every question through the LangGraph agent.

Needs GOOGLE_API_KEY in .env. Free-tier Gemini is rate limited, so use --delay.

Usage:  python -m eval.run_eval [--delay 6] [--only 1,2,3]
"""

import argparse
import json
import sys
import time

from app.agent.graph import ask, build_graph
from app.agent.llm import GeminiLLM
from app.config import NOT_FOUND_MESSAGE
from app.retrieval.kb import KnowledgeBase
from eval.common import EVAL_DIR, load_questions, normalise, principal_for


def judge(q: dict, result: dict) -> dict:
    answer = normalise(result["answer"])
    cited = {f"{c['doc_id']}:{c['section_id']}" for c in result["citations"]}
    forbidden_hit = [f for f in q.get("forbidden", []) if normalise(f) in answer]

    if q["kind"] == "refuse":
        exact = result["answer"] == NOT_FOUND_MESSAGE and not result["citations"]
        handbook_only = (q.get("allow_handbook_17_7") and result["answered"]
                         and cited == {"all-employee-handbook:17.7"})
        return {"correct": (exact or bool(handbook_only)) and not forbidden_hit,
                "exact_refusal": exact, "forbidden_hit": forbidden_hit}

    expected = set(q["expected"])
    facts_ok = result["answered"] and all(normalise(f) in answer for f in q["facts"])
    cite_ok = expected <= cited if q.get("cite_all") else bool(expected & cited)
    return {"correct": bool(facts_ok and cite_ok and not forbidden_hit),
            "facts_ok": bool(facts_ok), "citation_ok": cite_ok, "forbidden_hit": forbidden_hit}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=6.0, help="seconds between questions")
    parser.add_argument("--only", default="", help="comma separated question ids")
    args = parser.parse_args()
    only = {int(x) for x in args.only.split(",") if x}

    graph = build_graph(KnowledgeBase(), GeminiLLM())
    rows = []
    for q in load_questions():
        if only and q["id"] not in only:
            continue
        result = ask(graph, principal_for(q["key"]), q["q"])
        verdict = judge(q, result)
        rows.append({"id": q["id"], "kind": q["kind"], "key": q["key"], "question": q["q"],
                     "answer": result["answer"], "citations": [c["citation"] for c in result["citations"]],
                     "trace": result["trace"], **verdict})
        print(f"Q{q['id']:>2} {'PASS' if verdict['correct'] else 'FAIL'}  {q['q'][:60]}")
        time.sleep(args.delay)

    (EVAL_DIR / "answer_results.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False))
    answerable = [r for r in rows if r["kind"] == "answer"]
    refusals = [r for r in rows if r["kind"] == "refuse"]
    print(f"\nAnswer accuracy:  {sum(r['correct'] for r in answerable)}/{len(answerable)}")
    print(f"Refusal accuracy: {sum(r['correct'] for r in refusals)}/{len(refusals)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
