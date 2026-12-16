"""No paper repeats a question or a written task within seven days; practice-paper files are sat once each; mock misses come
back as a fix list, lead the rounds and weigh in the weakest-topics paper. Made-up data only."""
import datetime as dt
import json

from lifeos import daily, fullexam, mastery, paperfile, paperweek
from test_papers import _home, D
from test_paperfile import KEY, PAPER, RUBRIC


def _key(home, name):
    return json.loads((home / "reviews" / f"{name}.key.json").read_text(encoding="utf-8"))


def _texts(key):
    return {q["question"] for q in key["mc"]}, {t["task"] for t in key["written"]}


def test_five_days_of_last_week_papers_share_no_question_and_no_written_task(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=6, de_day="2030-01-03")
    (home / "learning" / "mocks" / "database-pool.md").write_text("".join(
        f"- Q: db question {i}-{k}? | A: right {i}{k} | W: w1 {i}{k}; w2 {i}{k}; w3 {i}{k} | L: db-{i:02d}\n"
        for i in range(1, 7) for k in range(20)), encoding="utf-8")
    rubric = home / "plan" / "rubrics" / "database.md"
    rubric.write_text("".join(f"database | {p} | Explain database part {p}{k}. | idea: idea\n" for p in (6, 8, 10) for k in range(16)),
                      encoding="utf-8")
    mc, written = [], []
    for day in range(13, 18):  # Sun 13 to Thu 17 Jan 2030
        iso = f"2030-01-{day}"
        for topic in ("database", "weakest"):
            fullexam.build(home, topic, day, iso, name=f"exam-{topic}-{iso}-s1")
            a, b = _texts(_key(home, f"exam-{topic}-{iso}-s1"))
            mc += [q for q in a if q.startswith("db ")]
            written += [t for t in b if "database" in t]
    assert len(mc) == len(set(mc)) == 5 * (14 + 7)
    assert len(written) == len(set(written)) == 5 * (3 + 3)


def test_a_question_comes_back_only_after_seven_days(tmp_path):
    home = _home(tmp_path, db_served=6)
    fullexam.build(home, "database", 1, "2030-01-06", name="exam-database-2030-01-06-s1")
    first, _ = _texts(_key(home, "exam-database-2030-01-06-s1"))
    assert paperweek.norm(next(iter(first))) in paperweek.used(home, D(2030, 1, 12))["mc"]
    assert not paperweek.used(home, D(2030, 1, 13))["mc"]


def test_practice_paper_files_are_sat_once_each_before_pool_papers(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=6, de_day="2030-01-03")
    papers = home / "learning" / "mocks" / "papers"
    papers.mkdir(parents=True)
    for i in (1, 2):
        (papers / f"data-engineering-paper-0{i}.md").write_text(PAPER, encoding="utf-8")
        (papers / f"data-engineering-paper-0{i}-key.md").write_text(KEY, encoding="utf-8")
    rubric = home / "plan" / "rubrics" / "data-engineering.md"
    rubric.write_text(rubric.read_text(encoding="utf-8") + "".join(
        RUBRIC.replace("flute-paper-01", f"data-engineering-paper-0{i}").replace("flute", "data-engineering") for i in (1, 2)),
        encoding="utf-8")
    assert "practice paper 01 comes first" in "\n".join(fullexam.paper_lines(home, D(2030, 1, 13)))
    sources = []
    for day in ("2030-01-06", "2030-01-13", "2030-01-14"):
        fullexam.build(home, "data-engineering", 1, day, name=f"exam-data-engineering-{day}-s1")
        sources.append(_key(home, f"exam-data-engineering-{day}-s1").get("source"))
    assert sources == ["data-engineering-paper-01", "data-engineering-paper-02", None]
    assert "practice paper" not in "\n".join(fullexam.paper_lines(home, D(2030, 1, 15)))  # both sat: pool papers now


def test_a_mock_miss_gives_a_fix_line_and_leads_the_next_round(tmp_path):
    home = _home(tmp_path, db_served=3)
    sheet, _ = fullexam.build(home, "database", 1, "2030-01-06", name="exam-database-2030-01-06-s1")
    key = _key(home, "exam-database-2030-01-06-s1")
    wrong = "A" if key["mc"][0]["answer"] != "A" else "B"
    result = fullexam.finish(home, sheet, {1: wrong}, D(2030, 1, 6), recall=False)
    assert result["fix"][0].startswith("Fix 1: ") and "/lesson db" in result["fix"][0]
    assert len(paperweek.misses(home)) == len(key["mc"])
    missed = key["mc"][0]["question"]
    item = next(q for q in daily.questions(home) if q["question"] == missed)
    first = mastery.pick(home, [], D(2030, 1, 7), [])
    assert first["qid"] in {q["qid"] for q in daily.questions(home) if paperweek.norm(q["question"]) in
                            {paperweek.norm(m["question"]) for m in paperweek.misses(home)}}
    answered = [{"t": "answered", "qid": item["qid"], "ok": True, "at": "2030-01-07T09:00", "topic": "database"}]
    assert mastery.pick(home, answered, D(2030, 1, 7), [])["qid"] != item["qid"]


def test_the_weakest_paper_leans_on_mock_misses_too(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=6, de_day="2030-01-03")
    (home / "logs" / "mockmisses.jsonl").write_text("".join(json.dumps(
        {"date": "2030-01-10", "topic": "database", "lesson": "db-05", "question": f"db question 5-{k}?"}) + "\n" for k in range(3)),
        encoding="utf-8")
    sheet, _ = fullexam.build(home, "weakest", 1, "2030-01-14", name="exam-weakest-2030-01-14-s1")
    skills = [q["skill"] for q in _key(home, "exam-weakest-2030-01-14-s1")["mc"]]
    assert all(s == "database:db-05" for s in skills[:7])
    assert dt.date(2030, 1, 14).weekday() == 0


def test_pool_papers_leave_the_questions_of_unsat_practice_papers_for_them(tmp_path):
    home = _home(tmp_path, db_served=6, de_served=6, de_day="2030-01-03")
    papers = home / "learning" / "mocks" / "papers"
    papers.mkdir(parents=True)
    pool = (home / "learning" / "mocks" / "data-engineering-pool.md").read_text(encoding="utf-8").splitlines()
    picked = [line.split("| A:")[0][len("- Q: "):].strip() for line in pool[:20]]
    body = "".join(f"**{i}.** (3 points) {q}\n- A. right x\n- B. w1\n- C. w2\n- D. w3\n\n" for i, q in enumerate(picked, 1))
    (papers / "data-engineering-paper-01.md").write_text(body, encoding="utf-8")
    (papers / "data-engineering-paper-01-key.md").write_text("".join(f"| {i} | A | why (de-01) |\n" for i in range(1, 21)), encoding="utf-8")
    assert paperfile.read(home, "data-engineering")  # the paper parses but has no written parts; it is never served whole here
    fullexam.build(home, "weakest", 1, "2030-01-14", name="exam-weakest-2030-01-14-s1")
    asked = {q["question"] for q in _key(home, "exam-weakest-2030-01-14-s1")["mc"]}
    assert not asked & set(picked)
