"""Synthetic transport contract tests: no credentials, actual GitHub or Telegram."""
import copy
import datetime as dt
import pytest
from lifeos import beyond, beyondsync as sync

NOW=dt.datetime(2027,1,4,10,tzinfo=dt.timezone.utc)

class FakePrivate:
    def __init__(self):self.private=True;self.p=None;self.pv=0;self.rows=[];self.jv=0;self.acks=[];self.conflict=False;self.ack_fail=False
    def verify_private(self):return self.private
    def read_projection(self):return self.pv,copy.deepcopy(self.p)
    def cas_projection(self,v,p):
        if self.conflict or v!=self.pv:return False
        self.p=copy.deepcopy(p);self.pv+=1;return True
    def read_intents(self):return self.jv,copy.deepcopy(self.rows)
    def cas_append(self,v,row,expected_projection_version):
        if self.conflict or v!=self.jv or expected_projection_version!=self.pv:return False
        self.rows.append(copy.deepcopy(row));self.jv+=1;return True
    def publish_ack(self,prefix,acks):
        if self.ack_fail or self.acks != acks[:len(self.acks)]:return False
        self.acks=copy.deepcopy(acks);return True

def ready(home):
    s=beyond.snapshot(home,NOW)
    beyond.apply(home,{"action":"enable","week":s["week"],"revision":0,"op":"on","enabled":True},NOW)
    t=FakePrivate();assert sync.publish(home,t,NOW);return t

def test_generic_projection_queue_and_replay(tmp_path):
    t=ready(tmp_path)
    assert set(t.p)=={"schema","generation","week","revision","actions","binding"}
    assert t.p["actions"]==["skipped"]
    q=sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    assert q["status"]=="queued" and beyond.snapshot(tmp_path,NOW)["quest"] is None
    assert sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)==q and len(t.rows)==1
    assert sync.reconcile(tmp_path,t,NOW)==[{"op":q["op"],"status":"applied"}]
    assert beyond.snapshot(tmp_path,NOW)["quest"]["status"]=="skipped"
    rev=beyond.snapshot(tmp_path,NOW)["revision"]
    assert sync.reconcile(tmp_path,t,NOW)==t.acks and beyond.snapshot(tmp_path,NOW)["revision"]==rev
    assert t.p["actions"]==[]

def test_unverified_owner_public_or_stale_rejected(tmp_path):
    t=ready(tmp_path)
    with pytest.raises(ValueError):sync.queue(t,t.p["binding"],"skipped",now=NOW)
    with pytest.raises(ValueError):sync.queue(t,"stale","skipped",owner_verified=True,now=NOW)
    with pytest.raises(ValueError):sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW+dt.timedelta(days=7))
    t.private=False
    with pytest.raises(ValueError):sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    assert t.rows==[]

def test_cas_conflict_and_no_lww(tmp_path):
    t=ready(tmp_path);t.conflict=True
    with pytest.raises(ValueError):sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    assert t.rows==[]
    t.conflict=False;sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    s=beyond.snapshot(tmp_path,NOW);beyond.apply(tmp_path,{"action":"enable","week":s["week"],"revision":s["revision"],"op":"off","enabled":False},NOW)
    assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="not_applied"
    assert beyond.snapshot(tmp_path,NOW)["quest"] is None

def test_ack_failure_and_divergent_journal(tmp_path):
    t=ready(tmp_path);sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    t.ack_fail=True
    with pytest.raises(OSError):sync.reconcile(tmp_path,t,NOW)
    rev=beyond.snapshot(tmp_path,NOW)["revision"]
    t.ack_fail=False;assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="applied"
    assert beyond.snapshot(tmp_path,NOW)["revision"]==rev
    t.rows=[]
    with pytest.raises(ValueError):sync.reconcile(tmp_path,t,NOW)
    assert beyond.snapshot(tmp_path,NOW)["revision"]==rev

def test_generation_reset_refuses_remote_overwrite(tmp_path):
    t=ready(tmp_path);old=t.p["generation"]
    (tmp_path/beyond.FILENAME).unlink();s=beyond.snapshot(tmp_path,NOW)
    beyond.apply(tmp_path,{"action":"enable","week":s["week"],"revision":0,"op":"new","enabled":True},NOW)
    assert beyond.snapshot(tmp_path,NOW)["generation"]!=old
    with pytest.raises(ValueError):sync.publish(tmp_path,t,NOW)
    assert t.p["generation"]==old


def test_cursor_write_failure_after_local_apply_replays_idempotently(tmp_path,monkeypatch):
    t=ready(tmp_path);sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    original=sync.atomic_write_bytes
    def fail(*a,**k):raise OSError("synthetic cursor failure")
    monkeypatch.setattr(sync,"atomic_write_bytes",fail)
    with pytest.raises(OSError):sync.reconcile(tmp_path,t,NOW)
    rev=beyond.snapshot(tmp_path,NOW)["revision"]
    assert beyond.snapshot(tmp_path,NOW)["quest"]["status"]=="skipped"
    monkeypatch.setattr(sync,"atomic_write_bytes",original)
    assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="applied"
    assert beyond.snapshot(tmp_path,NOW)["revision"]==rev

def test_self_consistent_unpublished_binding_cannot_apply(tmp_path):
    t=ready(tmp_path)
    altered={**t.p,"actions":["done","skipped"]}
    altered["binding"]=sync.canonical_digest({k:v for k,v in altered.items() if k!="binding"})[:24]
    t.rows=[sync._intent(altered,"skipped")]
    assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="not_applied"
    assert beyond.snapshot(tmp_path,NOW)["quest"] is None


def test_unavailable_state_does_not_consume(tmp_path):
    t=ready(tmp_path);sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    p=tmp_path/beyond.FILENAME;old=p.read_bytes();p.write_bytes(b"corrupt")
    with pytest.raises(ValueError):sync.reconcile(tmp_path,t,NOW)
    assert not (tmp_path/sync.CURSOR).exists() and t.acks==[]
    p.write_bytes(old)
    assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="applied"


def test_unexpected_apply_valueerror_does_not_consume(tmp_path,monkeypatch):
    t=ready(tmp_path);sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    old=beyond.apply
    def fail(*a,**k):raise ValueError("synthetic temporary failure")
    monkeypatch.setattr(beyond,"apply",fail)
    with pytest.raises(ValueError):sync.reconcile(tmp_path,t,NOW)
    assert not (tmp_path/sync.CURSOR).exists() and t.acks==[]
    monkeypatch.setattr(beyond,"apply",old)
    assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="applied"


def test_authority_rollback_and_fake_ack_fail_closed(tmp_path):
    import json
    t=ready(tmp_path);sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    p=tmp_path/beyond.FILENAME;old=p.read_bytes();t.ack_fail=True
    with pytest.raises(OSError):sync.reconcile(tmp_path,t,NOW)
    applied=p.read_bytes();cursor=tmp_path/sync.CURSOR;raw=cursor.read_bytes()
    t.ack_fail=False;p.write_bytes(old)
    with pytest.raises(ValueError):sync.reconcile(tmp_path,t,NOW)
    assert t.acks==[]
    p.write_bytes(applied);d=json.loads(raw);d["acks"][0]["op"]="bw_"+"f"*32;cursor.write_text(json.dumps(d))
    with pytest.raises(ValueError):sync.reconcile(tmp_path,t,NOW)
    assert t.acks==[]
    cursor.write_bytes(raw);assert sync.reconcile(tmp_path,t,NOW)[0]["status"]=="applied"

def test_remote_adapter_honest_queue_and_owner_gate(tmp_path):
    from lifeos import tgbeyond
    t=ready(tmp_path)
    class Api:
        def __init__(self):self.messages=[]
        def send(self,message,buttons=None):self.messages.append((message,buttons))
    api=Api()
    assert tgbeyond.handle_remote(api,"/beyond",t,now=NOW) and api.messages==[]
    assert tgbeyond.handle_remote(api,"/beyond",t,owner_verified=True,now=NOW)
    callback_choice=api.messages[-1][1][0][1]
    assert tgbeyond.handle_remote(api,"/"+callback_choice,t,owner_verified=True,now=NOW)
    assert "queued, awaiting Cockpit confirmation" in api.messages[-1][0]
    assert beyond.snapshot(tmp_path,NOW)["quest"] is None
    t.conflict=True
    # Duplicate durable intent can still be truthfully reported queued.
    assert tgbeyond.handle_remote(api,"/"+callback_choice,t,owner_verified=True,now=NOW)
    assert len(t.rows)==1


def test_applied_receipt_survives_week_rollover_after_cursor_failure(tmp_path,monkeypatch):
    t=ready(tmp_path);sync.queue(t,t.p["binding"],"skipped",owner_verified=True,now=NOW)
    original=sync.atomic_write_bytes
    def fail(*a,**k):raise OSError("temporary cursor failure")
    monkeypatch.setattr(sync,"atomic_write_bytes",fail)
    with pytest.raises(OSError):sync.reconcile(tmp_path,t,NOW)
    monkeypatch.setattr(sync,"atomic_write_bytes",original)
    assert sync.reconcile(tmp_path,t,NOW+dt.timedelta(days=7))[0]["status"]=="applied"