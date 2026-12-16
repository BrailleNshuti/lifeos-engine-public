"""Which logged mocks count: one rule for readiness, the Cockpit history and the grade forecast, so they never disagree.

A mock counts when it is a complete paper (multiple choice plus a written or SQL part), was timed and finished on time.
Mini quizzes, multiple-choice-only practice and `forge mock` quiz sheets never count. Mocks from a question pool
(`assumed`: there is no official past paper) do count, because they are the only signal for those exams; callers label
them indicative. Rows logged before the paper format was corrected carry no `mode` field: they count only when their
parts show a written or SQL section; earlier multiple-choice-only pool sheets are reported by `legacy_skipped`, not hidden.
A partial mock (a course still being taught: questions only from the lessons served so far, `coverage` on the row) never moves
readiness or the whole-course forecast; it counts apart (`counts_partial`) and is always shown with what it covers."""
import json
from pathlib import Path

from . import restart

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
    hit = restart.read(home)  # mocks before a restart stay in the file but no longer count
    return [row for row in rows if restart.keep_mock(hit, row)]


def _has_written_part(row):
    parts = row.get("parts") or {}
    return any(isinstance(parts.get(p), list) and len(parts[p]) == 2 and parts[p][1] > 0 for p in SECTIONS)


def _complete(row):
    if "mode" in row:  # current format: `full` is set only for a complete paper
        return bool(row.get("full"))
    return bool(row.get("full")) and _has_written_part(row)


def partial(row):
    """True when the row covers only part of a course (`coverage`: covered < total lessons)."""
    cov = row.get("coverage")
    return (isinstance(cov, dict) and isinstance(cov.get("covered"), int) and isinstance(cov.get("total"), int)
            and cov["covered"] < cov["total"])


def _timed(row):
    n = row.get("n")
    return (isinstance(n, (int, float)) and n > 0 and isinstance(row.get("right"), (int, float)) and bool(row.get("topic"))
            and not row.get("mini") and row.get("elapsed") is not None and not row.get("overtime"))


def counts(row):
    """True when this row moves readiness, history and the forecast for the whole course."""
    return _timed(row) and not partial(row) and _complete(row)


def counts_partial(row):
    """True for a timed, on-time partial mock: shown with its coverage, never mixed into whole-course readiness."""
    return _timed(row) and row.get("mode") == "partial" and partial(row)


def counted_partial(home, topic=None):
    rows = [r for r in read(home) if counts_partial(r) and (topic is None or r["topic"] == topic)]
    return sorted(rows, key=lambda r: str(r.get("date", "")))


def coverage_label(row):
    return f"covers {row['coverage'].get('label') or str(row['coverage']['covered']) + ' lessons'}"


def partial_note(home, topic):
    """`; last partial 85% (covers lessons 1-7 of 14)`, or ''."""
    rows = counted_partial(home, topic)
    return f"; last partial {round(percent(rows[-1]))}% ({coverage_label(rows[-1])})" if rows else ""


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
