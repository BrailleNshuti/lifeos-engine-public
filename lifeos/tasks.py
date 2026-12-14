"""Task files: one hand-off file per job, created from one sentence."""
import datetime as dt
import re
from pathlib import Path

from .store import atomic_write_bytes, read_bytes_retry

STOP_WORDS = {"the", "a", "an", "to", "of", "and", "for", "in", "on", "my", "with", "at", "by", "from", "into"}

TEMPLATE = """---
id: {id}
goal: {goal}
done_when: TODO (you write this line)
route: {route}
level: {level}
status: inbox
due: {due}
---
## Context (links, not essays)

## Task
{goal}

## Result (written back here)
What was done · evidence (links, tests, sources with dates) · open issues · next step

## Proof

## Ledger: minutes spent __ | saved ~__ | quality __/5
"""


def slugify(text, max_words=4):
    words = [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP_WORDS]
    return "-".join(w[:24] for w in words[:max_words])[:60].strip("-") or "task"


def new_task(home, sentence, today=None, route="Claude Code -> Codex review", level="L2", due=""):
    """Create tasks/T-YYMMDD-slug.md and return its path. Never overwrites an existing file."""
    sentence = sentence.strip()
    if not sentence:
        raise ValueError("The task needs one sentence.")
    if "\n" in sentence or "\r" in sentence:
        raise ValueError("The task must be one line.")
    if level not in ("L0", "L1", "L2", "L3"):
        raise ValueError("Level must be L0, L1, L2 or L3.")
    today = today or dt.date.today()
    base = f"T-{today:%y%m%d}-{slugify(sentence)}"
    folder = Path(home) / "tasks"
    folder.mkdir(exist_ok=True)
    goal = sentence.rstrip(".")
    n = 1
    while True:  # exclusive create: two simultaneous tasks can never claim the same file
        path = folder / (f"{base}.md" if n == 1 else f"{base}-{n}.md")
        try:
            with path.open("x", encoding="utf-8") as handle:
                handle.write(TEMPLATE.format(id=path.stem, goal=goal, route=route, level=level, due=due))
            break
        except FileExistsError:
            n += 1
    return path


def capture_task_path(home, row):
    date = dt.date.fromisoformat(row["date"])
    return Path(home) / "tasks" / f"T-{date:%y%m%d}-capture-{row['id']}.md"


def from_capture(home, row, opened):
    """Caller holds the home lock. The fixed path lets a retry find an already saved task."""
    path = capture_task_path(home, row)
    task_id, goal = path.stem, row["text"]
    if not path.exists():
        if not opened:
            raise ValueError("This idea was already marked done.")
        path.parent.mkdir(exist_ok=True)
        content = TEMPLATE.format(id=task_id, goal=goal, route="Claude Code -> Codex review", level="L2", due="")
        atomic_write_bytes(path, content.encode("utf-8"))
    return path


def read_frontmatter(path):
    text = read_bytes_retry(path).decode("utf-8").replace(chr(13) + chr(10), chr(10))
    match = re.match(r"^---\n(.*?)\n---", text, re.S)
    fields = {}
    if match:
        for line in match.group(1).splitlines():
            if ":" in line and not line.startswith((" ", "\t")):
                key, value = line.split(":", 1)
                fields[key.strip()] = value.split(" #")[0].strip()
    return fields


def list_tasks(home, status=None):
    rows = []
    for path in sorted((Path(home) / "tasks").glob("T-*.md")):
        fields = read_frontmatter(path)
        if status and fields.get("status") != status:
            continue
        rows.append({"id": path.stem, "status": fields.get("status", ""), "due": fields.get("due", ""),
                     "goal": fields.get("goal", "")})
    return rows
