"""Concurrent writes must not lose or overwrite anything. Made-up data."""
import datetime as dt
import threading

from lifeos import pulse, tasks

DAY = dt.date(2026, 12, 2)


def run_parallel(fn, n=12):
    errors = []
    def wrapped(i):
        try:
            fn(i)
        except Exception as err:  # pragma: no cover - only on failure
            errors.append(err)
    threads = [threading.Thread(target=wrapped, args=(i,)) for i in range(n)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors, errors


def test_same_sentence_tasks_never_overwrite_each_other(tmp_path):
    run_parallel(lambda i: tasks.new_task(tmp_path, "write the report", today=DAY))
    assert len(list((tmp_path / "tasks").glob("T-*.md"))) == 12


def test_pulse_answers_all_land_and_header_is_written_once(tmp_path):
    (tmp_path / "logs").mkdir()
    run_parallel(lambda i: pulse.log_pulse(tmp_path, f"answer {i}", now=dt.datetime(2026, 12, 2, 10, i)))
    text = (tmp_path / "logs" / "pulse.md").read_text(encoding="utf-8")
    assert text.count("# Pulse answers") == 1
    assert all(f"answer {i}" in text for i in range(12))


def test_task_creation_uses_exclusive_create():
    import inspect
    assert '"x"' in inspect.getsource(tasks.new_task) or "'x'" in inspect.getsource(tasks.new_task)
