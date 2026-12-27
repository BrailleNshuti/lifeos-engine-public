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