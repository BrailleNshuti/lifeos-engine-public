"""Two taps at once must not lose lines: the private write paths are serialised and atomic."""
import threading

from lifeos import privatewrite


def test_parallel_captures_and_goals_keep_every_line(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "goals.md").write_text("# Goals\n\n## Existing goal\n", encoding="utf-8")
    errors = []

    def cap(i):
        try:
            privatewrite.WRITES["/api/capture"](tmp_path, {"action": "add", "kind": "idea", "text": f"idea {i}"})
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    def goal(i):
        try:
            privatewrite.WRITES["/api/goals/edit"](tmp_path, {"action": "add", "title": f"goal {i}", "why": ""})
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=cap, args=(i,)) for i in range(12)] + [threading.Thread(target=goal, args=(i,)) for i in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors, errors
    text = (tmp_path / "captures.md").read_text(encoding="utf-8")
    assert all(f"idea {i}" in text for i in range(12))
    goals = (tmp_path / "goals.md").read_text(encoding="utf-8")
    assert "Existing goal" in goals and all(f"goal {i}" in goals for i in range(5))
