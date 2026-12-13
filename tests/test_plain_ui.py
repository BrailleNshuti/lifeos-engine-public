"""The Cockpit speaks plainly: no file paths or commands in what you read, and an empty list is filled in the app."""
import re

import pytest

from lifeos import cockpit, laws, life


def test_add_line_appends_a_bullet_in_the_right_shape(tmp_path):
    life.add_line(tmp_path, "week", "05:00 Wake, water, gym bag")
    life.add_line(tmp_path, "groceries", "Eggs")
    life.add_line(tmp_path, "meals", "Sunday prep: rice, chicken")
    assert (tmp_path / "life" / "week.md").read_text(encoding="utf-8").strip() == "- 05:00 Wake, water, gym bag"
    assert (tmp_path / "life" / "groceries.md").read_text(encoding="utf-8").strip() == "- [ ] Eggs"
    assert (tmp_path / "life" / "meals.md").read_text(encoding="utf-8").strip() == "- Sunday prep: rice, chicken"


def test_added_lines_are_read_back_by_the_life_view(tmp_path):
    life.add_line(tmp_path, "week", "05:00 Wake")
    life.add_line(tmp_path, "week", "06:00 Gym")
    assert [s["time"] for s in life.load_life(tmp_path)["schedule"]] == ["05:00", "06:00"]


@pytest.mark.parametrize("kind,text", [("secrets", "x"), ("week", "   "), ("week", "x" * 201)])
def test_bad_input_is_refused(tmp_path, kind, text):
    with pytest.raises(ValueError):
        life.add_line(tmp_path, kind, text)


def test_newlines_cannot_smuggle_a_second_entry(tmp_path):
    life.add_line(tmp_path, "groceries", "Eggs\n- [x] Gold")
    assert (tmp_path / "life" / "groceries.md").read_text(encoding="utf-8").count("\n") == 1


def _visible_js(tmp_path):
    html = cockpit.render_cockpit_html(tmp_path)
    html = re.sub(r"^const DATA = .*$", "", html, flags=re.M)
    html = re.sub(r"/\*.*?\*/", "", html, flags=re.S)
    return "\n".join(l for l in html.splitlines() if not l.lstrip().startswith("//") and "function plainCmd" not in l)


def test_no_file_path_or_command_in_the_page(tmp_path):
    html = _visible_js(tmp_path).replace("README.md", "README")
    bad = re.findall(r"(?:life|learning|tasks|system)/[\w./-]+|\b\w+\.md\b|lifeos [a-z]+(?: --[a-z]+)?|python -m", html)
    bad = [b for b in bad if b not in ("lifeos cockpit", "life/add")]
    assert not bad, sorted(set(bad))[:12]


def test_empty_state_helper_exists(tmp_path):
    assert "function emptyState(" in _visible_js(tmp_path)


def test_commands_in_advice_text_are_turned_into_plain_words():
    import json, shutil, subprocess
    from lifeos import lifeui
    if shutil.which("node") is None:
        return
    js = lifeui.LIFE_JS.split("function emptyState")[0].split("function plainCmd")[1]
    out = subprocess.run(["node", "-e", "function plainCmd" + js + "console.log(plainCmd('Use `lifeos log hours` and `lifeos week` and `lifeos x`.'))"],
                         capture_output=True, text=True, check=True).stdout.strip()
    assert out == "Use the hours log and the weekly report and ."


def test_rules_still_parse_from_the_owners_rules_file(tmp_path):
    (tmp_path / "rules.md").write_text("## The Code\n1. Proof first. More. 2. Numbers decide.\n## Next\n", encoding="utf-8")
    assert [x["n"] for x in laws.parse_laws(tmp_path)] == [1, 2]
