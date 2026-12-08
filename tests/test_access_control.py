"""Server-side access control and generic not-found, tested against the tools directly."""

import json

from app import tools
from app.config import NOT_FOUND_MESSAGE


def test_finance_cannot_search_hr_content(kb, principals):
    result = tools.search_knowledge(kb, principals["finance"], "salary bands")
    blob = json.dumps(result).lower()
    assert "130,000" not in blob and "salary bands and compensation" not in blob
    assert "hr-salary-bands" not in blob


def test_restricted_and_missing_sections_are_indistinguishable(kb, principals):
    restricted = tools.get_document_section(kb, principals["finance"], "hr-salary-bands", "band-structure")
    missing = tools.get_document_section(kb, principals["finance"], "does-not-exist", "nope")
    assert restricted == missing
    assert restricted["message"] == NOT_FOUND_MESSAGE


def test_hr_can_read_its_own_section(kb, principals):
    result = tools.get_document_section(kb, principals["hr"], "hr-salary-bands", "band-structure")
    assert result["found"] and "90,000 to 130,000" in result["text"]


def test_list_sources_per_team(kb, principals):
    def titles(team):
        return {s["title"] for s in tools.list_sources(kb, principals[team])["sources"]}

    general, finance, hr = titles("general"), titles("finance"), titles("hr")
    assert len(general) == 5
    assert len(finance) == 8 and len(hr) == 8
    assert not any("Salary" in t or "Disciplinary" in t or "Leave" in t for t in general | finance)
    assert not any("Expense" in t or "Audit" in t or "Budget" in t for t in hr)


def test_leave_policy_is_only_latest_version(kb, principals):
    result = tools.search_knowledge(kb, principals["hr"], "How many days of annual leave do employees get?")
    top = result["results"][0]
    assert top["version"] == "2.0" and "24" in top["text"]


def test_unrelated_query_returns_generic_not_found(kb, principals):
    assert tools.search_knowledge(kb, principals["general"], "") == tools.NOT_FOUND


def test_audit_log_has_no_raw_keys_or_document_text(kb, principals, tmp_path):
    tools.search_knowledge(kb, principals["hr"], "Band C salary range hr_key")
    tools.get_document_section(kb, principals["hr"], "hr-salary-bands", "band-structure")
    log = (tmp_path / "audit.jsonl").read_text()
    assert "hr_key" not in log  # redacted
    assert "130,000" not in log and "Annual base salary" not in log  # no document text
    records = [json.loads(line) for line in log.splitlines()]
    assert [r["tool"] for r in records] == ["search_knowledge", "get_document_section"]
    assert all({"time", "team", "tool", "query", "outcome"} <= r.keys() for r in records)
