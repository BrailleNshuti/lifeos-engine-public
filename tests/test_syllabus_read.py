"""Read a lesson from a listed GitHub repo inside the Cockpit. Made-up data, fake fetcher: no test touches the network."""
import json
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import pytest

from lifeos import buildui, cockpit, syllabus

SKILLS = """| Skill | Level | Target | Proof | Last practice | Next proof |
|---|---|---|---|---|---|
| SQL | 0 | 4 | none | | L1. GitHub: owner-a/sql-course |
"""


@pytest.fixture
def home(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "skills.md").write_text(SKILLS, encoding="utf-8")
    return tmp_path


def test_outline_items_keep_a_safe_relative_markdown_path():
    text = ("# Course\n## [Week 1](lessons/week-1.md#intro)\n## [Site](https://x.example/a.md)\n## [Up](../secret.md)\n"
            "- [Lesson A](./docs/a%20b.md)\n- [Root](/etc/passwd.md)\n- [Image](pic.png)\n- [Dup](docs/a%20b.md)\n- [Plain heading only]\n")
    got = {i["text"]: i.get("path") for i in syllabus.outline(text)}
    assert got["Week 1"] == "lessons/week-1.md" and got["Lesson A"] == "docs/a b.md"
    assert got["Site"] is None and got["Up"] is None and got["Root"] is None and got["Image"] is None


@pytest.mark.parametrize("path", ["../x.md", "/etc/passwd", "a/b.exe", "a//b.md", "x.md?y=1", "a/../b.md", "a b\n.md", "a/" * 80 + "b.md", "", ".git/config", "a/.env.md"])
def test_unsafe_paths_are_refused(home, path):
    with pytest.raises(ValueError):
        syllabus.read(home, "owner-a/sql-course", path, fetch=lambda r, p: "text")


def test_only_listed_repos_can_be_read(home):
    with pytest.raises(ValueError):
        syllabus.read(home, "someone/else", "README.md", fetch=lambda r, p: "text")


def test_read_fetches_once_then_serves_the_copy(home):
    calls = []

    def fake(repo, path):
        calls.append((repo, path))
        return "# Lesson\nSELECT 1;\n"

    first = syllabus.read(home, "owner-a/sql-course", "lessons/week-1.md", fetch=fake)
    assert first["text"] == "# Lesson\nSELECT 1;\n" and first["cached"] is False
    assert first["url"] == "https://github.com/owner-a/sql-course/blob/HEAD/lessons/week-1.md"
    assert (home / "learning" / "repos" / "owner-a__sql-course" / "lessons__week-1.md").exists()

    def boom(repo, path):
        raise AssertionError("must read the copy")

    second = syllabus.read(home, "owner-a/sql-course", "lessons/week-1.md", fetch=boom)
    assert second["text"] == first["text"] and second["cached"] is True and calls == [("owner-a/sql-course", "lessons/week-1.md")]


def test_long_text_is_cut_for_the_screen_and_huge_text_is_refused(home):
    got = syllabus.read(home, "owner-a/sql-course", "README.md", fetch=lambda r, p: "x" * (syllabus.MAX_READ + 5))
    assert len(got["text"]) == syllabus.MAX_READ and got["truncated"] is True
    with pytest.raises(ValueError):
        syllabus.read(home, "owner-a/sql-course", "big.md", fetch=lambda r, p: "x" * (syllabus.MAX_BYTES + 1))


def test_a_download_failure_is_a_plain_error(home):
    def down(repo, path):
        raise OSError("offline")

    with pytest.raises(ValueError, match="Could not download"):
        syllabus.read(home, "owner-a/sql-course", "README.md", fetch=down)


def test_sync_stores_the_path_for_lessons(home):
    syllabus.sync(home, fetch=lambda r: "# C\n## [W1](w1.md)\n", today="2026-12-02")
    item = syllabus.for_cockpit(home)[0]["repos"][0]["outline"][1]
    assert item["path"] == "w1.md"


def test_the_server_route_needs_the_nonce_and_only_reads_listed_repos(home, monkeypatch):
    monkeypatch.setattr(syllabus, "fetch_file", lambda repo, path: "# Hello\n")
    handler = cockpit.make_cockpit_handler(home)
    server = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(body, nonce=True):
        h = {"Content-Type": "application/json"}
        if nonce:
            h["X-LifeOS-Nonce"] = handler.lifeos_write_nonce
        req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}/api/syllabus/read", data=json.dumps(body).encode(), headers=h, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        assert post({"repo": "owner-a/sql-course", "path": "README.md"}, nonce=False)[0] == 403
        status, body = post({"repo": "owner-a/sql-course", "path": "README.md"})
        assert status == 200 and body["text"] == "# Hello\n"
        assert post({"repo": "someone/else", "path": "README.md"})[0] == 400
        assert post({"repo": "owner-a/sql-course", "path": "../x.md"})[0] == 400
    finally:
        server.shutdown()


# ---------------------------------------------------------------- the reader in the Knowledge Map

node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
ESC = "const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;').replace(/'/g,'&#39;');"


def run(js, data=None, state=None):
    pre = ESC + f"const DATA={json.dumps(data or {})};const state={json.dumps(state or {})};const calls=[];const toast=m=>calls.push(m);const render=()=>{{}};"
    p = subprocess.run(["node", "-e", pre + buildui.BUILD_JS + js], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr[:500]
    return p.stdout


@node
def test_lessons_with_a_path_are_buttons_and_others_are_plain_text():
    row = {"skill": "SQL", "repos": [{"repo": "a/b", "url": "https://github.com/a/b", "fetched": "2026-12-02",
                                       "outline": [{"level": 2, "text": "Week 1", "path": "w1.md"}, {"level": 2, "text": "Notes"}]}]}
    html = run("process.stdout.write(sylFold('SQL'))", {"syllabus": [row]})
    assert html.count("sylRead(") == 2 and "Read README" in html and "Week 1</button>" in html and "<li" in html


@node
def test_the_reader_shows_escaped_text_and_a_github_link_only():
    out = run("process.stdout.write(sylReader())", state={"reader": {"repo": "a/b", "path": "w1.md", "text": "<script>x</script>", "url": "https://github.com/a/b/blob/HEAD/w1.md", "truncated": True}})
    assert "<script>" not in out and "&lt;script&gt;" in out and 'href="https://github.com/a/b/blob/HEAD/w1.md"' in out and "cut" in out
    bad = run("process.stdout.write(sylReader())", state={"reader": {"repo": "a/b", "path": "p.md", "text": "t", "url": "javascript:alert(1)"}})
    assert "javascript:" not in bad


@node
def test_no_reader_means_no_markup():
    assert run("process.stdout.write(sylReader())") == ""


# ---------------------------------------------------------------- lessons found anywhere in the README

def test_lessons_come_from_tables_text_and_same_repo_links_only():
    text = ("| 1 | [Intro to ML](1-Introduction/1-intro/README.md) | Concepts |\n"
            "Read [the guide](https://github.com/owner-a/sql-course/blob/main/docs/guide.md#top) first.\n"
            "See [other repo](https://github.com/other/x/blob/main/a.md) and [site](https://x.example/b.md) and ![pic](p.png).\n"
            "- [Intro to ML again](1-Introduction/1-intro/README.md)\n[![badge](b.svg)](docs/badge-target.md)\n")
    got = syllabus.lessons(text, "owner-a/sql-course")
    assert got == [{"text": "Intro to ML", "path": "1-Introduction/1-intro/README.md"},
                   {"text": "the guide", "path": "docs/guide.md"},
                   {"text": "badge-target", "path": "docs/badge-target.md"}]


def test_lessons_are_capped():
    text = "".join(f"- [L{n}](l{n}.md)\n" for n in range(200))
    assert len(syllabus.lessons(text, "a/b")) == syllabus.MAX_LESSONS


def test_sync_keeps_lessons_and_the_cockpit_gets_them(home):
    syllabus.sync(home, fetch=lambda r: "# C\n| [W1](w1.md) |\n| [W2](w2.md) |\n", today="2026-12-02")
    repo = syllabus.for_cockpit(home)[0]["repos"][0]
    assert [l["path"] for l in repo["lessons"]] == ["w1.md", "w2.md"]


@node
def test_lessons_show_as_buttons_under_the_outline():
    row = {"skill": "SQL", "repos": [{"repo": "a/b", "url": "https://github.com/a/b", "fetched": "2026-12-02", "outline": [],
                                       "lessons": [{"text": "W1 <b>", "path": "w1.md"}]}]}
    html = run("process.stdout.write(sylFold('SQL'))", {"syllabus": [row]})
    assert "W1 &lt;b&gt;</button>" in html and "Lessons" in html
