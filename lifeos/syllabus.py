"""Study from GitHub: copy the table of contents of the repos named in logs/skills.md once, then read it offline.

`lifeos syllabus sync` downloads each listed repo's public README from raw.githubusercontent.com (one GET per repo, no login, nothing
about you is sent) and keeps only a short outline of headings in learning/syllabus.json. The Cockpit never touches the network: it
reads that file. A repo that fails keeps its older copy. Repo names must look like owner/name; nothing else is ever fetched."""
import datetime as dt
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,60}/[A-Za-z0-9_.-]{1,100}$")
MAX_BYTES = 400_000
MAX_ITEMS = 40
MAX_TEXT = 80
TIMEOUT = 15
SKIP = {"table of contents", "contents", "toc", "license", "licence", "contributing", "contributors", "acknowledgements",
        "acknowledgments", "star history", "sponsors", "support", "code of conduct", "citation", "credits", "about", "faq"}
CACHE = Path("learning") / "syllabus.json"


def repos_in(text):
    """Valid owner/name repos from the 'GitHub: a/b, c/d' part of a skills.md cell, in order, without repeats."""
    tail = str(text).split("GitHub:", 1)[-1] if "GitHub:" in str(text) else ""
    out = []
    for part in tail.split(","):
        name = part.strip()
        if REPO_RE.match(name) and name not in out:
            out.append(name)
    return out


def skill_repos(home):
    """[(skill, [repos])] from logs/skills.md, only the skills that name repos."""
    path = Path(home) / "logs" / "skills.md"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or cells[0].lower() == "skill" or set(cells[0]) <= {"-"}:
            continue
        repos = repos_in(cells[5])
        if repos:
            rows.append((cells[0], repos))
    return rows


def _clean(text):
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]*>", "", text)
    text = re.sub(r"[*_`]+", "", text).replace("<", "").replace(">", "")
    return re.sub(r"\s+", " ", text).strip(" #:-")[:MAX_TEXT].strip()


def outline(markdown):
    """Short list of {level, text}: headings first; if the README has few, the listed links too."""
    items, seen = [], set()

    def add(level, raw):
        text = _clean(raw)
        key = text.casefold()
        if text and key not in SKIP and key not in seen and len(items) < MAX_ITEMS:
            seen.add(key)
            items.append({"level": level, "text": text})

    for line in markdown.splitlines():
        m = re.match(r"^(#{1,4})\s+(.+)$", line)
        if m:
            add(len(m.group(1)), m.group(2))
    if len(items) < 5:
        for line in markdown.splitlines():
            m = re.match(r"^\s*(?:[-*]|\d+\.)\s+\[([^\]]+)\]\(", line)
            if m:
                add(3, m.group(1))
    return items


def fetch_readme(repo):
    if not REPO_RE.match(repo):
        raise ValueError("bad repo name")
    for name in ("README.md", "readme.md", "README.markdown"):
        req = urllib.request.Request(f"https://raw.githubusercontent.com/{repo}/HEAD/{name}", headers={"User-Agent": "lifeos-syllabus"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
                return res.read(MAX_BYTES + 1).decode("utf-8", errors="replace")
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
    raise OSError("no README.md")


def load(home):
    try:
        data = json.loads((Path(home) / CACHE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"repos": {}}
    return data if isinstance(data, dict) and isinstance(data.get("repos"), dict) else {"repos": {}}


def sync(home, fetch=None, today=None):
    fetch = fetch or fetch_readme
    today = str(today or dt.date.today())
    cache = load(home)
    wanted = []
    for _, repos in skill_repos(home):
        wanted += [r for r in repos if r not in wanted]
    fetched, failed = 0, []
    for repo in wanted:
        try:
            text = fetch(repo)
            if len(text) > MAX_BYTES:
                raise ValueError("README too large")
            cache["repos"][repo] = {"fetched": today, "outline": outline(text)}
            fetched += 1
        except (OSError, ValueError):
            failed.append(repo)
    cache["fetched"] = today
    path = Path(home) / CACHE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    return {"fetched": fetched, "failed": failed}


def for_cockpit(home):
    cache = load(home)["repos"]
    rows = []
    for skill, repos in skill_repos(home):
        items = []
        for repo in repos:
            got = cache.get(repo) if isinstance(cache.get(repo), dict) else {}
            items.append({"repo": repo, "url": f"https://github.com/{repo}", "fetched": str(got.get("fetched") or ""),
                          "outline": [i for i in got.get("outline", []) if isinstance(i, dict)][:MAX_ITEMS]})
        rows.append({"skill": skill, "repos": items})
    return rows


def cmd_syllabus(args):
    home = Path(args.home)
    if args.action == "sync":
        report = sync(home, fetch=fetch_readme)
        print(f"fetched {report['fetched']} repo(s)" + (f"; no README.md or not reachable: {', '.join(report['failed'])}" if report["failed"] else ""))
        return 0 if not report["failed"] else 1
    rows = [r for r in for_cockpit(home) if not args.skill or r["skill"].casefold() == args.skill.casefold()]
    if not rows:
        print("no skill with repos found in logs/skills.md")
        return 1
    for row in rows:
        print(row["skill"])
        for repo in row["repos"]:
            print(f"  {repo['repo']}  {repo['url']}" + ("" if repo["outline"] else "  (run: lifeos syllabus sync)"))
            for item in repo["outline"]:
                print("    " + "  " * (item["level"] - 1) + item["text"])
    return 0
