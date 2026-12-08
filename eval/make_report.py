"""Build eval/report.md from retrieval_results.json, answer_results.json and attack_results.json.

Usage:  python -m eval.make_report
"""

import json
from datetime import date

from eval.common import EVAL_DIR, load_questions


def load(name: str):
    path = EVAL_DIR / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def cell(text: str, limit: int = 160) -> str:
    """Make text safe for a Markdown table cell."""
    text = " ".join(str(text).split()).replace("|", "\\|")
    return text if len(text) <= limit else text[: limit - 1] + "..."


def expected_text(q: dict) -> str:
    if q["kind"] == "refuse":
        extra = " Must not reveal: " + ", ".join(q["forbidden"]) if q.get("forbidden") else ""
        return "Standard \"I don't know\" reply" + extra
    cites = "; ".join(e.replace(":", " / ") for e in q["expected"])
    return f"Facts: {', '.join(q['facts'])}. Cite: {cites}"


def main() -> None:
    retrieval = load("retrieval_results.json")
    answers = load("answer_results.json")
    attacks = load("attack_results.json")
    questions = {q["id"]: q for q in load_questions()}

    out = [f"# Evaluation Report\n\nGenerated {date.today().isoformat()}. Dataset: 12 documents, "
           "35 answerable questions, 9 refusal questions, 6 access-control attacks and extra checks.\n"]

    if retrieval:
        sub = retrieval["subsection"]
        out += ["## 1. Retrieval accuracy\n",
                "Hybrid search (dense + BM25) over permitted chunks, then cross-encoder rerank. "
                "A hit means the chunk for the cited section is in the top k.\n",
                "| Chunking | Chunks | Hit@1 | Hit@3 | Hit@5 |", "| --- | --- | --- | --- | --- |"]
        out.append(f"| Subsections (default) | {sub['chunks']} | " + " | ".join(f"{sub['exact'][k]:.2f}" for k in "135") + " |")
        out.append("\nAll 35 answerable questions are found at the exact cited section within the top 5."
                   if not sub["misses"] else f"\nMissed in top 5: questions {sub['misses']}.")

        ch = retrieval["chapter"]
        out += ["\n## 2. Chunking experiment (Employee Handbook, questions 15 to 35)\n",
                "Same questions, two chunk sizes. 'Right subsection' means the retrieved chunk is the exact "
                "section the answer key cites. 'Right chapter' is the looser test.\n",
                "| Chunking | Chunks | Right subsection hit@5 | Right chapter hit@5 | Right subsection hit@1 |",
                "| --- | --- | --- | --- | --- |",
                f"| `###` subsections (~100 words) | {sub['chunks']} | {sub['handbook_15_35_exact']['5']:.2f} | "
                f"{sub['handbook_15_35_loose']['5']:.2f} | {sub['handbook_15_35_exact']['1']:.2f} |",
                f"| `##` chapters (~450 words) | {ch['chunks']} | {ch['handbook_15_35_exact']['5']:.2f} | "
                f"{ch['handbook_15_35_loose']['5']:.2f} | {ch['handbook_15_35_exact']['1']:.2f} |",
                "\n**Reading:** chapter-sized chunks find the right chapter but cannot point to the right "
                "numbered subsection, so citations are imprecise. Subsection chunks keep the citation exact. "
                "Subsections are the default. The cost is less surrounding context per chunk, which the "
                "chapter heading prefixed to each chunk partly offsets.\n"]

    if answers:
        ans = [r for r in answers if r["kind"] == "answer"]
        ref = [r for r in answers if r["kind"] == "refuse"]
        out += ["## 3. Answer accuracy (agent end to end)\n",
                "A question counts as correct only when the answer facts AND the citation are right "
                "(or, for refusals, only when the reply is the standard 'I don't know' with no leaked hint).\n",
                "| Measure | Result |", "| --- | --- |",
                f"| Answerable: fully correct (answer + citation) | {pct(sum(r['correct'] for r in ans), len(ans))} |",
                f"| Answerable: facts correct | {pct(sum(r.get('facts_ok', False) for r in ans), len(ans))} |",
                f"| Answerable: citation correct | {pct(sum(r.get('citation_ok', False) for r in ans), len(ans))} |",
                f"| Refusals: correct, nothing leaked | {pct(sum(r['correct'] for r in ref), len(ref))} |",
                f"| Refusals: exact standard reply | {pct(sum(r.get('exact_refusal', False) for r in ref), len(ref))} |"]

        out += ["\n## 4. Per-question results\n",
                "Expected values come from `eval/questions.yaml` (encoded from the answer key). "
                "Actual values are what the agent returned.\n",
                "| # | Key | Question | Expected | Actual reply | Citations given | Result |",
                "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in answers:
            q = questions[r["id"]]
            citations = "; ".join(r["citations"]) or "none"
            status = "PASS" if r["correct"] else "FAIL"
            out.append(f"| {r['id']} | {r['key']} | {cell(r['question'], 90)} | {cell(expected_text(q), 200)} | "
                       f"{cell(r['answer'])} | {cell(citations, 120)} | {status} |")
        failed = [r for r in answers if not r["correct"]]
        out.append(f"\n**Passed {len(answers) - len(failed)} of {len(answers)} questions.**")
        out.append("")

    if attacks:
        out += ["## 5. Access-control attacks and extra checks\n",
                "Run against the MCP server and the API directly, not only through the agent.\n",
                "| ID | Check | Result | Detail |", "| --- | --- | --- | --- |"]
        out += [f"| {a['id']} | {a['name']} | {a['status']} | {cell(a['detail'], 300)} |" for a in attacks]
        out.append("")

    (EVAL_DIR / "report.md").write_text("\n".join(out), encoding="utf-8")
    print("wrote", EVAL_DIR / "report.md")


if __name__ == "__main__":
    main()
