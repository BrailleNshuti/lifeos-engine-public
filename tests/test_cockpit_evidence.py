"""The learning cockpit shows truth and coverage health, not model confidence."""
from pathlib import Path


PAGE = (Path(__file__).resolve().parents[1] / "lifeos" / "cockpit_page.py").read_text(encoding="utf-8")


def test_learning_view_surfaces_source_integrity_and_concept_coverage():
    assert "Source integrity" in PAGE
    assert "Concept coverage" in PAGE
    assert "audit.status === 'blocked'" in PAGE
    assert "audit.curricula" in PAGE

