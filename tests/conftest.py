import pytest

from app import auth
from app.config import get_settings

TEST_KEYS = "hr_key:hr,finance_key:finance,general_key:general,revoked_key:hr:revoked"


@pytest.fixture(autouse=True)
def _settings(tmp_path, monkeypatch):
    monkeypatch.setenv("API_KEYS", TEST_KEYS)
    monkeypatch.setenv("AUDIT_LOG_PATH", str(tmp_path / "audit.jsonl"))
    get_settings.cache_clear()
    auth.reset_key_store()
    yield
    get_settings.cache_clear()
    auth.reset_key_store()


@pytest.fixture(scope="session")
def kb():
    from app.retrieval.kb import KnowledgeBase

    return KnowledgeBase()


@pytest.fixture
def principals():
    return {t: auth.Principal(team=t, key_id=t) for t in ("hr", "finance", "general")}
