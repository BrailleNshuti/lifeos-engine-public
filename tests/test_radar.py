import datetime as dt

import pytest

from lifeos import radar

TODAY = dt.date(2026, 12, 1)
HEADER = "date,radar,item,detail,link\n"


def write(home, body):
    (home / "logs").mkdir(exist_ok=True)
    (home / "logs" / "radar.csv").write_text(HEADER + body, encoding="utf-8")


def test_a_missing_file_gives_empty_groups_for_all_four_radars(tmp_path):
    s = radar.summary(tmp_path, TODAY)
    assert set(s) == {"masters", "jobs", "projects", "ideas"}
    assert all(g["count"] == 0 for g in s.values())


def test_the_newest_row_per_item_counts_and_old_items_are_stale(tmp_path):
    write(tmp_path, "2026-10-01,masters,Beispielstadt,old,https://a.example\n"
                    "2026-11-28,masters,Beispielstadt,new,https://a.example\n"
                    "2026-10-01,masters,Tuebingen,old,https://b.example\n")
    g = radar.summary(tmp_path, TODAY)["masters"]
    assert g["count"] == 2 and g["newest"] == "2026-11-28"
    assert [r["item"] for r in g["stale"]] == ["Tuebingen"]


def test_add_appends_a_row_with_todays_date_and_creates_the_file(tmp_path):
    row = radar.add(tmp_path, "jobs", "Werkstudent Data Engineer", "Python SQL dbt; Samplecity", "https://j.example/1", TODAY)
    assert row["date"] == "2026-12-01"
    assert radar.load(tmp_path)[0]["item"] == "Werkstudent Data Engineer"
    assert (tmp_path / "logs" / "radar.csv").read_text().startswith(HEADER)


@pytest.mark.parametrize("kind,item,link", [("weather", "x", "https://a.example"), ("jobs", "", "https://a.example"), ("jobs", "x", "not a link")])
def test_bad_rows_are_refused_and_nothing_is_written(tmp_path, kind, item, link):
    with pytest.raises(ValueError):
        radar.add(tmp_path, kind, item, "detail", link, TODAY)
    assert radar.load(tmp_path) == []


def test_private_looking_text_is_refused(tmp_path):
    with pytest.raises(ValueError):
        radar.add(tmp_path, "ideas", "note", "my IBAN " + "DE89" + "370400440532013000", "https://a.example", TODAY)
    assert radar.load(tmp_path) == []


def test_commas_and_quotes_survive_a_round_trip(tmp_path):
    radar.add(tmp_path, "projects", 'Demo "alpha", beta', "a, b, c", "https://a.example", TODAY)
    assert radar.load(tmp_path)[0]["item"] == 'Demo "alpha", beta'


def test_render_lists_each_radar_with_counts_and_marks_stale_items(tmp_path):
    write(tmp_path, "2026-09-01,jobs,Old posting,x,https://a.example\n")
    text = radar.render(radar.summary(tmp_path, TODAY))
    assert "jobs: 1" in text and "stale" in text.lower() and "Old posting" in text and "ideas: 0" in text


def test_the_command_shows_adds_and_filters(demo, tmp_path, capsys):
    import shutil
    shutil.copytree(demo, tmp_path / "home")
    tmp_path = tmp_path / "home"
    (tmp_path / "logs" / "radar.csv").unlink(missing_ok=True)
    from lifeos.cli import main
    assert main(["--home", str(tmp_path), "radar", "add", "ideas", "Rent receipts tool", "tenants lack proof", "https://a.example"]) == 0
    assert main(["--home", str(tmp_path), "radar"]) == 0
    out = capsys.readouterr().out
    assert "ideas: 1 item" in out and "jobs: 0 item" in out
    assert main(["--home", str(tmp_path), "radar", "ideas", "--all"]) == 0
    shown = capsys.readouterr().out
    assert "Rent receipts tool" in shown and "jobs:" not in shown
    assert main(["--home", str(tmp_path), "radar", "add", "ideas", "x"]) == 2
    assert main(["--home", str(tmp_path), "radar", "add", "weather", "x", "y", "https://a.example"]) == 1
