"""Render the existing Telegram task without asking, grading, or revealing its answer."""
import hashlib
import json
import re
from pathlib import Path

from . import choices, sqldrill, writing


def fingerprint(task):
    return hashlib.sha256(json.dumps(task, sort_keys=True).encode()).hexdigest()


def rubric_tasks(home):
    return [task for path in sorted((Path(home) / "plan" / "rubrics").glob("*.md"))
            for task in writing.parse(path.read_text(encoding="utf-8-sig"))]


def written_task(home, drill):
    tasks = rubric_tasks(home)
    i = drill.get("i")
    if type(i) is not int or not 0 <= i < len(tasks):
        return None
    task = tasks[i]
    if drill.get("fingerprint") and fingerprint(task) != drill["fingerprint"]:
        return None
    if drill.get("teachback"):
        concepts = [c for c in task["concepts"] if fingerprint(c) == drill["teachback"]]
        return {**task, "concepts": concepts} if concepts else None
    return task


def sql_prompt(task):
    return (f"SQL task ({task['points']} points): {task['text']}\n\n{sqldrill.show(task)}"
            "\n\nReply with your SQL (several statements are fine).")


def written_prompt(task, teachback=False):
    if teachback:
        return f"Teach-back: Explain {task['concepts'][0]['label']} in four sentences."
    return f"Written task ({task['points']:g} points): {task['task']}\n\nReply in full sentences."


def resend(home, api, pending, drill, rnd, lookup, send_question):
    if drill:
        if drill["t"] == "sqlask" and type(drill.get("seed")) is int:
            task = sqldrill.task_from(drill["seed"])
            if fingerprint(task) == drill.get("fingerprint"):
                api.send("Still open · SQL practice\n\n" + sql_prompt(task))
                return
        if drill["t"] == "writeask" and drill.get("fingerprint"):
            task = written_task(home, drill)
            if task:
                api.send("Still open · Written practice\n\n" + written_prompt(task, bool(drill.get("teachback"))))
                return
        api.send("I can’t verify the original task. Nothing was changed. Use /skip to close it before starting a fresh task.")
        return
    if not pending:
        api.send("No practice is open. Nothing was started. Use /round for a quiz, /sql for SQL, or /write for written practice.")
        return
    question = lookup(home, pending["qid"])
    if question is None or fingerprint(question) != pending.get("fingerprint"):
        api.send("I can’t verify the original question or it is no longer available. Nothing was changed. Use /skip to close it.")
        return
    send_question(api, question, rnd["asked"] if rnd else None, rnd["size"] if rnd else None,
                  lead="Still open · Reply to this same question.", salt=pending.get("ask_id", pending["at"]))


def studycard_block(pending, drill, rnd):
    """What keeps /studycard from opening, named so you know what to close: a task first, then a round, then a question."""
    if drill:
        return "Open SQL task. Send your SQL or /skip." if drill["t"] == "sqlask" else "Open written task. Send your answer or /skip."
    if rnd:
        return "A round is running. Finish it or send /skip."
    return "Open quiz question. Answer it or send /skip." if pending else ""


def no_card_text(topic):
    return f"No verified Study card yet for {topic}. Use /round or /concept." if topic else "No verified Study card yet. Use /round or /concept."


def pick_scope(text, pending, askref, ref):
    pick = re.fullmatch(r"/pick (?:(\S{1,80}) )?(\d)", text)
    salt = pending.get("ask_id", pending["at"]) if pending else ""
    refs = {askref(pending["qid"], salt)} if pending else set()
    if pending and "ask_id" not in pending:
        refs.add(ref(pending["qid"]))  # transition: legacy open question, not a freshly issued one
    return pick, salt, refs


def exact_machine_pick(home, pending, pick, salt, now, events, askref, lookup):
    """Only exempt a current, version-bound, real selectable callback from the raw privacy scan."""
    generated = r"[a-f0-9]{12}4[a-f0-9]{3}[89ab][a-f0-9]{15}"  # UUID4 as emitted by _record_question
    if (not pending or not pick or not re.fullmatch(generated, str(pending.get("ask_id", "")))
            or pick.group(1) != askref(pending["qid"], salt) or pick.group(2) not in "12345678"):
        return False
    question = lookup(home, pending["qid"], now.date(), events)
    if not question or pending.get("fingerprint") != fingerprint(question):
        return False
    num = int(pick.group(2))
    return 1 <= (num - 4 if num > 4 else num) <= len(choices.options(question, salt))


def private_option(api, text, scan_text, private_patterns):
    # Opaque callback metadata is not the answer. Scan the actual value that would be persisted.
    if not scan_text(text, private_patterns(), allow_mark=False):
        return False
    api.send("Not saved: that looks too long or private. Send a short answer.")
    return True
