from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent

# One constant reply for "missing", "restricted" and "no relevant content",
# so the three cases can never be told apart from the outside.
NOT_FOUND_MESSAGE = "I don't know. I could not find this in the documents available to you."


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    docs_dir: Path = ROOT / "data" / "sample_docs"
    index_dir: Path = ROOT / "data" / "index"
    audit_log_path: Path = ROOT / "logs" / "audit.jsonl"

    # Comma separated "key:team" or "key:team:revoked" entries. Keys are hashed on load.
    api_keys: str = ""

    # Retrieval
    chunk_granularity: str = "subsection"  # "subsection" or "chapter"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    reranker_model: str = "Xenova/ms-marco-MiniLM-L-6-v2"
    candidate_k: int = 20
    top_k: int = 5
    min_rerank_score: float = 1.0

    # LLM (Gemini via langchain-google-genai)
    google_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"

    max_query_chars: int = 500


@lru_cache
def get_settings() -> Settings:
    return Settings()
