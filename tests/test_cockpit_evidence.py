"""The learning cockpit shows truth and coverage health, not model confidence."""
from pathlib import Path


PAGE = (Path(__file__).resolve().parents[1] / "lifeos" / "cockpit_page.py").read_text(encoding="utf-8")


def test_learning_view_surfaces_source_integrity_and_concept_coverage():
    assert "Source integrity" in PAGE
    assert "Concept coverage" in PAGE
    assert "audit.status === 'blocked'" in PAGE
    assert "audit.curricula" in PAGE



def test_blocked_curriculum_steps_are_disabled_and_refresh_reports_missing_sources():
    assert "step.status === 'blocked' ? 'disabled'" in PAGE
    assert "Source unavailable" in PAGE
    assert "result.missing_sources" in PAGE
    assert "firstAvailableCurriculumSource(curriculum,sources)" in PAGE


def test_first_available_curriculum_source_never_falls_back_to_unrelated_note():
    import json
    import re
    import shutil
    import subprocess
    import pytest

    if not shutil.which("node"):
        pytest.skip("node not installed")
    helper = re.search(r"function firstAvailableCurriculumSource\(.*?\n}\n", PAGE, re.S).group(0)
    script = helper + """
const sources=[{path:'other'},{path:'available'}];
const blocked={source_path:'',source_available:false};
const available={source_path:'available',source_available:true};
console.log(JSON.stringify([firstAvailableCurriculumSource({steps:[blocked,available]},sources),
  firstAvailableCurriculumSource({steps:[blocked]},sources) ?? null,
  firstAvailableCurriculumSource(null,sources)]));
"""
    result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == [{"path": "available"}, None, {"path": "other"}]
