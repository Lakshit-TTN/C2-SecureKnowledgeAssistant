"""Render the LangGraph structure to docs/graph.mmd (Mermaid) for the README.

Usage:  python scripts/render_graph.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.agent.graph import build_graph  # noqa: E402

mermaid = build_graph(kb=None, llm=None).get_graph().draw_mermaid()
(ROOT / "docs" / "graph.mmd").write_text(mermaid, encoding="utf-8")
print(mermaid)
