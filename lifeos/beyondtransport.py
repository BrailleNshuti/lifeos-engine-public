"""One private Git branch CAS for generic Beyond metadata. No deployment/bootstrap.

The caller must explicitly supply the verified repository name and numeric ID.
All operations use one document and exact HEAD commit; never rebase stale data.
"""
import base64
import datetime as dt
import hashlib
import json
import re

from . import beyond, beyondsync as sync, remindcloud

BRANCH = "telegram-beyond"
REF = "refs/heads/" + BRANCH
FILE = "beyond-sync.json"
MAX_DOC = 160_000
IDENTITY = {"name": "AI-assisted maintenance", "email": "portfolio-maintenance@example.invalid"}


def _oid(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40}", value):
        raise ValueError("Invalid object reference.")
    return value


def _api(method, path, payload=None):  # production call only after explicit configuration
    args = ["gh", "api", path, "--method", method]
    if payload is not None:
        args += ["--input", "-"]
    raw = remindcloud._run(args, payload=json.dumps(payload) if payload is not None else None)
    return json.loads(raw, object_pairs_hook=beyond._unique_pairs)


def _doc(data):
    if not isinstance(data, dict) or set(data) != {"schema", "projection", "intents", "acks", "ack_prefix"} or type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("Invalid generic branch document.")
    if data["projection"] is not None:
        sync._validate_projection(data["projection"])
    sync._validate_rows(data["intents"])
    acks = data["acks"]
    if (not isinstance(acks, list) or len(acks) > len(data["intents"])
            or any(not isinstance(a, dict) or set(a) != {"op", "status"} or a["status"] not in ("applied", "not_applied") for a in acks)
            or [a["op"] for a in acks] != [r["op"] for r in data["intents"][:len(acks)]]
            or data["ack_prefix"] != sync._digest(data["intents"][:len(acks)])):
        raise ValueError("Invalid generic branch acknowledgment.")
    return data


class PrivateGitTransport:
    def __init__(self, repo, repo_id, *, api=None):
        if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or type(repo_id) is not int or repo_id <= 0:
            raise ValueError("Provide the exact private repository and ID.")
        self.repo, self.repo_id, self.api = repo, repo_id, api or _api
        self.root = "repos/" + repo

    def verify_private(self):
        meta = self.api("GET", self.root)
        return (meta.get("id") == self.repo_id and meta.get("private") is True
                and meta.get("full_name", "").casefold() == self.repo.casefold()
                and (meta.get("owner") or {}).get("login", "").casefold() == self.repo.split("/")[0].casefold())

    def _checked(self):
        if not self.verify_private():
            raise ValueError("Exact private repository identity required.")

    def _head(self):
        self._checked()
        row = self.api("GET", self.root + "/git/ref/heads/" + BRANCH)
        if row.get("ref") != REF or (row.get("object") or {}).get("type") != "commit":
            raise ValueError("Unexpected generic branch reference.")
        return _oid(row["object"]["sha"])

    def _read(self):
        head = self._head()
        self._checked()
        commit = self.api("GET", self.root + "/git/commits/" + head)
        if commit.get("sha") != head:
            raise ValueError("Unexpected generic branch commit.")
        tree = _oid(commit["tree"]["sha"])
        self._checked()
        listing = self.api("GET", self.root + "/git/trees/" + tree)
        entries = listing.get("tree")
        if listing.get("sha") != tree or listing.get("truncated") is not False or not isinstance(entries, list) or len(entries) != 1:
            raise ValueError("Generic branch must contain exactly one metadata file.")
        ent = entries[0]
        if ent.get("path") != FILE or ent.get("type") != "blob" or ent.get("mode") != "100644" or type(ent.get("size")) is not int or not 1 <= ent["size"] <= MAX_DOC:
            raise ValueError("Unexpected generic branch file.")
        oid = _oid(ent["sha"])
        self._checked()
        blob = self.api("GET", self.root + "/git/blobs/" + oid)
        if blob.get("sha") != oid or blob.get("encoding") != "base64" or not isinstance(blob.get("content"), str):
            raise ValueError("Unexpected generic branch blob.")
        raw = base64.b64decode("".join(blob["content"].split()), validate=True)
        if len(raw) != ent["size"] or len(raw) > MAX_DOC or hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() != oid:
            raise ValueError("Generic branch blob integrity failed.")
        return head, _doc(json.loads(raw, object_pairs_hook=beyond._unique_pairs))

    def _write(self, expected, data):
        _doc(data)
        if self._head() != expected:
            return False
        raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
        if len(raw) > MAX_DOC:
            raise ValueError("Generic metadata is too large.")
        self._checked()
        blob = _oid(self.api("POST", self.root + "/git/blobs", {"content": base64.b64encode(raw).decode(), "encoding": "base64"})["sha"])
        if blob != hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest():
            raise ValueError("Generic write blob integrity failed.")
        self._checked()
        tree = _oid(self.api("POST", self.root + "/git/trees", {"tree": [{"path": FILE, "mode": "100644", "type": "blob", "sha": blob}]})["sha"])
        self._checked()
        who = {**IDENTITY, "date": dt.datetime.now(dt.timezone.utc).isoformat()}
        commit = _oid(self.api("POST", self.root + "/git/commits", {"message": "Update generic private Beyond metadata", "tree": tree,
                                                                    "parents": [expected], "author": who, "committer": who})["sha"])
        self._checked()
        created = self.api("GET", self.root + "/git/commits/" + commit)
        if created.get("sha") != commit or (created.get("tree") or {}).get("sha") != tree or [p.get("sha") for p in created.get("parents", [])] != [expected]:
            raise ValueError("Generic commit parent/tree verification failed.")
        if self._head() != expected:
            return False
        self._checked()
        # GitHub's non-force ref update is the CAS: parent is the exact read HEAD.
        result = self.api("PATCH", self.root + "/git/refs/heads/" + BRANCH, {"sha": commit, "force": False})
        if result.get("ref") != REF or (result.get("object") or {}).get("sha") != commit:
            raise OSError("Generic branch update was not confirmed.")
        confirmed_head, confirmed_data = self._read()
        if confirmed_head != commit or confirmed_data != data:
            raise OSError("Generic branch durability could not be confirmed; refresh.")
        return True

    def read_projection(self):
        head, data = self._read()
        return head, data["projection"]

    def read_intents(self):
        head, data = self._read()
        return head, data["intents"]

    def cas_projection(self, version, p):
        head, data = self._read()
        if head != version:
            return False
        data["projection"] = sync._validate_projection(p)
        return self._write(head, data)

    def cas_append(self, version, row, expected_projection_version):
        head, data = self._read()
        if head != version or head != expected_projection_version:
            return False
        row = sync._validate_intent(row)
        if row["binding"] != (data["projection"] or {}).get("binding") or row in data["intents"]:
            return False
        data["intents"].append(row)
        return self._write(head, data)

    def publish_ack(self, prefix, acks):
        head, data = self._read()
        if data["acks"] != acks[:len(data["acks"])] or prefix != sync._digest(data["intents"][:len(acks)]):
            return False
        if data["acks"] == acks and data["ack_prefix"] == prefix:
            return True
        data["acks"], data["ack_prefix"] = acks, prefix
        return self._write(head, data)


def main():  # explicit operator invocation only, never automatic
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", required=True, type=Path)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--repo-id", required=True, type=int)
    parser.add_argument("--action", choices=("publish", "reconcile"), required=True)
    parser.add_argument("--confirm-private-transport", action="store_true", required=True)
    args = parser.parse_args()
    try:
        home = beyond._authority_home(args.home)
        t = PrivateGitTransport(args.repo, args.repo_id)
        if args.action == "publish":
            sync.publish(home, t)
        else:
            sync.reconcile(home, t)
    except (ValueError, OSError, KeyError, TypeError):
        parser.exit(1, "Private Beyond synchronization was not confirmed. No local content reported.\n")
    print("Generic private Beyond operation confirmed.")


if __name__ == "__main__":
    main()