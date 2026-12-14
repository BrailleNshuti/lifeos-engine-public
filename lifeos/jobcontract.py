"""Plan and review one deliverable without reading files or calling a model."""
import hashlib
import json
import re

from .ask import check_text

IDENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}")


def _line(value, label, limit):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
        raise ValueError(f"{label} needs 1–{limit} characters.")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError(f"{label} must be a single line.")
    check_text(value, label, "Nothing was saved or sent.")
    return value.strip()


def _id(value, label):
    value = _line(value, label, 64)
    if not IDENT.fullmatch(value):
        raise ValueError(f"{label} needs a simple label.")
    return value


def _path(value):
    path = _line(value, "artifact reference", 240)
    parts = path.split("/")
    if any(not PART.fullmatch(p) or p.endswith(".") for p in parts):
        raise ValueError("Artifact references must use relative paths without hidden or special segments.")
    return path


def _keys(value, keys, label):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{label} must contain exactly: " + ", ".join(keys))


def _list(value, lo, hi, label):
    if not isinstance(value, list) or not lo <= len(value) <= hi:
        raise ValueError(f"{label} needs {lo}–{hi} entries.")
    return value


def _contract(spec):
    _keys(spec, ("task", "spec", "writer", "context", "output", "acceptance"), "Contract")
    task = _id(spec["task"], "Task ID")
    if not task.startswith("T-"):
        raise ValueError("Expected a LifeOS task ID beginning with T-.")
    paths = [_path(p) for p in _list(spec["context"], 0, 12, "Context")]
    criteria = [_line(c, "Acceptance criterion", 400)
                for c in _list(spec["acceptance"], 1, 8, "Acceptance criteria")]
    if len(set(map(str.casefold, paths))) != len(paths) or len(set(map(str.casefold, criteria))) != len(criteria):
        raise ValueError("Context paths and criteria must not have duplicates.")
    return dict(task=task, spec=_line(spec["spec"], "Job specification", 1600),
                writer=_id(spec["writer"], "Writer"), context=paths,
                output=_path(spec["output"]), acceptance=criteria)


def _review(review, contract, digest):
    _keys(review, ("contract_sha256", "reviewer", "rows"), "Review")
    if review["contract_sha256"] != digest:
        raise ValueError("This review is not for the current contract revision.")
    reviewer = _id(review["reviewer"], "Reviewer")
    if reviewer.casefold() == contract["writer"].casefold():
        raise ValueError("The reviewer label must differ from the writer label.")
    count = len(contract["acceptance"])
    rows = {}
    for row in _list(review["rows"], 0, count, "Review rows"):
        _keys(row, ("criterion", "outcome", "kind", "evidence"), "Review row")
        n, outcome, kind = row["criterion"], row["outcome"], row["kind"]
        if type(n) is not int or not 1 <= n <= count or n in rows:
            raise ValueError("A review criterion must be a unique one-based index.")
        if not ((outcome == "pass" and kind == "test")
                or (outcome == "fail" and kind in ("test", "counterexample"))
                or (outcome == "untested" and kind == "limitation")):
            raise ValueError("Report a test for a pass, a test or counterexample for a failure, or a limitation if untested.")
        rows[n] = dict(criterion=n, outcome=outcome, kind=kind,
                       evidence=_line(row["evidence"], "Review evidence", 1200))
    return dict(reviewer=reviewer, rows=[rows[n] for n in sorted(rows)])


def packet(spec, review=None):
    """Return a review-ready packet; reported evidence is not execution or approval."""
    contract = _contract(spec)
    raw = json.dumps(contract, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    result = dict(contract=contract, contract_sha256=digest, status="awaiting_review")
    if review is None:
        return result
    checked = _review(review, contract, digest)
    outcomes = [r["outcome"] for r in checked["rows"]]
    result.update(review=checked, status="review_reports_failure" if "fail" in outcomes else
                  "review_reports_pass" if outcomes.count("pass") == len(contract["acceptance"])
                  else "review_incomplete")
    return result
