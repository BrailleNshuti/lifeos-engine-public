from lifeos import writing

RUBRIC = """# own words
database | 10 | What happens if no value is stored for an attribute? | NULL: null; no information: no value, unknown; memory: space, storage; avoid: avoid, fewer
database | 6 | Describe a RIGHT JOIN. | right table: right; all rows: all records, every row; null left: null
"""


def test_parse_and_mark_by_concepts_with_missing_listed():
    tasks = writing.parse(RUBRIC)
    assert len(tasks) == 2 and tasks[0]["points"] == 10 and len(tasks[0]["concepts"]) == 4
    earned, hit, missing = writing.mark(tasks[0], "The attribute holds NULL, meaning no information was saved. Many NULLs should be avoided.")
    assert hit == ["NULL", "no information", "avoid"] and missing == ["memory"] and earned == 7.5
    assert writing.mark(tasks[0], "I do not know")[0] == 0


def test_sheet_and_answers(tmp_path, capsys):
    f = tmp_path / "r.md"
    f.write_text(RUBRIC, encoding="utf-8")
    a = tmp_path / "a.txt"
    a.write_text("1: NULL means no value; it takes space; avoid it.\n2: All rows of the right table, left side NULL.", encoding="utf-8")
    lines, earned, total, gaps = writing.mark_file(f, a)
    assert total == 16 and earned == 16 and len(lines) == 2 and gaps == []
    assert "Maximum: 16" in writing.sheet(f)
