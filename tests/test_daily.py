"""lifeos daily: one page per track and day, chosen from lesson files, written as a PDF, logged. Made-up lessons only."""
import datetime as dt
import shutil
from pathlib import Path

from lifeos import daily, minipdf

TODAY = dt.date(2026, 12, 2)
LESSON = "# Greetings\ntrack words: Hallo, Guten Morgen\nSay hello first.\n\n## Quiz\n- Q: Good morning in German? | A: Guten Morgen\n- Q: Hello? | A: Hallo\n"


def _write(home, track, number, slug, text=LESSON):
    folder = Path(home) / "learning" / "lessons" / track
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{number:03d}-{slug}.md").write_text(text.replace("Greetings", slug.title()), encoding="utf-8")


def test_parse_reads_title_body_and_quiz():
    lesson = daily.parse(LESSON)
    assert lesson["title"] == "Greetings"
    assert "Say hello first." in lesson["body"]
    assert lesson["quiz"] == [("Good morning in German?", "Guten Morgen", []), ("Hello?", "Hallo", [])]


def test_pick_takes_lowest_unseen_then_wraps_to_oldest(tmp_path):
    for number in (1, 2):
        _write(tmp_path, "german", number, f"unit{number}")
    assert daily.pick(tmp_path, "german", seen=[]).name.startswith("001")
    assert daily.pick(tmp_path, "german", seen=["001-unit1"]).name.startswith("002")
    assert daily.pick(tmp_path, "german", seen=["001-unit1", "002-unit2"]).name.startswith("001")


def test_pick_is_none_without_lessons(tmp_path):
    assert daily.pick(tmp_path, "career", seen=[]) is None


def test_make_writes_pdf_and_logs_once_per_day(tmp_path):
    for track in daily.TRACKS:
        _write(tmp_path, track, 1, f"{track}-one")
    first = daily.make(tmp_path, TODAY)
    again = daily.make(tmp_path, TODAY)
    assert first["pdf"].read_bytes().startswith(b"%PDF")
    assert [r["lesson"] for r in first["rows"]] == [r["lesson"] for r in again["rows"]]
    assert len(daily.load(tmp_path)) == len(daily.TRACKS)


def test_next_day_gets_the_next_lesson(tmp_path):
    for number in (1, 2):
        _write(tmp_path, "german", number, f"unit{number}")
    daily.make(tmp_path, TODAY)
    second = daily.make(tmp_path, TODAY + dt.timedelta(days=1))
    assert second["rows"][0]["lesson"] == "002-unit2"


def test_missing_lessons_still_makes_a_page_that_says_so(tmp_path):
    result = daily.make(tmp_path, TODAY)
    assert result["pdf"].read_bytes().startswith(b"%PDF")
    assert result["rows"] == []


def test_pdf_encodes_umlauts_and_escapes_brackets():
    data = minipdf.build("Grüße (test)", ["Straße \\ ok", "ä ö ü ß"])
    assert b"\xfc" in data and b"\xdf" in data and b"\\(test\\)" in data
    assert data.rstrip().endswith(b"%%EOF")


def test_pdf_wraps_long_lines_onto_more_pages():
    data = minipdf.build("T", ["word " * 40] * 120)
    assert data.count(b"/Type /Page\n") >= 2 or data.count(b"/Type /Page ") >= 2 or data.count(b"/Type/Page") >= 2


def test_cli_daily_writes_a_pdf(tmp_path):
    from lifeos.cli import main

    demo = Path(__file__).resolve().parent.parent / "examples" / "demo-home"
    home = tmp_path / "home"
    shutil.copytree(demo, home)
    _write(home, "german", 1, "unit1")
    assert main(["--home", str(home), "daily"]) == 0
    assert list((home / "outputs" / "daily").glob("*.pdf"))
