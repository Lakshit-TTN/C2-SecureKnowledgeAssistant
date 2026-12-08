from app.config import get_settings
from app.ingestion.loader import load_corpus


def test_only_latest_leave_policy_is_indexed():
    sections, skipped = load_corpus(get_settings().docs_dir)
    leave = [s for s in sections if s.doc_id == "hr-leave-policy"]
    assert leave and all(s.version == "2.0" for s in leave)
    assert [s["version"] for s in skipped] == ["1.0"]


def test_handbook_subsections_keep_numbers_and_metadata():
    sections, _ = load_corpus(get_settings().docs_dir)
    by_id = {(s.doc_id, s.section_id): s for s in sections}
    s = by_id[("all-employee-handbook", "5.3")]
    assert s.section_title == "Working from Another Location"
    assert s.team == "all" and s.date and s.version == "4.0"
    assert "30 days" in s.text or "20 working days" in s.text


def test_chapter_granularity_is_coarser():
    fine, _ = load_corpus(get_settings().docs_dir, "subsection")
    coarse, _ = load_corpus(get_settings().docs_dir, "chapter")
    assert len(coarse) < len(fine)
    assert any(s.section_id == "5" for s in coarse)
