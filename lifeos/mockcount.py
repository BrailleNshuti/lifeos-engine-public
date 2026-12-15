"""Which logged mocks count: one rule for readiness, the Cockpit history and the grade forecast, so they never disagree.

A mock counts when it is a complete paper (multiple choice plus a written or SQL part), was timed and finished on time.
Mini quizzes, multiple-choice-only practice and `forge mock` quiz sheets never count. Mocks from a question pool
(`assumed`: there is no official past paper) do count, because they are the only signal for those exams; callers label
them indicative. Rows logged before the paper format was corrected carry no `mode` field: they count only when their
parts show a written or SQL section; earlier multiple-choice-only pool sheets are reported by `legacy_skipped`, not hidden."""
import json
from pathlib import Path

SECTIONS = ("B SQL", "C written")


def read(home):
    """Every readable row of logs/mocks.jsonl, in logged order; a broken line is skipped, never fatal."""
    path = Path(home) / "logs" / "mocks.jsonl"
    rows = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def _has_written_part(row):
    parts = row.get("parts") or {}
    return any(isinstance(parts.get(p), list) and len(parts[p]) == 2 and parts[p][1] > 0 for p in SECTIONS)


def _complete(row):
    if "mode" in row:  # current format: `full` is set only for a complete paper
        return bool(row.get("full"))
    return bool(row.get("full")) and _has_written_part(row)


def counts(row):
    """True when this row moves readiness, history and the forecast."""
    n = row.get("n")
    return (isinstance(n, (int, float)) and n > 0 and isinstance(row.get("right"), (int, float)) and bool(row.get("topic"))
            and not row.get("mini") and row.get("elapsed") is not None and not row.get("overtime") and _complete(row))


def counted(home, topic=None):
    """Counting rows, oldest first (rows of one day keep their logged order)."""
    rows = [r for r in read(home) if counts(r) and (topic is None or r["topic"] == topic)]
    return sorted(rows, key=lambda r: str(r.get("date", "")))


def percent(row):
    return 100 * row["right"] / row["n"]



def legacy_skipped(home, topic):
    """How many old-format, multiple-choice-only full sheets of a topic do not count (shown to the user, not hidden)."""
    return sum(1 for r in read(home) if r.get("topic") == topic and "mode" not in r and r.get("full")
               and r.get("parts") and not _has_written_part(r))


def skipped_note(home, topic):
    """`; N earlier multiple-choice-only sheets not counted`, or ''."""
    n = legacy_skipped(home, topic)
    return f"; {n} earlier multiple-choice-only sheet{'s' if n != 1 else ''} not counted" if n else ""
