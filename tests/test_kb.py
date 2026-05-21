from pathlib import Path

from startup_validator.kb import load_knowledge_base, retrieve_for_agent


def test_load_kb():
    root = Path(__file__).resolve().parents[1] / "knowledge"
    chunks = load_knowledge_base(root)
    assert len(chunks) >= 6
    assert any("yc" in c.tags for c in chunks)


def test_retrieve_tags():
    root = Path(__file__).resolve().parents[1] / "knowledge"
    chunks = load_knowledge_base(root)
    got = retrieve_for_agent(chunks, ["yc", "paul_graham"], idea="founders want retention")
    assert len(got) >= 1
    assert any("yc" in c.tags for c in got)
