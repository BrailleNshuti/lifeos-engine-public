"""Study from GitHub: copy the table of contents of the repos named in logs/skills.md once, then read it offline.

`lifeos syllabus sync` downloads each listed repo's public README from raw.githubusercontent.com (one GET per repo, no login, nothing
about you is sent) and keeps only a short outline of headings in learning/syllabus.json. The Cockpit page never touches the network:
it reads that file. Clicking a lesson asks the local server for that one markdown file (`read`): only repos listed in logs/skills.md,
only relative .md paths, a copy is kept in learning/repos/ and read from there next time. A repo that fails keeps its older copy."""
import datetime as dt
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_RE = re.compile(r"^[A-Za-z0-9_.-]{1,60}/[A-Za-z0-9_.-]{1,100}$")
MAX_BYTES = 400_000
MAX_ITEMS = 40
MAX_TEXT = 80
MAX_READ = 120_000
MAX_LESSONS = 60
LINK_RE = re.compile(r"(?<!!)\[((?:[^\[\]]|!\[[^\]]*\]\([^)]*\))*)\]\(([^)\s]+)\)")
PATH_RE = re.compile(r"^[A-Za-z0-9_.+()@, -]{1,100}(?:/[A-Za-z0-9_.+()@, -]{1,100}){0,8}$")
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


def lesson_path(target):
    """A safe relative path to a markdown file inside the repo, or None. No scheme, no '..', no hidden names, no query."""
    path = urllib.parse.unquote(str(target or "").strip()).split("#", 1)[0]
    while path.startswith("./"):
        path = path[2:]
    if not path or len(path) > 200 or not PATH_RE.match(path) or not path.lower().endswith((".md", ".markdown")):
        return None
    if any(seg in ("", ".", "..") or seg.startswith(".") for seg in path.split("/")):
        return None
    return path


def outline(markdown):
    """Short list of {level, text}: headings first; if the README has few, the listed links too."""
    items, seen = [], set()

    def add(level, raw, target=None):
        text = _clean(raw)
        key = text.casefold()
        if text and key not in SKIP and key not in seen and len(items) < MAX_ITEMS:
            seen.add(key)
            item = {"level": level, "text": text}
            path = lesson_path(target)
            if path:
                item["path"] = path
            items.append(item)

    for line in markdown.splitlines():
        m = re.match(r"^(#{1,4})\s+(.+)$", line)
        if m:
            link = re.search(r"\[[^\]]*\]\(([^)\s]+)", m.group(2))
            add(len(m.group(1)), m.group(2), link.group(1) if link else None)
    if len(items) < 5:
        for line in markdown.splitlines():
            m = re.match(r"^\s*(?:[-*]|\d+\.)\s+\[([^\]]+)\]\(([^)\s]+)", line)
            if m:
                add(3, m.group(1), m.group(2))
    return items


def lessons(markdown, repo):
    """Markdown files of this repo that the README links to (tables, lists, text), as [{text, path}], first link wins."""
    out, seen = [], set()
    own = f"https://github.com/{repo}/blob/".casefold()
    for raw, target in LINK_RE.findall(markdown):
        if target.casefold().startswith(own):
            target = target[len(own):].split("/", 1)[-1] if "/" in target[len(own):] else ""
        path = lesson_path(target)
        if not path or path in seen or len(out) >= MAX_LESSONS:
            continue
        seen.add(path)
        stem = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        out.append({"text": (_clean(raw) if "![" not in raw else "") or stem, "path": path})
    return out


def fetch_file(repo, path):
    if not REPO_RE.match(repo) or lesson_path(path) != path:
        raise ValueError("bad repo or path")
    url = f"https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path, safe='/')}"
    req = urllib.request.Request(url, headers={"User-Agent": "lifeos-syllabus"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
        return res.read(MAX_BYTES + 1).decode("utf-8", errors="replace")


def fetch_readme(repo):
    for name in ("README.md", "readme.md", "README.markdown"):
        try:
            return fetch_file(repo, name)
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
    raise OSError("no README.md")


def read(home, repo, path, fetch=None):
    """One markdown file from a repo listed in logs/skills.md, from the local copy or downloaded once."""
    listed = {r for _, repos in skill_repos(home) for r in repos}
    if repo not in listed:
        raise ValueError("That repo is not on your skills list.")
    if lesson_path(path) != path:
        raise ValueError("Only relative markdown files can be read.")
    copy = Path(home) / "learning" / "repos" / repo.replace("/", "__") / path.replace("/", "__")
    cached = copy.exists()
    if cached:
        text = copy.read_text(encoding="utf-8", errors="replace")
    else:
        try:
            text = (fetch or fetch_file)(repo, path)
        except (OSError, ValueError):
            raise ValueError("Could not download that file.") from None
        if len(text) > MAX_BYTES:
            raise ValueError("That file is too large to copy.")
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text(text, encoding="utf-8")
    return {"repo": repo, "path": path, "text": text[:MAX_READ], "truncated": len(text) > MAX_READ, "cached": cached,
            "url": f"https://github.com/{repo}/blob/HEAD/{urllib.parse.quote(path, safe='/')}"}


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
            cache["repos"][repo] = {"fetched": today, "outline": outline(text), "lessons": lessons(text, repo)}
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
                          "outline": [i for i in got.get("outline", []) if isinstance(i, dict)][:MAX_ITEMS],
                          "lessons": [i for i in got.get("lessons", []) if isinstance(i, dict) and lesson_path(i.get("path")) == i.get("path")][:MAX_LESSONS]})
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
