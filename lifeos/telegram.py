"""lifeos telegram: an hourly question on your phone, graded answers, morning plans and an evening summary.

`tick` is meant to run every hour (a scheduled job). Each run reads your replies since last time, grades them, sends the
correction when you were wrong, sends the next question, and on fixed hours the morning plan, the top three and the
evening summary. Everything is appended to `logs/hourly.jsonl`; replies that look private are refused before saving.
Only your own chat id is answered. The bot token is read from the environment, never from a file."""
import datetime as dt
import hashlib
import json
import os
import re
import uuid
import urllib.parse
import urllib.request
from pathlib import Path

from . import answercheck, applications, choices, coveredrecall, daily, eventlog, examday, focus, forge, hourlesson, lessonplan, lowblock, mastery, remindcloud, remindsend, skillproof, sqldrill, study, tgcalc, tgkeep, tglesson, tgprep, tgreceipt, tgresume, tgstyle, writing, yieldplan
from .quizbank import BANK, find_question, load_bank  # noqa: F401  (the bank lives in quizbank; telegram keeps the names)
from .dayview import day_view
from .tgtext import due_lines as _due_lines, plan_text as _plan_text, top3_text as _top3_text  # noqa: F401  (the plan text lives in tgtext)
from .guard import private_patterns, scan_text
from .store import store_lock

FIRST_HOUR, LAST_HOUR = 7, 21
MORNING_HOUR, TOP3_HOUR, EVENING_HOUR = 6, 9, 22
MAX_ANSWER = 200
QUOTES = (
    "Proof or it didn't happen. Today you made some.", "Small steps every day beat big plans once a month.",
    "You do not have to feel ready. You have to start.", "What you repeat, you become.",
    "A wrong answer today is a right answer next week.", "Discipline is remembering what you want.",
    "One more hour than yesterday is how it is built.",
)


def _path(home):
    return Path(home) / "logs" / "hourly.jsonl"


def read_events(home):
    out = []
    for raw in eventlog.lines(home):
        try:
            out.append(json.loads(raw))
        except ValueError:
            continue
    return out


_add = tgreceipt.append


def _lookup_question(home, qid, today=None, events=None):
    if coveredrecall.enabled(home) and str(qid).startswith(("l:", "p:")):
        pool = coveredrecall.questions(home, today or dt.date.today(), read_events(home) if events is None else events)
        return next(({k: v for k, v in q.items() if k != "date"} for q in pool if q["qid"] == qid), None)
    if str(qid).startswith("study:"):
        return next((q for q in study.telegram_cards(home) if q["qid"] == qid), None)
    return find_question(home, qid)


def _norm(text):
    return " ".join(str(text).lower().strip(" .!?").split())


def _shown(question):
    """The first right answer with its own capitals and units, for display."""
    return (question.get("shown") or question["answers"])[0]


def _literal(text):
    """Case and spacing folded; a trailing SQL statement end (`;`) is not part of the answer. Other punctuation stays."""
    return " ".join(str(text).casefold().split()).rstrip(";").rstrip()


def _ref(qid):
    """The id a button carries (Telegram allows 64 bytes): the id itself when short, otherwise a short hash."""
    qid = str(qid)
    return qid if re.fullmatch(r"[A-Za-z0-9_.-]{1,30}", qid) else "q" + hashlib.sha1(qid.encode()).hexdigest()[:10]


def _askref(qid, salt=""):
    """Button id for one ask: the question id plus an ask-token hash (or a legacy timestamp hash), so a button on an older message of a
    re-asked question cannot be graded against the new option order."""
    return f"{_ref(qid)}:{hashlib.sha1(str(salt).encode()).hexdigest()[:12 if len(str(salt)) == 32 else 4]}"


def _tap_right(question, option):
    """A tapped option is right only when it is the option that holds the answer, not when a near-equal wrong option matches the fuzzy check."""
    return " ".join(str(option).lower().split()) == " ".join(str(question["answers"][0]).lower().split())


def _is_right(question, answer):
    if not any(answercheck.says(answer, a) for a in question["answers"]):
        return False
    named = sum(1 for o in choices.options(question) if answercheck.says(answer, o))
    return named < 2  # an answer that names several options is a list, not an answer


def _pending(events):
    """The last question asked that has not been answered yet, as its asked-event."""
    pending = None
    for e in events:
        if e["t"] == "asked":
            pending = e
        elif e["t"] in ("answered", "skipped") and pending and e["qid"] == pending["qid"]:
            pending = None
    return pending


def _due_lesson(home, count, today, topic, exclude=()):
    """A lesson question whose turn has come (1, 3, 7, 21 days after its lesson); oldest lesson first; never a paused topic."""
    off = lowblock.paused(home, today)
    due = [q for q in daily.questions(home) if topic in (None, q["topic"]) and q["qid"] not in exclude and q["topic"] not in off
           and count.get(q["qid"], 0) < len(daily.INTERVALS)
           and (today - q["date"]).days >= daily.INTERVALS[count.get(q["qid"], 0)]]
    return min(due, key=lambda q: (q["date"], q["qid"]), default=None)


COOLDOWN = 3  # a missed question waits for this many other asks before it comes back


def _next_question(home, events, topic=None, today=None, mc=False, exclude=()):
    off = lowblock.paused(home, today or dt.date.today())
    bank = [q for q in load_bank(home) if topic in (None, q["topic"]) and q["qid"] not in exclude and q["topic"] not in off]
    if mc:
        bank = [q for q in bank if choices.options(q)] or bank
    last, count, attempts = {}, {}, {}
    for e in events:
        if e["t"] == "answered":
            last[e["qid"]] = e["ok"]
            attempts[e["qid"]] = attempts.get(e["qid"], 0) + 1
        if e["t"] == "asked":
            count[e["qid"]] = count.get(e["qid"], 0) + 1
    # A first delivery earns breathing room before the next reminder, not mastery.
    # Repeated unanswered deliveries never move a question to a longer interval.
    review_steps = {qid: max(attempts.get(qid, 0), 1) for qid in count}
    review_steps.update({qid: n for qid, n in attempts.items() if n > 0})
    due = _due_lesson(home, review_steps, today or dt.date.today(), topic, exclude)
    if due and (not mc or choices.options(due)):
        return {k: v for k, v in due.items() if k != "date"}
    recent = {e["qid"] for e in [e for e in events if e["t"] == "asked"][-COOLDOWN:]}
    wrong = [q for q in bank if last.get(q["qid"]) is False and q["qid"] not in recent]
    if wrong:
        return wrong[0]
    return min(bank, key=lambda q: count.get(q["qid"], 0), default=None)


def _focus_topic(home, today):
    """The topic focus picks from life/exams.md among topics that have questions, or None (no file)."""
    topics = {q["topic"] for q in load_bank(home)} - lowblock.paused(home, today)
    return focus.pick_topic(home, today, extra_topics=sorted(topics), only=topics)


def _question_message(question, i=None, n=None, salt=""):
    """The text of a question, and its buttons: A-D when it has three written wrong options, plus Hint and Skip in a round."""
    text = f"{tgstyle.header(question['topic'], i, n)}\n{question['question']}"
    if str(question.get("qid", "")).startswith("h"):
        text += "\nCourse evidence unverified. Check the answer against your notes."
    opts = choices.options(question, salt)
    if not opts:
        return text, None
    text += "\n" + "\n".join(f"{letter}) {option}" for letter, option in zip(choices.LETTERS, opts)) + "\nTap a letter (A✓ to D✓ if you are sure) or type your answer."
    ref = _askref(question["qid"], salt) + ":"
    row = [(letter, f"pick:{ref}{n_}") for n_, letter in enumerate(choices.LETTERS, 1)]
    sure = [(f"{letter}✓", f"pick:{ref}{n_ + 4}") for n_, letter in enumerate(choices.LETTERS, 1)]
    return text, [row, sure, [("💡 Hint", "hint"), ("⏭ Skip", "skip")]]


def _send_question(api, question, i=None, n=None, lead="", salt=""):
    text, buttons = _question_message(question, i, n, salt)
    text = lead + "\n\n" + text if lead else text
    api.send(text, buttons=buttons) if buttons else api.send(text)


DRILL_HOURS = 3


def _open_drill(events, pending, now=None):
    """The newest unanswered /sql or /write task, if it was asked after the open quiz question (or no question is open)."""
    drill, at = None, -1
    for i, e in enumerate(events):
        if e["t"] in ("sqlask", "writeask", "calcask"):
            drill, at = e, i
        elif e["t"] in ("sqlmark", "writemark", "calcmark"):
            drill = None
    if drill and now is not None:
        try:
            if now - dt.datetime.fromisoformat(drill["at"]) > dt.timedelta(hours=DRILL_HOURS):
                return None  # an ignored task expires; a later note is a note
        except (KeyError, ValueError):
            return None
    if drill and (not pending or events.index(pending) < at):
        return drill
    return None


def _ask_drill(home, api, kind, now, title=""):
    lead = title + "\n\n" if title else ""
    events = read_events(home)
    n = sum(1 for e in events if e["t"] == kind + "ask")
    if kind == "sql":
        seed = int(now.strftime("%y%m%d")) * 10 + n
        t = sqldrill.task_from(seed)
        _add(home, {"t": "sqlask", "at": now.isoformat(timespec="minutes"), "seed": seed, "fingerprint": tgresume.fingerprint(t)})
        api.send(lead + tgresume.sql_prompt(t))
        return
    tasks = tgresume.rubric_tasks(home)
    if not tasks:
        api.send("No rubric yet: add plan/rubrics/<topic>.md (topic | points | task | concept: keywords; ...).")
        return
    i = n % len(tasks)
    if now.weekday() == 6 and now.hour == LAST_HOUR and title:
        index, concept = skillproof.teachback(home, tasks)
        if concept:
            fingerprint = tgresume.fingerprint(concept)
            _add(home, {"t": "writeask", "at": now.isoformat(timespec="minutes"), "i": index, "teachback": fingerprint, "fingerprint": tgresume.fingerprint(tasks[index])})
            api.send(lead + f"Teach-back: Explain {concept['label']} in four sentences.")
            return
    _add(home, {"t": "writeask", "at": now.isoformat(timespec="minutes"), "i": i, "fingerprint": tgresume.fingerprint(tasks[i])})
    api.send(lead + tgresume.written_prompt(tasks[i]))


def _mark_drill(home, api, drill, text, now):
    at = now.isoformat(timespec="minutes")
    if drill["t"] == "calcask":
        return tgcalc.mark(home, api, drill, text, now, read_events(home))
    if drill["t"] == "sqlask":
        t = sqldrill.task_from(drill["seed"])
        got, why, _ = sqldrill.mark_one(t, text)
        _add(home, {"t": "sqlmark", "at": at, "id": t["id"], "earned": got, "points": t["points"]})
        api.send(f"{got:g}/{t['points']}: {why}" + ("" if got == t["points"] else f"\nReference: {' '.join(t['ref'])}"))
        return
    task = tgresume.written_task(home, drill)
    if task is None:
        _add(home, {"t": "writemark", "at": at, "earned": 0, "points": 0, "expired": True})
        api.send("The rubric changed. Send /write for a fresh task.")
        return
    got, hit, missing = writing.mark(task, text)
    _add(home, {"t": "writemark", "at": at, "earned": got, "points": task["points"], "missing": missing, "topic": task["topic"]})
    if missing:
        log = Path(home) / "logs" / "misses.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        rows = [{"date": now.date().isoformat(), "topic": task["topic"], "cause": "concept", "rule": f"missing:{m}"} for m in missing]
        with store_lock(home), log.open("a", encoding="utf-8") as f:  # the Cockpit and the exam marker append here too
            f.writelines(json.dumps(r) + "\n" for r in rows)
    api.send(writing.report(task, text))


_round = tgkeep.round_state


def _streak(events):
    run = 0
    for e in reversed([e for e in events if e["t"] == "answered" and not e.get("skipped")]):
        if not e["ok"]:
            break
        run += 1
    return run


def _day_streak(events, today):
    days = {e["at"][:10] for e in events if e["t"] == "answered" and not e.get("skipped")}
    n, d = 0, today
    if d.isoformat() not in days:
        d -= dt.timedelta(days=1)
    while d.isoformat() in days:
        n, d = n + 1, d - dt.timedelta(days=1)
    return n


def _start_round(home, api, now, lead="", prep=False):
    events = read_events(home)
    if coveredrecall.enabled(home) and not coveredrecall.questions(home, now.date(), events):
        api.send(coveredrecall.status(home, now.date()))
        return
    pending = _pending(events)
    if pending:
        _add(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
    size = lessonplan.round_size(home, now.date())
    _add(home, {"t": "round", "kind": "mc", "size": size, "at": now.isoformat(timespec="minutes"), **({"prep": True} if prep else {})})
    _ask_in_round(home, api, now, lead)


def _record_question(home, question, now):
    ask = uuid.uuid4().hex
    _add(home, {"t": "asked", "at": now.isoformat(timespec="minutes"), "qid": question["qid"],
                "topic": question["topic"], "ask_id": ask, "fingerprint": tgresume.fingerprint(question)})
    return ask


def _ask_in_round(home, api, now, lead=""):
    events = read_events(home)
    rnd = _round(events)
    exclude = rnd["seen"] if rnd else ()
    if coveredrecall.enabled(home):
        pool = coveredrecall.questions(home, now.date(), events)
        question = mastery.pick(home, coveredrecall.fresh_events(home, events), now.date(), exclude, pool=pool)
    else:
        question = _round_pick(home, events, now.date(), rnd, exclude)
    if question is None:
        _finish_round(home, api, now, rnd, lead + "\nNo more distinct questions are available in this bank.")
        return
    ask = _record_question(home, question, now)
    _send_question(api, question, rnd["asked"] + 1 if rnd else None, rnd["size"] if rnd else None, lead, ask)


def _round_pick(home, events, day, rnd, exclude):
    topic = _focus_topic(home, day)

    def pick(t):
        return _next_question(home, events, t, day, mc=True, exclude=exclude)

    current = pick(topic) if topic and rnd and rnd["asked"] < 2 else None
    drawn = tgprep.next_question(home, events, day, exclude) if rnd and rnd["prep"] else None
    if lessonplan.round_scope(home, day) == "electives":
        return drawn or mastery.pick(home, events, day, exclude)
    return drawn or current or hourlesson.round_question(home, events, day) or pick(topic) or pick(None)


def _advance(home, api, now, feedback):
    """Send the feedback together with the next round question, or with the round recap when the round is full."""
    events = read_events(home)
    rnd = _round(events)
    if not rnd or rnd["kind"] != "mc":
        api.send(feedback)
        return
    if rnd["asked"] < rnd["size"]:
        _ask_in_round(home, api, now, feedback)
        return
    _finish_round(home, api, now, rnd, feedback)


def _finish_round(home, api, now, rnd, feedback):
    events = read_events(home)
    iso = now.date().isoformat()
    today_n = sum(1 for e in events if e["t"] == "answered" and e["at"].startswith(iso))
    _add(home, {"t": "roundend", "at": now.isoformat(timespec="minutes"), "right": rnd["right"],
                "size": rnd["asked"], "attempted": rnd["attempted"], "skipped": rnd["skipped"]})
    if rnd["skipped"] or rnd["asked"] != rnd["size"]:
        n, skipped = rnd["attempted"], rnd["skipped"]
        result = f"{rnd['right']}/{n} attempted answers correct" if n else "no answers scored"
        recap = f"🏁 Round closed: {result} · {skipped} skipped."
    else:
        recap = tgstyle.recap(rnd["right"], rnd["size"], today_n, _day_streak(events, now.date()))
    api.send(feedback + "\n\n" + recap)


CAUSES = ("/slip", "/concept", "/misread", "/guess")


def _cause(home, api, cause, now):
    """Tag the last wrong answer with why it went wrong (once): slip, concept, misread or guess."""
    events = read_events(home)
    wrong = next((e for e in reversed(events) if e["t"] == "answered" and not e["ok"] and not e.get("skipped")), None)
    if not wrong or any(e["t"] == "cause" and e["qid"] == wrong["qid"] and e["at"] >= wrong["at"] for e in events):
        api.send("Nothing to tag. Causes apply to your latest wrong answer.")
        return
    _add(home, {"t": "cause", "at": now.isoformat(timespec="minutes"), "qid": wrong["qid"], "topic": wrong["topic"], "cause": cause})
    api.send(f"Noted: {cause}. The weak list will separate concept gaps from slips.")


def _paused(events, now):
    state = None
    for e in events:
        if e["t"] == "pause":
            state = e
    if not state or not state.get("until"):
        return False
    return now < dt.datetime.fromisoformat(state["until"])


def _pause(home, api, text, now):
    """/pause 2h (1 to 24 hours) silences the hourly rounds; /pause off ends it."""
    arg = text.split(" ")[1] if " " in text else ""
    m = re.fullmatch(r"(\d{1,2})h", arg)
    if arg == "off":
        _add(home, {"t": "pause", "at": now.isoformat(timespec="minutes"), "until": ""})
        api.send("Rounds are back on from the next hour.")
    elif m and 1 <= int(m.group(1)) <= 24:
        until = now + dt.timedelta(hours=int(m.group(1)))
        _add(home, {"t": "pause", "at": now.isoformat(timespec="minutes"), "until": until.isoformat(timespec="minutes")})
        api.send(f"Paused until {until.strftime('%H:%M')}. Send /pause off to end it earlier.")
    else:
        api.send("Send /pause 2h (1 to 24 hours) or /pause off.")


def _hint(home, api, today=None):
    events = read_events(home)
    pending = _pending(events)
    question = _lookup_question(home, pending["qid"], today, events) if pending else None
    opts = choices.options(question, pending.get("ask_id", pending["at"])) if question else []
    wrong = [l for l, o in zip(choices.LETTERS, opts) if not _is_right(question, o)]
    api.send(f"💡 Hint: it is not {wrong[0]}." if wrong else "No hint: nothing with options is open. Send next or /round.")


def _skip(home, api, now):
    events = read_events(home)
    pending = _pending(events)
    if not pending:
        api.send("Nothing is open. Send next or /round.")
        return
    _add(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
    q = _lookup_question(home, pending["qid"], now.date(), events)
    _advance(home, api, now, "⏭ Skipped" + (f". It was: {_shown(q)}." if q else "."))


def _tap_text(data):
    """`pick:<ref>:<n>` becomes "/pick <ref> <n>"; `hint` and `skip` become commands."""
    if not data.startswith("pick:"):
        return "/" + data
    body = data[5:]
    ref, _, n = body.rpartition(":")
    return f"/pick {ref} {n}" if ref else f"/pick {n}"


def _handle_reply(home, api, text, now, update_id=None):
    events = read_events(home)
    pending = _pending(events)
    drill = _open_drill(events, pending, now)
    if drill and str(text or "").strip() == "/skip":
        _add(home, {"t": "sqlmark" if drill["t"] == "sqlask" else "writemark", "at": now.isoformat(timespec="minutes"), "skipped": True, "earned": 0, "points": 0})
        api.send("⏭ Task skipped. Send next or /round.")
        return
    if drill and str(text or "").strip() and not str(text).strip().startswith("/"):
        raw = str(text).strip()
        if len(raw) > 1500 or scan_text(raw, private_patterns(), allow_mark=False):
            api.send("Not saved: that looks too long or private. Send a shorter answer.")
            return
        _mark_drill(home, api, drill, raw, now)
        return
    text = " ".join(str(text or "").split())[:MAX_ANSWER * 2]
    if not text:
        return
    if len(text) > MAX_ANSWER or scan_text(text, private_patterns(), allow_mark=False):
        api.send("Not saved: that looks too long or private. Send a short answer.")
        return
    if text == "/hint":
        _hint(home, api)
        return
    if text in CAUSES:
        _cause(home, api, text[1:], now)
        return
    if text.split(" ")[0] == "/pause":
        _pause(home, api, text, now)
        return
    if text == "/skip":
        _skip(home, api, now)
        return
    pick = re.fullmatch(r"/pick (?:(\S{1,80}) )?(\d)", text)
    salt = pending.get("ask_id", pending["at"]) if pending else ""
    refs = {_askref(pending["qid"], salt)} if pending else set()
    if pending and "ask_id" not in pending:
        refs.add(_ref(pending["qid"]))  # transition: legacy open question, not a freshly issued one
    if pick and (not pending or (pick.group(1) not in refs and (pick.group(1) or "ask_id" in pending))):
        api.send("That question is already closed. Send next for a new one.")
        return
    question = _lookup_question(home, pending["qid"], now.date(), events) if pending else None
    if question and pending.get("fingerprint") not in (None, tgresume.fingerprint(question)):
        api.send("The question changed. Nothing was scored. Send /skip to close it.")
        return
    if pick:
        opts = choices.options(question, salt) if question else []
        num = int(pick.group(2))
        sure = num > 4  # buttons 5 to 8 are A to D with "I am sure"
        num = num - 4 if sure else num
        if not 1 <= num <= len(opts):
            api.send("Tap A, B, C or D, or type your answer.")
            return
        text = opts[num - 1]
    if not pending and text.endswith("?"):
        api.send("I am a quiz and log bot, not a chat. Send next for a question, /weak or /score for your results, "
                 "/notes for what I saved today, or /help.")
        return
    if not pending:
        _add(home, {"t": "note", "at": now.isoformat(timespec="minutes"), "text": text})
        api.send("Noted.")
        return
    if question is None and str(pending["qid"]).startswith("study:"):
        _add(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
        api.send("That Study card is no longer approved or current. No answer was scored.")
        return
    if question and str(pending["qid"]).startswith("study:"):
        # A verified Study answer is literal, not a keyword/number match. Keep punctuation for SQL and math.
        ok = _literal(text) == _literal(_shown(question))
    else:
        ok = bool(question) and (_tap_right(question, text) if pick else _is_right(question, text))
    row = {"t": "answered", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"], "topic": pending["topic"], "answer": text, "ok": ok}
    if pick and sure:
        row["sure"] = True
    receipt, new = tgreceipt.persist(home, pending, row, update_id)
    if not new:
        api.send(f"Answer already saved · {receipt}.")
        return
    after = read_events(home)
    n = len([e for e in after if e["t"] == "answered"])
    if ok:
        feedback = tgstyle.right_line(n, _streak(after)) + (" " + question["why"] if question and question["why"] else "")
    else:
        feedback = (tgstyle.wrong_line(_shown(question), question["why"], n) if question else "❌ Not quite.") + "\nWhy? /slip · /concept · /misread · /guess"
        if pick and sure:
            feedback += "\n⚠️ You were sure and it was wrong: this is the one to remember. Say the right answer once in your own words."
    _advance(home, api, now, feedback + f"\nRecorded by bot · {receipt}. Cockpit updates after sync.")
    _add(home, {"t": "answer_ack", "at": now.isoformat(timespec="minutes"), "attempt_ref": receipt})


def daily_grade(home, iso):
    answered = [e for e in read_events(home) if e["t"] == "answered" and e["at"].startswith(iso)]
    right = sum(e["ok"] for e in answered)
    return {"asked": len(answered), "right": right, "wrong": [e for e in answered if not e["ok"]],
            "percent": round(100 * right / len(answered)) if answered else 0}


def _evening_text(home, now):
    iso = now.date().isoformat()
    g = daily_grade(home, iso)
    ev = read_events(home)
    rounds = [e for e in ev if e["t"] == "roundend" and e["at"].startswith(iso)]
    score = f"{g['right']}/{g['asked']} right ({g['percent']}%)." if g["asked"] else "no answers scored."
    lines = [f"🌙 Day summary {iso}: {score}"]
    if rounds:
        scored = [r for r in rounds if r.get("attempted", r["size"]) > 0]
        best = max(scored, key=lambda r: (r["right"] / r.get("attempted", r["size"]), r["right"]), default=None)
        best_text = f" · best {best['right']}/{best.get('attempted', best['size'])} attempted" if best else ""
        lines.append(f"🏁 Rounds closed: {len(rounds)}{best_text} · 📅 {_day_streak(ev, now.date())} day(s) in a row")
    for e in g["wrong"]:
        q = _lookup_question(home, e["qid"])
        if q:
            lines.append(f"Correction: {q['question']} -> {q['answers'][0]}. {q['why']}")
    day = day_view(home, iso)
    if day["hours"]:
        lines.append("Logged: " + ", ".join(f"{h['area']} {h['hours']} h" for h in day["hours"]))
    lines += lessonplan.evening_lines(home, now.date(), daily.load(home)) + mastery.evening_lines(home, now.date()) + tgcalc.eod_line(ev, now.date())
    lines += lowblock.evening_lines(home, now.date())
    lines.append("💬 Quote: " + QUOTES[now.toordinal() % len(QUOTES)])
    return "\n".join(lines)


def _once(home, events, now, kind, make, api):
    iso = now.date().isoformat()
    if any(e["t"] == "brief" and e["day"] == iso and e["kind"] == kind for e in events):
        return
    api.send(make(home, now))
    _add(home, {"t": "brief", "day": iso, "kind": kind})


def tick(home, api, chat_id, now):
    try:
        _send_reminders(home, getattr(api, "send_reminder", api.send), read_events(home), now)
    except (OSError, ValueError) as error:
        _add(home, {"t": "reminderror", "at": now.isoformat(timespec="minutes"), "kind": type(error).__name__})
    """One hourly run. `api` has send(text) and updates(offset) -> list of Telegram updates."""
    events = read_events(home)
    offset = max([e["n"] for e in events if e["t"] == "offset"] or [0])
    try:
        updates = api.updates(offset)
    except Exception:  # a webhook is set (live mode): messages arrive through `reply` instead
        updates = []
    offset, retry = tgreceipt.poll_updates(updates, offset, chat_id, _tap_text,
                                            lambda msg, uid: reply(home, api, msg, now, update_id=uid))
    _add(home, {"t": "offset", "n": offset})
    if retry:
        return  # Do not rotate the outstanding question while a delivery needs replay.
    events = read_events(home)
    iso = now.date().isoformat()
    if now.hour == MORNING_HOUR:
        _once(home, events, now, "morning", _plan_text, api)
    elif now.hour == TOP3_HOUR:
        _once(home, events, now, "top3", _top3_text, api)
    elif now.hour == EVENING_HOUR and not tgprep.offline(home, now.date()):
        _once(home, events, now, "evening", _evening_text, api)
    if FIRST_HOUR <= now.hour <= LAST_HOUR and not _paused(events, now) and not tgprep.quiet(home, now):
        hour_key = f"{iso}T{now.hour:02d}"
        if coveredrecall.enabled(home):
            if not tgkeep.slot_handled(events, hour_key) and coveredrecall.questions(home, now.date(), events):
                _start_round(home, api, now, "Covered-unit review. Tap an answer or write your own.")
        elif tgprep.active(home, now.date()) and not tgkeep.slot_handled(events, hour_key):
            _once(home, events, now, "prep", lambda h, n: tgprep.pack_text(h, n, read_events(h)), api)
            _start_round(home, api, now, tgprep.ROUND_LEAD, prep=True)
        elif not tgkeep.slot_handled(events, hour_key):
            kind = _detail_kind(home, now) if now.hour in (FIRST_HOUR, LAST_HOUR) else None
            served = hourlesson.serve(home, now, events)
            if served:
                for part in tgstyle.split_message(served[0]):
                    api.send(part)
            pending = _pending(events)
            if tgkeep.held(events, now, pending, kind or focus.sprint(home, now.date())):
                _add(home, {"t": "keep_used", "at": now.isoformat(timespec="minutes")})
                api.send("Continue current round with /resume, or send /round to switch. No extra round was queued.")
            elif kind:
                if pending:
                    _add(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
                _add(home, {"t": "round", "kind": "detail", "size": 1, "at": now.isoformat(timespec="minutes")})
                _ask_drill(home, api, kind, now, tgstyle.challenge_title(now.hour == FIRST_HOUR))
            else:
                _start_round(home, api, now, f"🚀 New hour, new round: {lessonplan.round_size(home, now.date())} questions. Tap your answers.")
            if served:
                _add(home, served[1])


def _send_reminders(home, send, events, now):
    if not remindsend.QUIET_TO <= now.hour < remindsend.QUIET_FROM:
        return
    cloud = remindcloud.active()
    rows = remindcloud.read_queue(home) if cloud else None
    checkpoint = (lambda path: remindcloud.checkpoint(home, path)) if cloud else None
    for key in remindsend.deliver(home, now, send, legacy=events, rows=rows, checkpoint=checkpoint,
                                 dry=os.environ.get("LIFEOS_REMIND_DRY") == "1"):
        _add(home, {"t": "reminddry", "day": now.date().isoformat(), "key": key})


def _detail_kind(home, now):
    """`sql` or `write` for the first and last hour of the day, or None (no rubric, or the day before an exam: light recall)."""
    return examday.detail_kind(home, now.date(), now.hour == FIRST_HOUR)


HELP = ("Commands: next (a question now), next <topic> (e.g. next sql), /score (results by topic), /focus (which course needs you most), /exams (days left), /coverage (what has passed your eyes: seen, right, mastered, weakest, not yet seen; /coverage <topic>: concepts without questions), /weak (what to repeat), "
        "/notes (saved today), /receipt (latest quiz save), /resume (show open practice), /keep (hold the current quiz next hour), /studycard [topic] (verified typed recall), /plan, /summary, /round (a round now), /streak, /hint and /skip (or the buttons), /pause 2h (quiet hours) and /slip /concept /misread /guess (why an answer was wrong), /sql (a SQL task: reply with your SQL and it is run and marked), /write (a written task marked against your rubric). Answer the open question by tapping A to D or in a few words, or type a short note. "
        "/round has 10 questions by default (a `- round` line in life/study-plan.md): half misses and reviews, half new. "
        "/prep (mock prep: what Sunday's mock covers, the week's misses and lessons, then a round from this week's lessons), "
        "/lesson (today's lessons again), /lesson <code> (one lesson, e.g. /lesson db 1), /lesson list [track] (all codes). "
        "/calc (an exam calculation with fresh numbers: /calc db, /calc de, /calc itp, /calc stats), /papers (today's mock papers). "
        "Voice notes are not read yet: please type.")


def _answers(home):
    return [e for e in read_events(home) if e["t"] == "answered"]


def _exams_text(home, today):
    rows = focus.read_exams(home, today)
    if not rows:
        return "No dated exams. Add lines like: - 2027-03-02 | topic | exam, to life/exams.md."
    return "Days left:\n" + "\n".join(
        f"- {r['topic']}: {(r['date'] - today).days} days ({r['date']}{', about' if r['approx'] else ''}, {r['kind']})" for r in rows)


def _score_text(home):
    answered = _answers(home)
    if not answered:
        return "No answers yet. Send next to start."
    by_topic = {}
    for e in answered:
        right, total = by_topic.get(e["topic"], (0, 0))
        by_topic[e["topic"]] = (right + e["ok"], total + 1)
    right = sum(e["ok"] for e in answered)
    lines = [f"All time: {right}/{len(answered)} right ({round(100 * right / len(answered))}%)."]
    for topic, (r, n) in sorted(by_topic.items(), key=lambda kv: kv[1][0] / kv[1][1]):
        lines.append(f"{topic}: {r}/{n} ({round(100 * r / n)}%)")
    lines.append("Weakest first. /weak lists what to repeat.")
    return "\n".join(lines)


def _weak_text(home):
    last = {}
    for e in _answers(home):
        last[e["qid"]] = e["ok"]
    wrong = [find_question(home, qid) for qid, ok in last.items() if not ok]
    wrong = [q for q in wrong if q][:5]
    if not wrong:
        return "Nothing weak yet: no open mistakes."
    return "Repeat these:\n" + "\n".join(f"- ({q['topic']}) {q['question']} -> {q['answers'][0]}" for q in wrong)


def _notes_text(home, now):
    iso = now.date().isoformat()
    notes = [e["text"] for e in read_events(home) if e["t"] == "note" and e["at"].startswith(iso)]
    return "Notes today:\n" + "\n".join(f"- {n}" for n in notes[-10:]) if notes else "No notes saved today."


def reply(home, api, text, now, update_id=None):
    """Handle one message right now (live mode): a command, or an answer to the open question. No polling.
    With an update id, a delivery Telegram or the Worker repeats is handled once."""
    return tgreceipt.reply(home, api, text, now, update_id, read_events, _dispatch_reply)


def _studycard(home, api, word, now):
    """/studycard [topic]: one verified typed card, only when nothing else is open; a block says what is open."""
    ev, topic = read_events(home), word.partition(" ")[2]
    blocked = tgresume.studycard_block(_pending(ev), _open_drill(ev, None, now), _round(ev))
    if blocked:
        api.send(blocked)
        return
    cards = [q for q in study.telegram_cards(home) if not topic or q["topic"] == topic]
    asked = [e["qid"] for e in ev if e["t"] == "asked"]
    card = min(cards, key=lambda q: asked.count(q["qid"]), default=None)
    if card is None:
        api.send(tgresume.no_card_text(topic))
        return
    _send_question(api, card, lead="Verified Study recall. Type a short answer.", salt=_record_question(home, card, now))


def _reply_body(home, api, text, now, update_id=None):
    word = " ".join(str(text or "").lower().split())
    if word in ("/start", "/help"):
        api.send(HELP)
    elif word in ("/voice", "voice"):
        api.send("I cannot read voice notes yet. Please type a short answer.")
    elif word.split(" ", 1)[0] == "/studycard":
        _studycard(home, api, word, now)
    elif word == "/keep":
        ev = read_events(home)
        pending = _pending(ev)
        hold, message = tgkeep.request(ev, now, pending if not _open_drill(ev, pending, now) else None,
                                       LAST_HOUR, focus.sprint(home, now.date()) or (now.hour + 1 == LAST_HOUR and _detail_kind(home, now)), _paused(ev, now))
        if hold:
            _add(home, hold)
        api.send(message)
    elif word == "/resume":
        ev = read_events(home)
        pending = _pending(ev)
        tgresume.resend(home, api, pending, _open_drill(ev, pending, now), _round(ev), _lookup_question, _send_question)
    elif word == "/receipt":
        api.send(tgreceipt.status(read_events(home)))
    elif word == "/score":
        api.send(_score_text(home))
    elif word == "/focus":
        api.send(focus.text(home, now.date(), sorted({q["topic"] for q in load_bank(home)})))
    elif word == "/exams":
        api.send(_exams_text(home, now.date()))
    elif word.split(" ")[0] == "/coverage":
        topic = word.split(" ", 1)[1].strip() if " " in word else ""
        api.send(forge.coverage_text(home, topic) if topic else mastery.coverage_text(home, now.date()))
    elif word in ("/weak", "/notes"):
        api.send(_weak_text(home) if word == "/weak" else _notes_text(home, now))
    elif word.split(" ", 1)[0] == "/lesson":
        tglesson.reply(home, api, word, now)
    elif word.split(" ")[0] in ("next", "/next"):
        topic = word.split(" ", 1)[1] if " " in word else None
        events = read_events(home)
        pending = _pending(events)
        if topic and topic not in {q["topic"] for q in load_bank(home)}:
            api.send("No topic '" + topic[:30] + "'. Topics: " + ", ".join(sorted({q["topic"] for q in load_bank(home)})))
            return
        if pending:
            question = _lookup_question(home, pending["qid"])
        else:
            question = _next_question(home, events, topic, now.date())
            if not question:
                api.send("No question is available for that topic.")
                return
            ask = _record_question(home, question, now)
        if not question:
            api.send("The open question is no longer in the bank. Send /skip to close it.")
            return
        rnd = _round(events) if pending else None
        _send_question(api, question, rnd["asked"] if rnd else None, rnd["size"] if rnd else None,
                       salt=pending.get("ask_id", pending["at"]) if pending else ask)
    elif word.split(" ")[0] in ("/calc", "/papers"):
        tgcalc.command(home, api, word, now, read_events(home))
    elif word in ("/sql", "/write"):
        _ask_drill(home, api, word[1:], now)
    elif word in ("/hint", "/skip"):
        _handle_reply(home, api, word, now)
    elif word == "/prep":
        api.send(tgprep.pack_text(home, now, read_events(home)))
        _start_round(home, api, now, tgprep.ROUND_LEAD, prep=True)
    elif word == "/round":
        _start_round(home, api, now, f"🚀 New round: {lessonplan.round_size(home, now.date())} questions. Tap your answers.")
    elif word == "/streak":
        ev = read_events(home)
        api.send(f"🔥 {_streak(ev)} right in a row · 📅 {_day_streak(ev, now.date())} day(s) in a row. Send /round to extend it.")
    elif word == "/plan":
        api.send(_plan_text(home, now))
    elif word == "/apps":
        api.send("\n".join(_due_lines(home, now.date(), 8)) or "Nothing due in the next 14 days. Add rows to life/applications.md.")
    elif word == "/summary":
        api.send(_evening_text(home, now))
    else:
        _handle_reply(home, api, text, now, update_id)


def _dispatch_reply(home, api, text, now, update_id=None):
    if coveredrecall.enabled(home):
        word = " ".join(str(text or "").lower().split())
        if _covered_reply(home, api, now, word):
            return
    _reply_body(home, api, text, now, update_id)


def _covered_reply(home, api, now, word):
    command = word.split(" ", 1)[0]
    events = read_events(home)
    pending = _pending(events)
    eligible = coveredrecall.permits(home, now.date(), events, pending)
    if command == "/covered":
        event, message = coveredrecall.completion(home, now.date(), events, word)
        if event:
            _add(home, event)
        api.send(message)
    elif command in ("/sql", "/write", "/calc", "/keep"):
        api.send("Covered-unit mode uses /round for practice. Full paper and drill banks are not part of this queue.")
    elif command == "/coverage":
        count = len(coveredrecall.questions(home, now.date(), events))
        api.send(f"Covered-unit queue: {count} questions. " + coveredrecall.status(home, now.date()))
    elif command in ("next", "/next", "/studycard", "/prep") and (not eligible or command in ("/studycard", "/prep")):
        _start_round(home, api, now, "Covered-unit review.")
    elif command in ("next", "/next", "/resume", "/hint"):
        if not eligible:
            api.send(coveredrecall.status(home, now.date()))
        elif command == "/hint":
            _hint(home, api, now.date())
        else:
            lookup = lambda h, qid: _lookup_question(h, qid, now.date(), events)
            tgresume.resend(home, api, pending, None, _round(events), lookup, _send_question)
    elif (pending or _open_drill(events, pending, now)) and not eligible and (command == "/pick" or not command.startswith("/")):
        api.send("That old prompt is outside your covered-unit queue. Nothing scored. Send /round to start fresh.")
    elif command == "/skip" and pending and not eligible:
        _add(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
        api.send("Old prompt closed. Send /round to start fresh.")
    else:
        return False
    return True


class TelegramApi:  # pragma: no cover - needs the network and a real bot
    def __init__(self, token, chat_id):
        self.base, self.chat_id = f"https://api.telegram.org/bot{token}", chat_id

    def _call(self, method, **params):
        data = urllib.parse.urlencode(params).encode()
        with urllib.request.urlopen(urllib.request.Request(f"{self.base}/{method}", data=data), timeout=20) as r:
            return json.loads(r.read())

    def send(self, text, buttons=None):
        rows = buttons if buttons and isinstance(buttons[0], list) else [buttons] if buttons else []
        extra = {"reply_markup": json.dumps({"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows]})} if rows else {}
        parts = tgstyle.split_message(text, 3500)
        for i, part in enumerate(parts):
            result = self._call("sendMessage", chat_id=self.chat_id, text=part, **(extra if i == len(parts) - 1 else {}))
            if not result.get("ok"):
                raise OSError("Telegram did not accept the message")

    def updates(self, offset):
        return self._call("getUpdates", offset=offset, timeout=0).get("result", [])

    def send_reminder(self, text):
        remindsend.send_message(self._call, self.chat_id, text)


def cmd_telegram(args):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat.lstrip("-").isdigit():
        print("error: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment (see guides/telegram.md).")
        return 2
    now = dt.datetime.fromisoformat(args.at) if args.at else dt.datetime.now(__import__("zoneinfo").ZoneInfo(args.tz)).replace(tzinfo=None)
    api = TelegramApi(token, chat)
    if args.action == "reply":
        uid = os.environ.get("TELEGRAM_UPDATE_ID", "")
        if not reply(Path(args.home), api, os.environ.get("TELEGRAM_TEXT", ""), now, update_id=int(uid) if uid.isdigit() else None):
            print("Telegram update not confirmed; inspect the saved receipt before retrying.")
            return 1
    else:
        tick(Path(args.home), api, int(chat), now)
    print(f"{args.action} done at {now:%Y-%m-%d %H:%M}")
    return 0
