"""Synthetic Windows/POSIX restore transaction acceptance checks."""
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from lifeos import backup, store, verify


def cli(home, *args):
    return subprocess.run([sys.executable, "-m", "lifeos", "--home", str(home), *args],
                          capture_output=True, text=True, timeout=30)


@pytest.fixture
def generations(tmp_path):
    home = tmp_path / "home"
    logs = home / "logs"
    logs.mkdir(parents=True)
    (home / "now.md").write_text("# Synthetic home\n", encoding="utf-8")
    (logs / "ledger.csv").write_text("date,task,model,minutes_saved,note\n2026-01-01,B,fake,0,new\n", encoding="utf-8")
    (logs / "runs.jsonl").write_text(json.dumps({"run_id": "B", "prev_hash": verify.ZERO}) + "\n", encoding="utf-8")
    (logs / "B-only.txt").write_text("new", encoding="utf-8")
    assert cli(home, "backup", "--out", str(tmp_path / "out")).returncode == 0
    folder = next((tmp_path / "out").glob("lifeos-backup-*"))
    (logs / "B-only.txt").unlink()
    (logs / "ledger.csv").write_text("date,task,model,minutes_saved,note\n2026-01-01,A,fake,0,old\n", encoding="utf-8")
    (logs / "runs.jsonl").write_text(json.dumps({"run_id": "A", "prev_hash": verify.ZERO}) + "\n", encoding="utf-8")
    (logs / "A-only.txt").write_text("old", encoding="utf-8")
    return home, folder


def _exit_at(home, folder, count, recover=False):
    # Real CLI handler. Exit from inside publication at a deterministic
    # filesystem step, with no exception unwinding or finally execution.
    code = """
import os, sys
from lifeos import backup
from lifeos.cli import main
real = backup._private_write
n = 0
def stop(path, data, temp_dir):
    global n
    real(path, data, temp_dir)
    n += 1
    if n == int(sys.argv[3]):
        os._exit(79)
backup._private_write = stop
raise SystemExit(main(['--home', sys.argv[1], 'backup'] +
    (['--recover'] if sys.argv[4] == 'recover' else ['--restore', sys.argv[2]])))
"""
    return subprocess.run([sys.executable, "-c", code, str(home), str(folder), str(count),
                           "recover" if recover else "restore"], capture_output=True, timeout=30)


@pytest.mark.parametrize("cut", [1, 2, 3, 4])
def test_hard_exit_and_repeated_recovery(generations, cut):
    home, folder = generations
    logs = home / "logs"
    # Preserve current lock identity even though metadata bytes change.
    inode = (logs / ".store.lock").stat().st_ino
    (logs / ".run.fixture.lock").write_text("persistent lock", encoding="ascii")
    run_inode = (logs / ".run.fixture.lock").stat().st_ino
    old = backup._inventory(home)
    assert _exit_at(home, folder, cut).returncode == 79
    marker = logs / store.RESTORE_MARKER
    assert marker.exists()
    payload = json.loads(marker.read_text())
    aside = home / payload["aside"]
    assert {("logs/" + p.relative_to(aside).as_posix()): backup._sha(p)
            for p in aside.rglob("*") if p.is_file()} == old
    assert cli(home, "verify").returncode != 0
    assert "recovery required" in cli(home, "runs").stderr.lower()
    with pytest.raises(ValueError, match="recovery required"):
        store.append_csv_row(logs / "ledger.csv", ["2026-01-01","NEW","fake","0","must not write"])
    with pytest.raises(ValueError, match="recovery required"):
        store.read_csv_rows(logs / "ledger.csv")
    assert _exit_at(home, folder, 1, recover=True).returncode == 79
    assert marker.exists()
    assert cli(home, "verify").returncode != 0
    assert cli(home, "backup", "--recover").returncode == 0
    assert not marker.exists() and cli(home, "verify").returncode == 0
    assert backup._inventory(home) == json.loads((folder / backup.MANIFEST).read_text())["files"]
    assert (logs / ".store.lock").stat().st_ino == inode
    assert (logs / ".run.fixture.lock").stat().st_ino == run_inode
    assert cli(home, "backup", "--recover").returncode != 0


def test_active_provider_refusal_then_restore(generations, tmp_path):
    home, folder = generations
    ready = tmp_path / "ready"
    finish = tmp_path / "finish"
    code = """
from lifeos import store
from pathlib import Path
import sys, time
home, ready, finish = map(Path, sys.argv[1:])
with store.run_lock(home, 'synthetic-provider'):
    store.append_csv_row(home/'logs'/'ledger.csv', ['2026-01-01','ACK','fake','0','old record'])
    ready.write_text('ready')
    while not finish.exists():
        time.sleep(.02)
"""
    child = subprocess.Popen([sys.executable, "-c", code, str(home), str(ready), str(finish)])
    try:
        until = time.monotonic() + 10
        while not ready.exists() and time.monotonic() < until:
            time.sleep(.03)
        assert ready.exists()
        result = cli(home, "backup", "--restore", str(folder))
        assert result.returncode != 0 and "still active" in result.stderr
        assert not list(home.glob("logs.before-restore-*"))
    finally:
        finish.touch()
        assert child.wait(timeout=10) == 0
    assert cli(home, "backup", "--restore", str(folder)).returncode == 0
    aside = next(home.glob("logs.before-restore-*"))
    assert "ACK" in (aside / "ledger.csv").read_text()
    assert store.append_csv_row(home/"logs"/"ledger.csv", ["2026-01-01","POST","fake","0","new record"])
    assert "POST" in (home/"logs"/"ledger.csv").read_text()


def test_genuine_pending_journal_refused_then_completed(generations, monkeypatch):
    home, folder = generations
    task = home / "tasks" / "T-261201-synthetic.md"
    task.parent.mkdir()
    task.write_text("# task\n")
    rec = dict(run_id="synthetic", date="2026-01-01", command="ask", task_id=task.stem,
               model="fake", budget=6000, full=False, parent_run_id=None, status="ok")
    original = store.atomic_write_bytes
    calls = 0
    def fail(path, data):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise OSError("injected crash")
        original(path, data)
    with monkeypatch.context() as m:
        m.setattr(store, "atomic_write_bytes", fail)
        with pytest.raises(OSError):
            store.record_result(home, task, "fake", "Synthetic", dt.date(2026,1,1), run_record=rec)
    journal = home / "logs" / ".store.journal.json"
    old = journal.read_bytes()
    assert cli(home, "backup", "--restore", str(folder)).returncode != 0
    assert journal.read_bytes() == old
    assert cli(home, "runs").returncode == 0
    assert not journal.exists()
    assert len([r for r in store.read_run_records(home) if r["run_id"] == "synthetic"]) == 1
    assert store.record_result(home, task, "fake", "Synthetic", dt.date(2026,1,1), run_record=rec) is False


def test_source_copy_corruption_and_retry(generations, tmp_path, monkeypatch):
    home, _ = generations
    out = tmp_path / "other"
    real = backup.shutil.copy2
    def bad(src, dest):
        real(src, dest)
        Path(dest).write_bytes(b"corrupted")
    with monkeypatch.context() as m:
        m.setattr(backup.shutil, "copy2", bad)
        with pytest.raises(backup.BackupError, match="differ"):
            backup.make(home, out)
    assert not list(out.iterdir())
    assert backup.check(backup.make(home, out))["ok"]


def test_manifest_alias_and_empty_refused(generations):
    home, folder = generations
    path = folder / backup.MANIFEST
    man = json.loads(path.read_text())
    original = dict(man["files"])
    for files in ({"logs//ledger.csv": original["logs/ledger.csv"]}, {}, {"logs/LEDGER.csv": original["logs/ledger.csv"], **original},
                  {"logs/.STORE.LOCK": original["logs/ledger.csv"]},
                  {"logs/.run.fixture.lock/child": original["logs/ledger.csv"]}):
        man["files"] = files
        path.write_text(json.dumps(man))
        before = backup._inventory(home)
        assert cli(home, "backup", "--check", str(folder)).returncode != 0
        assert cli(home, "backup", "--restore", str(folder)).returncode != 0
        assert before == backup._inventory(home)


def test_swapped_backup_between_manifest_and_copy_refused(generations, monkeypatch):
    home, folder = generations
    real = backup._copy_verified
    def swapped(src, dest, hashes):
        if src == folder:
            (folder / "logs" / "ledger.csv").write_bytes(b"foreign-generation")
        real(src, dest, hashes)
    before = backup._inventory(home)
    monkeypatch.setattr(backup, "_copy_verified", swapped)
    with pytest.raises(backup.BackupError):
        backup.restore(home, folder)
    assert before == backup._inventory(home)
    assert not (home / "logs" / store.RESTORE_MARKER).exists()


def test_same_target_two_publishers(generations, tmp_path):
    home, _ = generations
    other = tmp_path / "otherhome"
    other.mkdir()
    (other/"now.md").write_text("# Synthetic home")
    (other/"logs").mkdir()
    (other/"logs"/"other.txt").write_text("fiction")
    out = tmp_path / "race"
    children = [subprocess.Popen([sys.executable, "-m", "lifeos", "--home", str(h),
                                  "backup", "--out", str(out)], stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE) for h in (home, other)]
    for child in children:
        child.communicate(timeout=30)
    assert sorted(c.returncode for c in children) == [0, 2]
    items = list(out.iterdir())
    assert len(items) == 1 and backup.check(items[0])["ok"]


@pytest.mark.skipif(os.name == "nt", reason="POSIX mode only; Windows ACL review required")
def test_private_stage_from_first_byte(generations, tmp_path, monkeypatch):
    home, _ = generations
    real = backup.shutil.copy2
    def inspect(src, dest):
        stage = next(p for p in Path(dest).parents if p.name.startswith(".backup-incomplete-"))
        assert stage.stat().st_mode & 0o777 == 0o700
        real(src, dest)
    monkeypatch.setattr(backup.shutil, "copy2", inspect)
    folder = backup.make(home, tmp_path / "privacy")
    assert folder.stat().st_mode & 0o777 == 0o700


def test_directory_file_transitions(generations, tmp_path):
    home, folder = generations
    logs = home / "logs"
    (folder / "logs" / "newdir").mkdir()
    (folder / "logs" / "newdir" / "nested.txt").write_text("new nested")
    (folder / "logs" / "oldDir").write_text("now a file")
    manifest = json.loads((folder / backup.MANIFEST).read_text())
    manifest["files"] = backup._inventory(folder)
    (folder / backup.MANIFEST).write_text(json.dumps(manifest))
    (logs / "newdir").write_text("old file")
    (logs / "olddir").mkdir()
    (logs / "olddir" / "oldnested.txt").write_text("old nested")
    assert cli(home, "backup", "--restore", str(folder)).returncode == 0
    assert backup._inventory(home) == manifest["files"]
    assert cli(home, "verify").returncode == 0


def test_cli_reader_and_writer_wait_during_publication(generations, tmp_path):
    home, folder = generations
    ready = tmp_path / "publishing"
    proceed = tmp_path / "proceed"
    restore_code = """
import sys, time, datetime
from pathlib import Path
from lifeos import backup
from lifeos.cli import main
real = backup._private_write
def paused(path, data, temp_dir):
    real(path, data, temp_dir)
    if path.name == "B-only.txt":
        Path(sys.argv[3]).touch()
        until = time.monotonic() + 30
        while not Path(sys.argv[4]).exists() and time.monotonic() < until:
            time.sleep(.02)
        assert Path(sys.argv[4]).exists()
backup._private_write = paused
restore = backup.restore
backup.restore = lambda home, folder: restore(home, folder, now=datetime.datetime(2026,1,1,1,1,1))
raise SystemExit(main(['--home', sys.argv[1], 'backup','--restore',sys.argv[2]]))
"""
    contender_code = """
import sys, datetime
from contextlib import contextmanager
from pathlib import Path
from lifeos import store, backup
from lifeos.cli import main
original = store._advisory_lock_file
@contextmanager
def signaled(path, *args, **kwargs):
    if Path(path).name == '.store.lock':
        Path(sys.argv[2]).touch()
    with original(path, *args, **kwargs):
        yield
store._advisory_lock_file = signaled
restore = backup.restore
backup.restore = lambda home, folder: restore(home, folder, now=datetime.datetime(2026,1,1,1,1,1))
raise SystemExit(main(['--home',sys.argv[1],*sys.argv[3:]]))
"""
    def wait_for(path):
        until = time.monotonic() + 10
        while not path.exists() and time.monotonic() < until:
            time.sleep(.02)
        assert path.exists()
    first = subprocess.Popen([sys.executable, "-c", restore_code, str(home), str(folder), str(ready), str(proceed)],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    children = []
    try:
        wait_for(ready)
        operations = [
            ["verify"],
            ["log","ledger","--task","AFTER","--model","fake","--minutes","1","--note","fiction","--date","2026-01-01"],
            ["backup","--restore",str(folder)],
        ]
        for i, args in enumerate(operations):
            signal = tmp_path / f"started-{i}"
            child = subprocess.Popen([sys.executable,"-c",contender_code,str(home),str(signal),*args],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            children.append(child)
        for i, child in enumerate(children):
            wait_for(tmp_path / f"started-{i}")
            assert child.poll() is None
    finally:
        proceed.touch()
        first.communicate(timeout=30)
        for child in children:
            child.communicate(timeout=30)
    assert first.returncode == 0
    assert children[0].returncode == children[1].returncode == 0
    assert children[2].returncode != 0
    assert "AFTER" in (home/"logs"/"ledger.csv").read_text()
    assert "A," in (home/"logs.before-restore-20260101-010101"/"ledger.csv").read_text()
    assert cli(home,"verify").returncode == 0


def test_recovery_refuses_damaged_stage_until_repaired(generations):
    home, folder = generations
    assert _exit_at(home, folder, 1).returncode == 79
    marker = home/"logs"/store.RESTORE_MARKER
    stage = home/json.loads(marker.read_text())["stage"]
    path = stage/"logs"/"ledger.csv"
    path.write_bytes(b"synthetic damage")
    assert cli(home,"backup","--recover").returncode != 0
    assert marker.exists() and cli(home,"verify").returncode != 0
    path.write_bytes((folder/"logs"/"ledger.csv").read_bytes())
    assert cli(home,"backup","--recover").returncode == 0
    assert backup._inventory(home) == json.loads((folder/backup.MANIFEST).read_text())["files"]


def test_pre_marker_failure_changes_no_live_data(generations, monkeypatch):
    home, folder = generations
    data = backup._inventory(home)
    def fail_before_marker(path, bytes_, temp_dir):
        raise OSError("injected marker write failure")
    monkeypatch.setattr(backup,"_private_write",fail_before_marker)
    with pytest.raises(OSError,match="injected marker"):
        backup.restore(home,folder)
    assert backup._inventory(home) == data
    assert not (home/"logs"/store.RESTORE_MARKER).exists()
    assert cli(home,"verify").returncode == 0


def test_manifest_file_cannot_bypass_live_verify_lock(generations):
    home, folder = generations
    (home / "now.md").unlink()
    (home / backup.MANIFEST).write_text("{}")
    with store.store_lock(home, allow_restore=True):
        (home / "logs" / store.RESTORE_MARKER).write_text("{}")
    with pytest.raises(ValueError, match="recovery required"):
        verify.verify_chain(home)
    assert backup.check(folder, anchor=backup.check(folder)["head"])["ok"]
    assert not backup.check(folder, anchor="f"*64)["ok"]
    assert not (folder / "logs" / ".store.lock").exists()


def test_noncanonical_runtime_directory_refused(generations):
    home, folder = generations
    bad = home / "logs" / ".run.fixture.lock"
    bad.mkdir()
    before = (home / "logs" / "ledger.csv").read_bytes()
    with pytest.raises(backup.BackupError, match="noncanonical runtime"):
        backup.restore(home, folder)
    assert (home / "logs" / "ledger.csv").read_bytes() == before
    assert not (home / "logs" / store.RESTORE_MARKER).exists()


def test_locked_verify_helper_requires_actual_live_lock(generations):
    home, folder = generations
    with pytest.raises(verify.SealError, match="requires the store lock"):
        verify.verify_locked_chain(home)
    with pytest.raises(verify.SealError, match="live store lock"):
        verify.verify_snapshot_chain(home)
    with store.store_lock(home):
        assert verify.verify_locked_chain(home)["ok"]
    assert backup.check(folder)["ok"]


def test_logless_optional_run_record_does_not_save_data(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    assert store.append_run_record(home, {"run_id": "fictional", "status": "ok"}) is None
    assert (home / "logs" / ".store.lock").exists()
    assert not (home / "logs" / "runs.jsonl").exists()


@pytest.mark.skipif(os.name != "nt", reason="Native case-insensitive Windows fixture")
def test_windows_case_equivalent_csv_paths_refuse_pending(generations):
    home, folder = generations
    if not (home / "LOGS").samefile(home / "logs"):
        pytest.skip("Case-sensitive logs directory")
    assert _exit_at(home, folder, 2).returncode == 79
    before = backup._inventory(home)
    for spelling in ("logs", "LOGS", "LoGs"):
        base = home / spelling
        with pytest.raises(ValueError, match="recovery required"):
            store.read_csv_rows(base / "ledger.csv")
        with pytest.raises(ValueError, match="recovery required"):
            store.append_csv_row(base / "ledger.csv", ["2026-01-01","BAD","fake","0","fiction"])
        with pytest.raises(ValueError, match="recovery required"):
            store.append_csv_row_creating(base / "new.csv", ["id"], ["fiction"])
        with pytest.raises(ValueError, match="recovery required"):
            store.append_proof_row(base / "proofs.csv", "2026-01-01","study","fiction","https://example.org")
    assert backup._inventory(home) == before
    assert cli(home, "backup", "--recover").returncode == 0


@pytest.mark.skipif(os.name != "nt", reason="Native case-insensitive Windows Fixture")
def test_windows_case_equivalent_csv_paths_serialize(generations, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    home, _ = generations
    if not (home / "LOGS").samefile(home / "logs"):
        pytest.skip("Case-sensitive logs directory")
    attempted = Event()
    def writer():
        attempted.set()
        return store.append_csv_row(home/"LOGS"/"ledger.csv", ["2026-01-01","AFTER","fake","0","fiction"])
    with ThreadPoolExecutor(max_workers=1) as pool:
        with store.store_lock(home):
            future = pool.submit(writer)
            assert attempted.wait(2)
            time.sleep(.1)
            assert not future.done()
        assert future.result(timeout=3)
    assert any(r["task"] == "AFTER" for r in store.read_csv_rows(home/"LoGs"/"ledger.csv"))
    generic = tmp_path / "generic.csv"
    assert store.append_csv_row_creating(generic, ["id"], ["fiction"])
    assert store.read_csv_rows(generic) == [{"id": "fiction"}]
    assert not (tmp_path / "logs").exists()


def test_recovery_rejects_malformed_marker_and_missing_or_damaged_retention(generations):
    home, folder = generations
    assert _exit_at(home, folder, 1).returncode == 79
    marker = home/"logs"/store.RESTORE_MARKER
    original = json.loads(marker.read_text())
    aside = home / original["aside"]
    stamp = aside.name.removeprefix("logs.before-restore-")
    sidecar = home / f".restore-retained-manifest-{stamp}.json"
    data = backup._inventory(home)
    for bad in ([], 1, {k:v for k,v in original.items() if k != "old_files"},
                {k:v for k,v in original.items() if k != "aside"},
                {**original,"old_files":[]}, {**original,"aside":None},
                {**original,"manifest":[]}, {**original,"aside":"logs.before-restore-20000101-000000"}):
        marker.write_text(json.dumps(bad))
        result = cli(home,"backup","--recover")
        assert result.returncode != 0 and "Traceback" not in result.stderr
        assert marker.exists() and backup._inventory(home) == data
    marker.write_text(json.dumps(original))
    retained = aside/"A-only.txt"
    old = retained.read_bytes()
    retained.unlink()
    assert cli(home,"backup","--recover").returncode != 0
    assert marker.exists() and backup._inventory(home) == data
    retained.write_bytes(b"damage")
    assert cli(home,"backup","--recover").returncode != 0
    assert marker.exists() and backup._inventory(home) == data
    retained.write_bytes(old)
    manifest = sidecar.read_bytes()
    sidecar.write_text("{}")
    assert cli(home,"backup","--recover").returncode != 0
    assert marker.exists() and backup._inventory(home) == data
    sidecar.write_bytes(manifest)
    assert cli(home,"backup","--recover").returncode == 0
    assert not marker.exists() and aside.is_dir()


def test_recovery_fresh_home_has_no_fake_retained_generation(generations,tmp_path):
    _, folder = generations
    fresh = tmp_path/"fresh"
    fresh.mkdir()
    (fresh/"now.md").write_text("# fresh synthetic")
    assert _exit_at(fresh, folder, 1).returncode == 79
    marker = fresh/"logs"/store.RESTORE_MARKER
    payload = json.loads(marker.read_text())
    assert payload["aside"] is None and payload["old_files"] == {}
    assert cli(fresh,"backup","--recover").returncode == 0
    assert not marker.exists()
    assert not list(fresh.glob("logs.before-restore-*"))
    assert backup._inventory(fresh) == backup._read_manifest(folder)["files"]


def test_legacy_verify_on_backup_refuses_without_invalidating_it(generations):
    home, folder = generations
    checked = backup.check(folder)
    assert checked["ok"]
    before = backup._inventory(folder,runtime=True)
    with pytest.raises(ValueError, match="backup.check"):
        verify.verify_chain(folder,checked["head"])
    assert backup._inventory(folder,runtime=True)==before
    assert backup.check(folder,anchor=checked["head"])["ok"]
    assert cli(home,"backup","--restore",str(folder)).returncode == 0


@pytest.mark.skipif(os.name != "nt", reason="Native Windows read-only attribute")
def test_windows_readonly_old_and_replaced_files_recover(generations):
    import stat
    home, folder = generations
    for name in ("A-only.txt","ledger.csv"):
        path = home/"logs"/name
        os.chmod(path,stat.S_IREAD)
        assert not path.stat().st_mode & stat.S_IWRITE
    assert _exit_at(home,folder,1).returncode == 79
    result = cli(home,"backup","--recover")
    assert result.returncode == 0, result.stderr
    assert not (home/"logs"/store.RESTORE_MARKER).exists()
    assert backup._inventory(home)==backup._read_manifest(folder)["files"]
    aside = next(home.glob("logs.before-restore-*"))
    assert (aside/"A-only.txt").read_text()=="old"
    assert "A," in (aside/"ledger.csv").read_text()


def test_same_process_activity_lease_refuses_without_deadlock(generations):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    home, folder = generations
    entered, finish = Event(), Event()
    def active():
        with store.activity(home):
            entered.set()
            assert finish.wait(5)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(active)
        assert entered.wait(2)
        try:
            before=time.monotonic()
            with pytest.raises(ValueError, match="still active"):
                backup.restore(home,folder)
            assert time.monotonic()-before < 3
        finally:
            finish.set()
        future.result(timeout=3)
    assert backup.restore(home,folder).is_dir()
