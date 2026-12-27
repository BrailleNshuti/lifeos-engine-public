"""Synthetic-only tests for the private chamber; no external requests."""
import datetime as dt
import json
from http.server import ThreadingHTTPServer
import threading
import urllib.error
import urllib.request

import pytest
from lifeos import beyond, cockpit, tgbeyond

NOW = dt.datetime(2027, 1, 4, 10, tzinfo=dt.timezone.utc)
WEEK = "2027-01-04"


def action(home, a, op, **extra):
    s = beyond.snapshot(home, NOW)
    return beyond.apply(home, {"action": a, "week": s["week"], "revision": s["revision"], "op": op, **extra}, NOW)


def quest(**kw):
    return dict(status="planned", title="Synthetic outing", mode="solo", capacity="micro", minutes=15,
                budget_minor=0, place="Generic park", scheduled_at="2027-01-05T15:00:00+01:00", reflection="",
                event_id="", next_step="prepare") | kw


def card(**kw):
    return dict(id="demo", title="Fictional culture event", venue="Demo hall", starts_at="2027-01-05T15:00:00+01:00",
                source_url="https://events.example.invalid/demo", price_kind="free", price_minor=0,
                checked_at="2027-01-04T10:00:00+00:00", availability="listed") | kw


def test_berlin_rollover_and_opt_in(tmp_path):
    assert beyond.snapshot(tmp_path, dt.datetime(2027, 1, 3, 22, 59, tzinfo=dt.timezone.utc))["week"] == "2026-12-28"
    assert beyond.snapshot(tmp_path, dt.datetime(2027, 1, 3, 23, tzinfo=dt.timezone.utc))["week"] == WEEK
    assert not beyond.snapshot(tmp_path, NOW)["enabled"]
    with pytest.raises(ValueError):
        action(tmp_path, "plan", "before", quest=quest())
    assert not (tmp_path / beyond.FILENAME).exists()
    action(tmp_path, "enable", "on", enabled=True)
    assert beyond.snapshot(tmp_path, NOW)["enabled"]


def test_revision_idempotence_and_closed_week(tmp_path):
    action(tmp_path, "enable", "on", enabled=True)
    body = {"action":"plan", "week":WEEK, "revision":1, "op":"plan", "quest":quest()}
    assert beyond.apply(tmp_path, body, NOW)["revision"] == 2
    original = (tmp_path/beyond.FILENAME).read_bytes()
    assert beyond.apply(tmp_path, body, NOW)["duplicate"]
    with pytest.raises(ValueError): beyond.apply(tmp_path, body | {"quest":quest(title="Different")}, NOW)
    with pytest.raises(ValueError): beyond.apply(tmp_path, body | {"op":"stale"}, NOW)
    assert (tmp_path/beyond.FILENAME).read_bytes() == original
    action(tmp_path, "finish", "done", status="done", reflection="enjoyed")
    with pytest.raises(ValueError): action(tmp_path, "plan", "again", quest=quest())
    next_week = beyond.snapshot(tmp_path, NOW+dt.timedelta(days=7))
    assert next_week["quest"] is None and next_week["enabled"]
    action(tmp_path, "delete", "clear")
    assert beyond.snapshot(tmp_path, NOW)["quest"] is None


@pytest.mark.parametrize("bad", [quest(budget_minor=10), quest(minutes=31), quest(scheduled_at="2027-01-05T15:00"), quest(capacity="rest"), quest(reflection="private words"), quest(event_id="missing")])
def test_invalid_plan_does_not_change_storage(tmp_path, bad):
    action(tmp_path, "enable", "on", enabled=True)
    original=(tmp_path/beyond.FILENAME).read_bytes()
    with pytest.raises(ValueError): action(tmp_path, "plan", "bad", quest=bad)
    assert (tmp_path/beyond.FILENAME).read_bytes()==original


def test_cards_freshness_price_budget_and_limit(tmp_path):
    action(tmp_path,"enable","on",enabled=True)
    action(tmp_path,"card_add","add",card=card())
    action(tmp_path,"card_add","unknown",card=card(id="unknown",price_kind="unknown",price_minor=None))
    action(tmp_path,"card_add","stale",card=card(id="stale",checked_at="2027-01-02T10:00:00+00:00"))
    assert [c["state"] for c in beyond.snapshot(tmp_path,NOW)["cards"]]==["reviewed","unknown_price","stale"]
    with pytest.raises(ValueError): action(tmp_path,"card_add","too_many",card=card(id="fourth"))
    with pytest.raises(ValueError): action(tmp_path,"plan","bad",quest=quest(event_id="unknown"))
    action(tmp_path,"plan","good",quest=quest(event_id="demo"))
    assert beyond.snapshot(tmp_path,NOW)["quest"]["event_id"]=="demo"


@pytest.mark.parametrize("changes", [{"source_url":"javascript:bad"},{"source_url":"https://127.0.0.1/event"},{"source_url":"https://events.example.invalid/?secret=x"},{"checked_at":"2027-01-06T10:00:00+00:00"},{"price_kind":"unknown","price_minor":0}])
def test_unsafe_card_rejected(tmp_path,changes):
    action(tmp_path,"enable","on",enabled=True)
    with pytest.raises(ValueError):action(tmp_path,"card_add","bad",card=card(**changes))
    assert beyond.snapshot(tmp_path,NOW)["cards"]==[]


def test_corruption_and_git_home_fail_closed(tmp_path):
    path=tmp_path/beyond.FILENAME;path.parent.mkdir();path.write_bytes(b"not-json")
    assert beyond.snapshot(tmp_path,NOW)["unavailable"]
    with pytest.raises(ValueError):beyond.apply(tmp_path,{"action":"enable","week":WEEK,"revision":0,"op":"x","enabled":True},NOW)
    assert path.read_bytes()==b"not-json"
    path.unlink();(tmp_path/".git").mkdir()
    assert not beyond.snapshot(tmp_path,NOW)["writable"]
    with pytest.raises(ValueError):action(tmp_path,"enable","on",enabled=True)


class FakeApi:
    def __init__(self):self.messages=[]
    def send(self,message,buttons=None):self.messages.append((message,buttons))


def test_telegram_generic_button_dedup_without_secrets(tmp_path):
    action(tmp_path,"enable","on",enabled=True)
    action(tmp_path,"plan","plan",quest=quest())
    api=FakeApi()
    assert not tgbeyond.handle(tmp_path,api,"/skip",now=NOW)
    assert tgbeyond.handle(tmp_path,api,"/beyond",now=NOW)
    message,buttons=api.messages[-1]
    assert "Synthetic outing" not in message and "Generic park" not in message
    tap=buttons[0][1]
    assert tgbeyond.handle(tmp_path,api,"/"+tap,now=NOW)
    state=beyond.snapshot(tmp_path,NOW)
    assert state["quest"]["status"]=="done"
    assert tgbeyond.handle(tmp_path,api,"/"+tap,now=NOW)
    assert beyond.snapshot(tmp_path,NOW)["revision"]==state["revision"]


def test_static_export_excludes_private_record_and_live_api(tmp_path,monkeypatch):
    (tmp_path/"now.md").write_text("# Now\n",encoding="utf-8")
    real_now=dt.datetime.now(dt.timezone.utc)
    day=beyond._now(real_now).date()
    stamp=(real_now+dt.timedelta(minutes=5)).isoformat()
    # Save a draft, so a week boundary cannot invalidate future-time planning.
    s=beyond.snapshot(tmp_path,real_now)
    beyond.apply(tmp_path,{"action":"enable","week":s["week"],"revision":0,"op":"on","enabled":True},real_now)
    s=beyond.snapshot(tmp_path,real_now)
    beyond.apply(tmp_path,{"action":"plan","week":s["week"],"revision":1,"op":"plan","quest":quest(status="draft",scheduled_at="",title="SYNTHETICPRIVATEOUTING")},real_now)
    html=cockpit.render_cockpit_html(tmp_path)
    assert "SYNTHETICPRIVATEOUTING" not in html and "function beyondPanel" in html
    handler=cockpit.make_cockpit_handler(tmp_path)
    srv=ThreadingHTTPServer(("127.0.0.1",0),handler)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{srv.server_port}"
    try:
        live=json.loads(urllib.request.urlopen(base+"/api/beyond").read())
        assert live["quest"]["title"]=="SYNTHETICPRIVATEOUTING"
        state=urllib.request.urlopen(base+"/api/state").read()
        assert b"SYNTHETICPRIVATEOUTING" not in state
        body=json.dumps({"action":"finish","week":live["week"],"revision":live["revision"],"op":"skip","status":"skipped","reflection":"rested"}).encode()
        req=urllib.request.Request(base+"/api/beyond",data=body,headers={"Content-Type":"application/json"})
        with pytest.raises(urllib.error.HTTPError) as err:urllib.request.urlopen(req)
        assert err.value.code==403
        req=urllib.request.Request(base+"/api/beyond",data=body,headers={"Content-Type":"application/json","X-LifeOS-Nonce":handler.lifeos_write_nonce})
        assert json.loads(urllib.request.urlopen(req).read())["ok"]
        assert beyond.snapshot(tmp_path)["quest"]["status"]=="skipped"
    finally:srv.shutdown();srv.server_close()


def test_rest_without_plan_and_stale_callback(tmp_path):
    action(tmp_path,"enable","on",enabled=True)
    api=FakeApi()
    tgbeyond.handle(tmp_path,api,"/beyond",now=NOW)
    tap=api.messages[-1][1][0][1]
    action(tmp_path,"card_add","other",card=card())
    current=beyond.snapshot(tmp_path,NOW)["revision"]
    tgbeyond.handle(tmp_path,api,"/"+tap,now=NOW)
    assert beyond.snapshot(tmp_path,NOW)["revision"]==current
    assert "No change confirmed" in api.messages[-1][0]
    tgbeyond.handle(tmp_path,api,"/beyond",now=NOW)
    tap=api.messages[-1][1][0][1]
    tgbeyond.handle(tmp_path,api,"/"+tap,now=NOW)
    assert beyond.snapshot(tmp_path,NOW)["quest"]["status"]=="skipped"


def test_actual_telegram_dispatch_poll_owner_and_replay(tmp_path):
    from lifeos import telegram, tgreceipt
    now=dt.datetime.now(dt.timezone.utc)
    s=beyond.snapshot(tmp_path,now)
    beyond.apply(tmp_path,{"action":"enable","week":s["week"],"revision":0,"op":"on","enabled":True},now)
    api=FakeApi()
    naive=now.replace(tzinfo=None)
    def run(text,uid):return telegram.reply(tmp_path,api,text,naive,uid)
    def msg(chat):return {"update_id":1,"message":{"chat":{"id":chat},"text":"/beyond"}}
    assert tgreceipt.poll_updates([msg(99)],0,42,telegram._tap_text,run)==(2,False)
    assert api.messages==[]
    assert tgreceipt.poll_updates([msg(42)],0,42,telegram._tap_text,run)==(2,False)
    tap=api.messages[-1][1][0][1]
    def callback(chat):return {"update_id":2,"callback_query":{"message":{"chat":{"id":chat}},"data":tap}}
    assert tgreceipt.poll_updates([callback(99)],2,42,telegram._tap_text,run)==(3,False)
    assert beyond.snapshot(tmp_path,now)["quest"] is None
    assert tgreceipt.poll_updates([callback(42)],2,42,telegram._tap_text,run)==(3,False)
    revision=beyond.snapshot(tmp_path,now)["revision"]
    assert beyond.snapshot(tmp_path,now)["quest"]["status"]=="skipped"
    assert tgreceipt.poll_updates([callback(42)],2,42,telegram._tap_text,run)==(3,False)
    assert beyond.snapshot(tmp_path,now)["revision"]==revision

def test_duplicate_json_and_malformed_payload_fail_closed(tmp_path):
    action(tmp_path,"enable","on",enabled=True)
    p=tmp_path/beyond.FILENAME; before=p.read_bytes()
    with pytest.raises(ValueError):action(tmp_path,"plan","bad",quest=quest(event_id=[]))
    with pytest.raises(ValueError):action(tmp_path,"card_add","bad",card=card(id=[]))
    assert p.read_bytes()==before
    p.write_bytes(b'{"schema":1,"schema":1}')
    assert beyond.snapshot(tmp_path,NOW)["unavailable"]
    assert p.read_bytes()==b'{"schema":1,"schema":1}'


def test_nested_git_home_refuses_writes(tmp_path):
    (tmp_path/".git").mkdir(); home=tmp_path/"sub";home.mkdir()
    assert not beyond.snapshot(home,NOW)["writable"]
    with pytest.raises(ValueError):action(home,"enable","on",enabled=True)
    assert not (home/beyond.FILENAME).exists()

def test_linked_event_goes_stale_without_replacement(tmp_path):
    action(tmp_path,"enable","on",enabled=True)
    action(tmp_path,"card_add","event",card=card(starts_at="2027-01-07T15:00:00+01:00"))
    action(tmp_path,"plan","plan",quest=quest(event_id="demo",scheduled_at="2027-01-07T15:00:00+01:00"))
    state=beyond.snapshot(tmp_path,NOW+dt.timedelta(hours=25))
    assert state["event_state"]=="stale" and state["quest"]["event_id"]=="demo"
    assert state["quest"]["status"]=="planned"