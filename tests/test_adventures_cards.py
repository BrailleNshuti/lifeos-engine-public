"""Ticket-only weekend card transitions with fictional guide data."""
import copy
import datetime as dt
import json

import pytest

from lifeos import adventures as a

NOW = dt.datetime(2027, 1, 1, 10, tzinfo=dt.timezone.utc)
W, W2 = "2027-01-02", "2027-01-09"


def option(oid, day=W, price=4000, category="cinema"):
    return dict(id=oid, date=day, category=category, title=oid, venue="Example",
                time="17:00", status="manual", sourceUrl=None, checkedAt=None,
                caveat="Fictional", cost=dict(admission=price, fees=None, transit=850, extras=None))


def guide():
    return dict(weeks=[dict(key=W, options=[option("one"), option("free", price=0),
                                          option("unknown", price=None)]),
                       dict(key=W2, options=[option("two", W2, 2000),
                                             option("over", W2, 2001)])],
                trip=None, approvedSourceUrls=[])


def act(state, action, oid, week=W, g=None, **kw):
    return a.transition(g or guide(), state, dict(action=action, week=week, id=oid, **kw), NOW)


def pick(state, oid, week=W, **kw):
    return act(state, "pick", oid, week, **kw)


def test_one_tap_admission_only_and_replace():
    state = pick(a.blank(), "one")
    assert state["records"][0]["estimateCents"] == 4000
    assert state["records"][0]["status"] == "planned"
    state = pick(state, "two", W2)
    assert len(state["records"]) == 2
    before = copy.deepcopy(state)
    with pytest.raises(ValueError, match="limit"):
        pick(state, "over", W2)
    assert state == before
    state = pick(state, "free")
    assert sorted(r["estimateCents"] for r in state["records"]) == [0, 2000]
    state = act(state, "unpick", "free")
    assert [r["id"] for r in state["records"]] == ["two"]


def test_unknown_is_not_free_and_manual_ticket():
    state = pick(a.blank(), "unknown")
    assert state["records"][0]["estimateCents"] is None
    state = pick(state, "two", W2)
    with pytest.raises(ValueError, match="limit"):
        act(state, "ticket", "unknown", amount=4001)
    state = act(state, "ticket", "unknown", amount=4000)
    assert state == pick(state, "unknown")
    assert a._validate_state(state) == state


@pytest.mark.parametrize("bad", [True, -1, 0.1, "100", None])
def test_ticket_rejects_invalid_values(bad):
    state = pick(a.blank(), "unknown")
    with pytest.raises(ValueError, match="valid ticket"):
        act(state, "ticket", "unknown", amount=bad)


def test_unknown_completed_or_cancelled_retains_null_until_actual():
    for action, status in (("complete", "done"), ("cancel", "cancelled")):
        state = act(pick(a.blank(), "unknown"), action, "unknown")
        assert state["records"][0]["status"] == status
        assert state["records"][0]["estimateCents"] is None
        assert state["records"][0]["actualCents"] is None
        a._validate_state(state)
        state = act(state, "actual", "unknown", actual=1200)
        assert state["records"][0]["actualCents"] == 1200
        with pytest.raises(ValueError):
            act(state, "unpick", "unknown")
        with pytest.raises(ValueError):
            pick(state, "unknown")


def test_legacy_actual_and_estimate_preserved():
    g = guide()
    g["weeks"][0]["options"][0]["cost"] = dict(admission=1000, fees=0, transit=500, extras=500)
    state = act(a.blank(), "accept", "one", g=g)
    state = act(state, "confirm", "one", g=g)
    with pytest.raises(ValueError, match="Cancel"):
        pick(state, "free", g=g)
    state = act(state, "cancel", "one", g=g)
    state = act(state, "actual", "one", g=g, actual=4001)
    old = copy.deepcopy(state["records"][0])
    with pytest.raises(ValueError, match="limit"):
        pick(state, "two", W2, g=g)
    state = pick(state, "free", g=g)
    assert old in state["records"]
    with pytest.raises(ValueError, match="history"):
        pick(state, "one", g=g)


def test_tentative_replaced_and_declined_restored_explicitly():
    state = act(a.blank(), "accept", "one")
    state = pick(state, "free")
    assert [r["id"] for r in state["records"]] == ["free"]
    state = act(state, "decline", "one")
    state = pick(state, "one")
    assert [r["id"] for r in state["records"]] == ["one"]
    assert state["declines"] == []


def test_changed_source_requires_explicit_reselect_to_adjust_amount():
    state = pick(a.blank(), "one")
    g = guide()
    g["weeks"][0]["options"][0]["cost"]["admission"] = 3000
    with pytest.raises(ValueError, match="changed"):
        act(state, "ticket", "one", g=g, amount=3000)
    state = pick(state, "one", g=g)
    assert state["records"][0]["estimateCents"] == 3000


def test_storage_reload_and_revision(tmp_path):
    folder = tmp_path / ".lifeos-private"
    folder.mkdir()
    (folder / "adventures-guide.json").write_text(json.dumps(guide()), encoding="utf-8")
    initial = a.snapshot(tmp_path)
    saved = a.apply(tmp_path, {"version": initial["version"],
                              "action": dict(action="pick", week=W, id="unknown")}, NOW)
    assert saved == a.snapshot(tmp_path)
    assert saved["revision"] == 1
    assert saved["state"]["records"][0]["estimateCents"] is None
    with pytest.raises(ValueError, match="changed"):
        a.apply(tmp_path, {"version": initial["version"],
                          "action": dict(action="pick", week=W, id="free")}, NOW)
    assert a.snapshot(tmp_path) == saved
def test_lower_bound_price_is_not_a_known_total():
    g = guide()
    g["weeks"][0]["options"][0]["caveat"] = "From EUR 40; exact ticket not published."
    state = pick(a.blank(), "one", g=g)
    assert state["records"][0]["estimateCents"] is None
    state = act(state, "ticket", "one", g=g, amount=4500)
    assert state["records"][0]["estimateCents"] == 4500
