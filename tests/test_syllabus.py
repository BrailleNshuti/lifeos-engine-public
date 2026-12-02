"""Study from GitHub: `lifeos syllabus sync` copies each linked repo's table of contents once; the Cockpit reads it offline.
Made-up data and a fake fetcher: no test touches the network."""
import json
import shutil
import subprocess

import pytest

from lifeos import buildui, cockpit, syllabus

SKILLS = """# Skills

| Skill | Level | Target | Proof | Last practice | Next proof |
|---|---|---|---|---|---|
| SQL | 0 | 4 | none yet | | L1 basic: SELECT. Start: SQLBolt. GitHub: owner-a/sql-course, owner-b/query.book |
| Git | 0 | 3 | none yet | | L1 basic: commit. GitHub: owner-c/git-lessons |
| Odd | 0 | 3 | none yet | | L1: x. GitHub: ../etc/passwd, a/b/c, https://evil.example/x/y, owner-a/sql-course |
"""

README = """# SQL Course

Intro text.

## Table of Contents
## Week 1: SELECT and WHERE
### Lesson 1.1 [Filtering](docs/filter.md)
## Week 2: **Joins**
## License
## Week 1: SELECT and WHERE
"""


def home_with_skills(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "skills.md").write_text(SKILLS, encoding="utf-8")
    return tmp_path


def test_repos_in_keeps_only_owner_slash_name():
    got = syllabus.repos_in("L1. GitHub: ../etc/passwd, a/b/c, https://evil.example/x/y, owner-a/sql-course, bad name/x, ok_1/p.q-r")
    assert got == ["owner-a/sql-course", "ok_1/p.q-r"]


def test_outline_strips_markdown_skips_boilerplate_and_repeats():
    items = syllabus.outline(README)
    assert [i["text"] for i in items] == ["SQL Course", "Week 1: SELECT and WHERE", "Lesson 1.1 Filtering", "Week 2: Joins"]
    assert [i["level"] for i in items] == [1, 2, 3, 2]


def test_outline_falls_back_to_listed_links_and_is_capped():
    text = "# Big list\n" + "".join(f"- [Item {n}](https://x.example/{n}) with a note\n" for n in range(100))
    items = syllabus.outline(text)
    assert items[1]["text"] == "Item 0" and len(items) == syllabus.MAX_ITEMS


def test_outline_text_is_short_and_without_html():
    items = syllabus.outline("# T\n## <img src=x onerror=alert(1)>" + "word " * 60 + "\n")
    assert all(len(i["text"]) <= syllabus.MAX_TEXT and "<" not in i["text"] for i in items)


def test_sync_fetches_only_valid_listed_repos_and_writes_the_cache(tmp_path):
    home = home_with_skills(tmp_path)
    asked = []

    def fake(repo):
        asked.append(repo)
        if repo == "owner-b/query.book":
            raise OSError("offline")
        return README if repo == "owner-a/sql-course" else "# Git lessons\n## Branching\n"

    report = syllabus.sync(home, fetch=fake, today="2026-12-02")
    assert sorted(asked) == ["owner-a/sql-course", "owner-b/query.book", "owner-c/git-lessons"]
    assert report["fetched"] == 2 and report["failed"] == ["owner-b/query.book"]
    cache = json.loads((home / "learning" / "syllabus.json").read_text(encoding="utf-8"))
    assert cache["fetched"] == "2026-12-02" and set(cache["repos"]) == {"owner-a/sql-course", "owner-c/git-lessons"}
    assert cache["repos"]["owner-c/git-lessons"]["outline"][-1]["text"] == "Branching"


def test_a_failed_repo_keeps_its_older_copy(tmp_path):
    home = home_with_skills(tmp_path)
    syllabus.sync(home, fetch=lambda r: "# Old\n## Chapter 1\n", today="2026-12-01")

    def fail(repo):
        raise OSError("down")

    report = syllabus.sync(home, fetch=fail, today="2026-12-02")
    assert report["fetched"] == 0 and len(report["failed"]) == 3
    cache = json.loads((home / "learning" / "syllabus.json").read_text(encoding="utf-8"))
    assert cache["repos"]["owner-c/git-lessons"]["outline"][-1]["text"] == "Chapter 1"
    assert cache["repos"]["owner-c/git-lessons"]["fetched"] == "2026-12-01"


def test_an_oversized_download_is_refused(tmp_path):
    home = home_with_skills(tmp_path)
    report = syllabus.sync(home, fetch=lambda r: "x" * (syllabus.MAX_BYTES + 1), today="2026-12-02")
    assert report["fetched"] == 0 and len(report["failed"]) == 3


def test_for_cockpit_works_without_a_cache_and_links_to_github(tmp_path):
    home = home_with_skills(tmp_path)
    rows = syllabus.for_cockpit(home)
    sql = next(r for r in rows if r["skill"] == "SQL")
    assert [r["repo"] for r in sql["repos"]] == ["owner-a/sql-course", "owner-b/query.book"]
    assert sql["repos"][0]["url"] == "https://github.com/owner-a/sql-course" and sql["repos"][0]["outline"] == []


def test_for_cockpit_adds_the_cached_outline(tmp_path):
    home = home_with_skills(tmp_path)
    syllabus.sync(home, fetch=lambda r: README, today="2026-12-02")
    sql = next(r for r in syllabus.for_cockpit(home) if r["skill"] == "SQL")
    assert sql["repos"][0]["outline"][1]["text"] == "Week 1: SELECT and WHERE" and sql["repos"][0]["fetched"] == "2026-12-02"


def test_a_damaged_cache_is_ignored(tmp_path):
    home = home_with_skills(tmp_path)
    (home / "learning").mkdir()
    (home / "learning" / "syllabus.json").write_text("{not json", encoding="utf-8")
    assert next(r for r in syllabus.for_cockpit(home) if r["skill"] == "Git")["repos"][0]["outline"] == []


def test_cockpit_data_carries_the_syllabus(tmp_path):
    home = home_with_skills(tmp_path)
    assert "syllabus" in cockpit.build_cockpit_data(home)


def test_the_command_reports_and_never_prints_a_traceback(tmp_path, capsys, monkeypatch):
    from lifeos import cli
    home = home_with_skills(tmp_path)
    monkeypatch.setattr(syllabus, "fetch_readme", lambda repo: README)
    assert cli.main(["--home", str(home), "syllabus", "sync"]) == 0
    assert "fetched 3" in capsys.readouterr().out
    assert cli.main(["--home", str(home), "syllabus", "show", "SQL"]) == 0
    assert "Week 1: SELECT and WHERE" in capsys.readouterr().out


# ---------------------------------------------------------------- the Knowledge Map

node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');"


def run(data):
    js = ESC + f"const DATA={json.dumps(data)};const state={{}};" + buildui.BUILD_JS + "process.stdout.write(sylFold('SQL'));"
    p = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


@node
def test_the_fold_lists_repos_and_escapes_every_text():
    row = {"skill": "SQL", "repos": [{"repo": "a/b", "url": "https://github.com/a/b", "fetched": "2026-12-02",
                                       "outline": [{"level": 2, "text": "<img src=x onerror=alert(1)>"}]}]}
    html = run({"syllabus": [row]})
    assert "Study from GitHub" in html and 'href="https://github.com/a/b"' in html and "rel=\"noopener noreferrer\"" in html
    assert "<img" not in html and "&lt;img" in html


@node
def test_the_fold_refuses_a_link_that_is_not_github_and_explains_an_empty_cache():
    row = {"skill": "SQL", "repos": [{"repo": "a/b", "url": "javascript:alert(1)", "fetched": "", "outline": []}]}
    html = run({"syllabus": [row]})
    assert "javascript:" not in html and "lifeos syllabus sync" in html


@node
def test_a_skill_without_repos_shows_nothing():
    assert run({"syllabus": []}) == ""
