import json
import threading
from datetime import datetime, timezone

from app.auth import get_key_store
from app.config import get_settings

_lock = threading.Lock()


def log_call(
    *,
    team: str,
    key_id: str,
    tool: str,
    query: str,
    outcome: str,
    result_count: int = 0,
) -> None:
    """Append one audit record.

    Never writes raw API keys or any returned document text, only the caller's query
    (with any configured key redacted) and the outcome.
    """
    settings = get_settings()
    record = {
        "time": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "key_id": key_id,
        "tool": tool,
        "query": get_key_store().redact(query)[: settings.max_query_chars],
        "outcome": outcome,
        "result_count": result_count,
    }
    path = settings.audit_log_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock, path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
