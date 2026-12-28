"""Synthetic private Git API adapter using a temporary bare Git object store."""
import base64
import datetime as dt
import json
import os
import subprocess

import pytest
from lifeos import beyond, beyondsync as sync, beyondtransport as tx

NOW=dt.datetime(2027,1,4,10,tzinfo=dt.timezone.utc)


class FakeGit:
    def __init__(self, path):
        self.path=path; self.private=True; self.id=42; self.conflict=False; self.patches=[]
        self.git("init","--bare")
        raw=json.dumps({"schema":1,"projection":None,"intents":[],"acks":[],"ack_prefix":sync.canonical_digest([])}).encode()
        blob=self.git("hash-object","-w","--stdin",inp=raw)
        tree=self.git("mktree",inp=f"100644 blob {blob}\t{tx.FILE}\n".encode())
        head=self.git("commit-tree",tree,"-m","Synthetic bootstrap")
        self.git("update-ref",tx.REF,head)

    def git(self,*args,inp=None):
        env={**os.environ,"GIT_AUTHOR_NAME":"Synthetic","GIT_AUTHOR_EMAIL":"test@example.invalid","GIT_COMMITTER_NAME":"Synthetic","GIT_COMMITTER_EMAIL":"test@example.invalid"}
        return subprocess.check_output(["git","-C",str(self.path),*args],input=inp,env=env,stderr=subprocess.DEVNULL).decode().strip()

    def __call__(self,method,path,payload=None):
        root="repos/example/private"
        assert path==root or path.startswith(root+"/git/")
        if path==root:return {"id":self.id,"private":self.private,"full_name":"example/private","owner":{"login":"example"}}
        suffix=path[len(root):]
        if method=="GET" and suffix=="/git/ref/heads/"+tx.BRANCH:return {"ref":tx.REF,"object":{"type":"commit","sha":self.git("rev-parse",tx.REF)}}
        if method=="GET" and suffix.startswith("/git/commits/"):
            oid=suffix.split("/")[-1];return {"sha":oid,"tree":{"sha":self.git("rev-parse",oid+"^{tree}")},"parents":[{"sha":p} for p in self.git("show","-s","--format=%P",oid).split()]}
        if method=="GET" and suffix.startswith("/git/trees/"):
            oid=suffix.split("/")[-1];entry=self.git("ls-tree","-l",oid);mode,kind,blob,size,name=entry.split(maxsplit=4)
            return {"sha":oid,"truncated":False,"tree":[{"path":name,"type":kind,"mode":mode,"sha":blob,"size":int(size)}]}
        if method=="GET" and suffix.startswith("/git/blobs/"):
            oid=suffix.split("/")[-1];raw=subprocess.check_output(["git","-C",str(self.path),"cat-file","blob",oid]);return {"sha":oid,"encoding":"base64","content":base64.b64encode(raw).decode()}
        if method=="POST" and suffix=="/git/blobs":return {"sha":self.git("hash-object","-w","--stdin",inp=base64.b64decode(payload["content"]))}
        if method=="POST" and suffix=="/git/trees":
            e=payload["tree"][0];assert e["path"]==tx.FILE
            return {"sha":self.git("mktree",inp=f"100644 blob {e['sha']}\t{tx.FILE}\n".encode())}
        if method=="POST" and suffix=="/git/commits":
            assert payload["author"]["email"]=="portfolio-maintenance@example.invalid"
            return {"sha":self.git("commit-tree",payload["tree"],"-p",payload["parents"][0],"-m",payload["message"])}
        if method=="PATCH" and suffix=="/git/refs/heads/"+tx.BRANCH:
            assert payload["force"] is False
            head=self.git("rev-parse",tx.REF);new=payload["sha"]
            if self.conflict or self.git("show","-s","--format=%P",new)!=head:raise OSError("Synthetic non-fast-forward rejection")
            self.git("update-ref",tx.REF,new,head);self.patches.append((head,new))
            return {"ref":tx.REF,"object":{"sha":new}}
        raise AssertionError((method,suffix))


def test_exact_private_single_tree_cas(tmp_path):
    bare=tmp_path/"bare.git";bare.mkdir();g=FakeGit(bare)
    t=tx.PrivateGitTransport("example/private",42,api=g)
    home=tmp_path/"authority";home.mkdir();s=beyond.snapshot(home,NOW)
    beyond.apply(home,{"action":"enable","week":s["week"],"revision":0,"op":"on","enabled":True},NOW)
    assert sync.publish(home,t,NOW)
    v,p=t.read_projection();assert set(p)=={"schema","generation","week","revision","actions","binding"}
    q=sync.queue(t,p["binding"],"skipped",owner_verified=True,now=NOW)
    assert q["status"]=="queued" and beyond.snapshot(home,NOW)["quest"] is None
    assert sync.reconcile(home,t,NOW)[0]["status"]=="applied"
    head,doc=t._read();assert doc["acks"]==[{"op":q["op"],"status":"applied"}]
    assert all(g.git("show","-s","--format=%P",new)==old for old,new in g.patches)
    assert g.git("ls-tree","--name-only",head)==tx.FILE
    assert len(g.patches)==4


def test_private_id_conflict_and_no_force(tmp_path):
    bare=tmp_path/"bare.git";bare.mkdir();g=FakeGit(bare);t=tx.PrivateGitTransport("example/private",42,api=g)
    g.private=False
    with pytest.raises(ValueError):t.read_projection()
    g.private=True;g.id=99
    with pytest.raises(ValueError):t.read_projection()
    g.id=42;home=tmp_path/"authority";home.mkdir();s=beyond.snapshot(home,NOW)
    beyond.apply(home,{"action":"enable","week":s["week"],"revision":0,"op":"on","enabled":True},NOW)
    before=g.git("rev-parse",tx.REF);g.conflict=True
    with pytest.raises(OSError):sync.publish(home,t,NOW)
    assert g.git("rev-parse",tx.REF)==before and not g.patches


def test_production_adapter_uses_explicit_github_client_boundary(monkeypatch):
    from lifeos import remindcloud
    calls = []
    def fake_run(args, **kw):
        calls.append((args, kw))
        return '{"private": true}'
    monkeypatch.setattr(remindcloud, "_run", fake_run)
    assert tx._api("GET", "repos/example/private") == {"private": True}
    assert calls == [(["gh", "api", "repos/example/private", "--method", "GET"], {"payload": None})]
    calls.clear()
    for method, path in [("DELETE", "repos/example/private"), ("GET", "https://example.invalid")]:
        with pytest.raises(ValueError):
            remindcloud.github_api_raw(method, path)
    assert not calls