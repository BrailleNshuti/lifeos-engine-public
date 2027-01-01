"""Publish the reminder queue to a private GitHub branch and checkpoint cloud delivery."""
import argparse
import base64
import json
import os
import re
import subprocess
from pathlib import Path

from . import captures

QUEUE_REF = "refs/heads/telegram-reminders"
QUEUE_FILE = "reminders.json"
LOG_REF = "refs/heads/telegram-logs"


def snapshot(home):
    home = Path(home)
    if (home / "reminders-off").exists():
        return []
    dated = [{"date": row["date"], "text": row["text"]} for row in captures.reminder_rows(home, strict=True)]
    return dated + captures.weekly_reminder_rows(home)


def _run(args, *, cwd=None, payload=None, missing_code=None):
    try:
        result = subprocess.run(args, cwd=cwd, input=payload, text=True, encoding="utf-8",
                                capture_output=True, timeout=30, check=False,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise OSError("Private reminder sync command did not complete.") from error
    if missing_code is not None and result.returncode == missing_code:
        return None
    if result.returncode:
        raise OSError("Private reminder sync command failed.")
    return result.stdout


def github_api_raw(method, path, payload=None):
    """Read/write one validated GitHub API repository path via the existing scoped client."""
    if method not in ("GET", "POST", "PATCH") or not re.fullmatch(r"repos/[\w.-]+/[\w.-]+(?:/[\w./-]+)?", path):
        raise ValueError("Invalid private synchronization API request.")
    args = ["gh", "api", path, "--method", method]
    if payload is not None:
        args += ["--input", "-"]
    return _run(args, payload=json.dumps(payload) if payload is not None else None)


def active():
    return os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_WORKFLOW") == "telegram-hourly"


def read_queue(home):
    """Read the published queue. If an installed queue cannot be reached, fail closed."""
    git = ["git"]
    if _run(git + ["ls-remote", "--exit-code", "origin", QUEUE_REF], cwd=home, missing_code=2) is None:
        return None
    _run(git + ["fetch", "--no-tags", "origin", QUEUE_REF], cwd=home)
    raw = _run(git + ["show", "FETCH_HEAD:" + QUEUE_FILE], cwd=home)
    rows = json.loads(raw)
    if not isinstance(rows, list) or any(
        not isinstance(row, dict) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", str(row.get("date")))
        or not isinstance(row.get("text"), str) or not 1 <= len(row["text"]) <= captures.MAX_LEN
        for row in rows
    ):
        raise ValueError("Invalid private Telegram reminder queue.")
    for row in rows:
        if "repeat_weekly" in row or "not_before" in row:
            captures.weekly_reminder_row(row)
    return rows


def checkpoint(home, path):
    git = ["git"]
    if _run(git + ["symbolic-ref", "HEAD"], cwd=home).strip() != LOG_REF:
        raise OSError("Reminder delivery requires the Telegram logs checkout.")
    file = path.relative_to(home).as_posix()
    _run(git + ["add", "--", file], cwd=home)
    _run(git + ["commit", "--only", "-m", "Record Telegram reminder delivery", "--", file], cwd=home)
    _run(git + ["push", "origin", f"HEAD:{LOG_REF}"], cwd=home)


def _api(path, payload=None):
    args = ["gh", "api", path]
    if payload is not None:
        args += ["--method", "PUT", "--input", "-"]
    return json.loads(_run(args, payload=json.dumps(payload) if payload is not None else None))


def publish(home, repo):
    """Upload only the reminder queue. The branch must be created in the private data repository."""
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Provide the private GitHub repository as OWNER/REPO.")
    root = f"repos/{repo}"
    if _api(root).get("private") is not True:
        raise ValueError("Reminder sync requires a private GitHub repository.")
    branch = QUEUE_REF.rsplit("/", 1)[-1]
    existing = _api(f"{root}/contents/{QUEUE_FILE}?ref={branch}")
    raw = json.dumps(snapshot(home), ensure_ascii=False).encode("utf-8")
    if json.loads(base64.b64decode(existing["content"])) == json.loads(raw):
        return False
    _api(f"{root}/contents/{QUEUE_FILE}", {
        "message": "Sync private Telegram reminder queue", "branch": branch, "sha": existing["sha"],
        "content": base64.b64encode(raw).decode("ascii"),
    })
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", required=True, type=Path)
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    if not (args.home / "now.md").is_file():
        parser.exit(2, "Private reminder sync could not find the LifeOS home.\n")
    try:
        changed = publish(args.home, args.repo)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Private reminder sync failed ({type(error).__name__}).\n")
    print("Private reminder queue updated." if changed else "Private reminder queue is current.")


if __name__ == "__main__":
    main()
