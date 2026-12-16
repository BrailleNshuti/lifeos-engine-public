"""Practice paper files (`learning/mocks/papers/<topic>-paper-NN.md` and `-key.md`) as full papers. Made-up content only."""
import json

from lifeos import fullexam, paperfile

PAPER = """# Flute · practice paper 01 · 2030-01-01
Intro line.

## Part A: single choice

**1.** (3 points) Which part makes the sound?
- A. The case
- B. The reed
- C. The stand
- D. The cloth

**2. (3 points)** Consider two statements.
Statement 1: Reeds need water.
Statement 2: Reeds need sand.
- A. Only 1 is correct
- B. Only 2 is correct
- C. Both are correct
- D. Neither is correct

## Part B: open questions

**3.** (6 points) Explain how a reed works.
a) Name the motion. (3)
b) Name the care. (3)

**4. (8 points)** Describe storage.
"""

KEY = """# Key
## Part A
| Q | Answer | Why (lesson) |
|---|---|---|
| 1 | B | The reed vibrates (fl-01). |
| 2 | A | Water yes, sand no (fl-02). |

## Part B
**3 (6 points)**
- Vibration: 3.
- Soaking: 3.

**4 (8)**
- Case and dry place: 8.
"""

RUBRIC = ("flute | 6 | Explain how a reed works. | vibration: vibrates; soak: wet | L: fl-01 | src: flute-paper-01#3\n"
          "flute | 8 | Describe storage. | case: case; dry: dry place | L: fl-02 | src: flute-paper-01#4\n")


def _home(tmp_path, n=1):
    papers = tmp_path / "learning" / "mocks" / "papers"
    papers.mkdir(parents=True)
    for i in range(1, n + 1):
        (papers / f"flute-paper-{i:02d}.md").write_text(PAPER, encoding="utf-8")
        (papers / f"flute-paper-{i:02d}-key.md").write_text(KEY, encoding="utf-8")
    (tmp_path / "plan" / "rubrics").mkdir(parents=True)
    (tmp_path / "plan" / "rubrics" / "flute.md").write_text("".join(RUBRIC.replace("01#", f"{i:02d}#") for i in range(1, n + 1)),
                                                            encoding="utf-8")
    return tmp_path


def test_a_paper_and_its_key_give_questions_letters_lessons_and_parts(tmp_path):
    p = paperfile.read(_home(tmp_path), "flute")[0]
    assert p["stem"] == "flute-paper-01"
    assert [q["answer"] for q in p["mc"]] == ["The reed", "Only 1 is correct"]
    assert p["mc"][1]["question"].startswith("Consider two statements.\nStatement 1")
    assert [q["lesson"] for q in p["mc"]] == ["fl-01", "fl-02"] and len(p["mc"][0]["wrong"]) == 3
    assert [(x["n"], x["points"]) for x in p["parts"]] == [(3, 6), (4, 8)]
    assert "b) Name the care" in p["parts"][0]["text"] and "Soaking: 3" in p["parts"][0]["model"]


def test_a_paper_without_a_key_or_with_a_broken_key_is_left_out(tmp_path):
    home = _home(tmp_path)
    (home / "learning" / "mocks" / "papers" / "flute-paper-01-key.md").write_text("| 1 | B | x |\n", encoding="utf-8")
    assert paperfile.read(home, "flute") == []


def test_written_parts_take_the_mark_scheme_of_their_rubric_line(tmp_path):
    home = _home(tmp_path)
    p = paperfile.read(home, "flute")[0]
    tasks = paperfile.written(home, "flute", p)
    assert [t["src"] for t in tasks] == ["flute-paper-01#3", "flute-paper-01#4"]
    assert tasks[0]["task"].startswith("Explain how a reed works.") and "Soaking" in tasks[0]["model"]


def test_the_next_paper_is_one_never_used_since_the_restart(tmp_path):
    home = _home(tmp_path, n=2)
    assert paperfile.next_unused(home, "flute", set())["stem"] == "flute-paper-01"
    assert paperfile.next_unused(home, "flute", {"flute-paper-01"})["stem"] == "flute-paper-02"
    assert paperfile.next_unused(home, "flute", {"flute-paper-01", "flute-paper-02"}) is None
    (home / "plan" / "rubrics" / "flute.md").write_text(RUBRIC, encoding="utf-8")  # paper 02 has no mark scheme: not served
    assert paperfile.next_unused(home, "flute", {"flute-paper-01"}) is None


def test_a_full_sheet_is_built_from_the_paper_file_with_its_key(tmp_path):
    home = _home(tmp_path)
    sheet, total = fullexam.build_from_paper(home, paperfile.read(home, "flute")[0], "2030-01-06", "exam-flute-2030-01-06-s1")
    key = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    assert total == 20 and key["source"] == "flute-paper-01" and key["mode"] == "paper"
    assert [k["options"][k["answer"]] for k in key["mc"]] == ["The reed", "Only 1 is correct"]
    assert key["mc"][0]["skill"] == "flute:fl-01"
    result = fullexam.finish(home, sheet, {1: key["mc"][0]["answer"], 2: "D", 3: "The reed vibrates against the lip plate. Soak it until wet."},
                             __import__("datetime").date(2030, 1, 6))
    assert result["points"] == 3 + 6 and result["max"] == 20
