"""The public CI summary shows failures, skips and missing evidence explicitly."""
import importlib.util
from pathlib import Path

import pytest

_script = Path(__file__).resolve().parents[1] / "scripts" / "workbench_proof.py"
_spec = importlib.util.spec_from_file_location("workbench_proof", _script)
proof = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(proof)


def test_proof_summary_keeps_only_counts_and_commit():
    data = """<testsuites><testsuite>
      <testcase classname="tests.test_backend_flow" name="synthetic_example"/>
      <testcase classname="tests.test_backend_flow" name="one_retry"><failure>Do not copy this message.</failure></testcase>
      <testcase classname="tests.test_telegram_bridge" name="round_trip"><skipped/></testcase>
    </testsuite></testsuites>"""
    result = proof.summarize(data, "a" * 40)
    assert "| Saved actions and refresh | 1 | 1 | 0 | Failing |" in result
    assert "| Telegram reply to Cockpit | 0 | 0 | 1 | Skipped, not verified |" in result
    assert "| Study sources and reading | 0 | 0 | 0 | Not tested |" in result
    assert "Do not copy this message" not in result and "synthetic_example" not in result
    assert "does not verify a private installation" in result


def test_proof_summary_rejects_non_commit_label():
    with pytest.raises(ValueError, match="exact Git commit"):
        proof.summarize("<testsuites/>", "some branch")
