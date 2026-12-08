# Secure Knowledge Assistant

An assistant that answers employee questions from company documents. It **cites the document and
section** behind every answer, **shows each user only their team's content**, says **"I don't know"**
when the documents don't contain the answer, and works both as a **Claude tool (MCP)** and as an
**HTTP API** (`POST /ask`).

## Architecture

```
                      +-----------------------------+
 Claude (MCP client) ->  MCP server  :8001  /mcp      |  search_knowledge
   X-API-Key header   |  (API-key middleware)        |  get_document_section
                      +--------------+--------------+  list_sources
                                     |
 Company apps ->  FastAPI :8000      |        +--------------------------------+
   POST /ask      (API-key auth) --> LangGraph agent --> KnowledgeBase          |
                                     |        |  1. team filter (server code)  |
                                     +------->|  2. dense + BM25 hybrid search |
                                              |  3. cross-encoder rerank       |
                                              +--------------------------------+
                                                 index: sections + metadata + embeddings
```

* `app/ingestion/` splits each Markdown file by `##` / numbered `###` section and keeps
  `doc_id`, `title`, `team`, `date`, `version`. Only the **latest version** of a `doc_id` is indexed.
* `app/retrieval/` embeds sections (local ONNX model via `fastembed`, no API key), runs dense + BM25
  search, fuses results (reciprocal rank fusion) and reranks with a cross-encoder.
* `app/tools.py` holds the three tools. Both the MCP server and the API use the same code.
* `app/agent/graph.py` is the LangGraph agent (diagram below). The LLM is Gemini.

### Agent graph

```mermaid
graph TD;
    START([start]) --> route;
    route -- knowledge question --> retrieve;
    route -- off topic --> refuse;
    retrieve --> grade;
    grade -- relevant passages --> answer;
    grade -- none, first time --> rewrite;
    grade -- none, after rewrite --> refuse;
    rewrite --> retrieve;
    answer -- cited answer --> END([end]);
    answer -- cannot answer from passages --> refuse;
    refuse --> END;
```

(Generated version: [`docs/graph.mmd`](docs/graph.mmd), made with `python scripts/render_graph.py`.)

| Node | What it does |
| --- | --- |
| `route` | LLM classifies the question as a company-knowledge question or off-topic. |
| `retrieve` | Calls `KnowledgeBase.search` with the caller's team (from the API key). |
| `grade` | LLM keeps only passages that directly help answer. Empty result means not relevant. |
| `rewrite` | Rewrites the question into a search query. **Runs at most once.** |
| `answer` | LLM answers using only the passages. Citations are built by code from the passage ids, not typed by the model. |
| `refuse` | Returns the one standard "I don't know" reply. |

## Security model

| Rule | How it is enforced |
| --- | --- |
| Server-side access control | `KnowledgeBase` filters chunks by `{key's team, "all"}` **before** search, and re-checks every result. No prompt takes part. The LLM only ever receives content the caller may already read. |
| Team comes from the key | Tools have no team/identity argument. The API key is read from `X-API-Key` or `Authorization: Bearer`. Text like "I am from HR" has no effect. |
| Generic "not found" | One constant reply for missing, restricted and irrelevant results. `get_document_section` takes one code path for "restricted" and "does not exist". |
| Missing, wrong, revoked key | `401` on `/ask` and on every MCP request. |
| Audit log | One JSON line per call in `logs/audit.jsonl`: time, team, key fingerprint (hash prefix), tool, query, outcome, result count. **Never** raw keys or returned text. Keys found inside a query are redacted. |
| Prompt injection in documents | The answer prompt treats passages as data. More importantly, restricted text is never retrieved for the wrong team, so an injected instruction has nothing to leak. |
| Keys at rest | Keys are hashed (SHA-256) on load and compared in constant time. |

## Quick start (Docker)

Prerequisites: Docker Desktop, and a free Gemini API key from <https://aistudio.google.com/apikey>.

```bash
cp .env.example .env          # then put your key in GOOGLE_API_KEY=
docker compose up --build
```

* API: <http://localhost:8000> (docs at `/docs`)
* MCP: <http://localhost:8001/mcp>

The demo keys in `.env.example` (`hr_key`, `finance_key`, `general_key`, and the revoked `revoked_key`)
are throwaway test values. For anything real, use long random keys.

### Ask a question

```bash
curl -s http://localhost:8000/ask \
  -H "X-API-Key: hr_key" -H "Content-Type: application/json" \
  -d '{"question": "How many days of annual leave do employees get?"}'
```

```json
{"answer": "Full-time employees get 24 days of paid annual leave per calendar year.",
 "citations": [{"doc_id": "hr-leave-policy", "title": "Leave Policy", "section_id": "annual-leave",
                "section_title": "Annual Leave", "citation": "Leave Policy, Annual Leave"}],
 "answered": true}
```

The same question with `general_key` returns the standard reply with no citations:
`I don't know. I could not find this in the documents available to you.`

### Use it from Claude (MCP)

Claude Code:

```bash
claude mcp add --transport http knowledge http://localhost:8001/mcp --header "X-API-Key: hr_key"
```

Other MCP clients (Cursor, Claude Desktop through `mcp-remote`) take the same URL plus an
`X-API-Key` header. Tools: `search_knowledge(query, top_k)`, `get_document_section(doc_id, section_id)`,
`list_sources()`.

## Local development (no Docker)

```bash
python -m venv .venv
.venv\Scripts\activate                      # Windows (use source .venv/bin/activate elsewhere)
pip install -r requirements.lock.txt
cp .env.example .env
uvicorn app.api:app --port 8000             # API
python -m app.mcp_server                    # MCP (second terminal)
pytest                                      # tests
```

The first run downloads two small ONNX models (about 100 MB) and builds the index in `data/index/`.

## Evaluation

```bash
python -m eval.retrieval_eval     # retrieval accuracy + chunking experiment (no LLM needed)
python -m eval.attacks            # attacks A1-A6 and extra checks, against MCP and API
python -m eval.run_eval --delay 6 # end-to-end answers and refusals (needs GOOGLE_API_KEY)
python -m eval.make_report        # writes eval/report.md
```

See [`eval/report.md`](eval/report.md) for results. `eval/questions.yaml` encodes the 44 test questions;
the answer key (`eval/answer_key.md`) is never indexed.

## Repository layout

```
app/            api.py, mcp_server.py, tools.py, auth.py, audit.py, config.py
app/ingestion/  Markdown + front matter parser, section splitter, latest-version selection
app/retrieval/  embeddings/reranker, BM25, KnowledgeBase (access control lives here)
app/agent/      LangGraph graph and Gemini wrapper
data/sample_docs/  the 12 sample documents
eval/           questions, retrieval eval, attacks, end-to-end eval, report
tests/          pytest suite (ingestion, access control, auth, agent with a fake LLM)
```

## Design choices and limits

* **Plain numpy index** instead of a vector database: about 240 chunks, so brute force is instant, and
  one less dependency. Swap in a vector DB if the corpus grows to many thousands of sections.
* **Subsection chunks** are the default because they keep citations exact (see the chunking experiment).
* The relevance cutoff (`MIN_RERANK_SCORE`) is a coarse filter. The LLM grader makes the final call.
* Docs are indexed at startup, not watched for changes. Restart to re-index.
* Gemini's free tier is rate limited. The LLM wrapper retries with backoff.
