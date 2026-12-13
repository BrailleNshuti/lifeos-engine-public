import datetime as dt

import pytest

from lifeos import weeklyhub


DAY = dt.date(2026, 2, 8)


def add(home, **extra):
    body = {"action": "add", "week": "2026-02-02", "title": "Recover the pipeline",
            "outcome": "Passing retry test", "small": "Run the fixture", "minutes": 45}
    return weeklyhub.apply(home, {**body, **extra}, DAY)


def test_commitment_requires_proof_and_survives_reload(tmp_path):
    item = add(tmp_path)
    record = {"action": "prove", "week": "2026-02-02", "id": item["id"]}
    with pytest.raises(ValueError, match="proof"):
        weeklyhub.apply(tmp_path, record, DAY)
    weeklyhub.apply(tmp_path, {**record, "proof": "Test run passed"}, DAY)
    week = weeklyhub.snapshot(tmp_path, DAY)
    assert week["weeks"]["2026-02-02"][0]["proof"] == "Test run passed"
    assert week["weeks"]["2026-02-02"][0]["status"] == "proved"


def test_limit_retry_and_carry_have_no_duplicate_or_partial_write(tmp_path):
    original = add(tmp_path)
    assert add(tmp_path)["id"] == original["id"]
    add(tmp_path, title="Second")
    add(tmp_path, title="Third")
    with pytest.raises(ValueError, match="three"):
        add(tmp_path, title="Fourth")
    move = {"action": "carry", "week": "2026-02-02", "id": original["id"]}
    assert weeklyhub.apply(tmp_path, move, DAY) == weeklyhub.apply(tmp_path, move, DAY)
    data = weeklyhub.snapshot(tmp_path, DAY)["weeks"]
    assert data["2026-02-02"][0]["status"] == "carried"
    assert len(data["2026-02-09"]) == 1
    assert data["2026-02-09"][0]["status"] == "open"


def test_plan_prefers_fitting_open_work_and_can_reduce_scope(tmp_path):
    large = add(tmp_path)
    small = add(tmp_path, title="Write the summary", minutes=15)
    rows = weeklyhub.snapshot(tmp_path, DAY)["weeks"]["2026-02-02"]
    assert [row["id"] for row in rows] == [large["id"], small["id"]]
    with pytest.raises(ValueError, match="week"):
        add(tmp_path, week="2026-02-03")
