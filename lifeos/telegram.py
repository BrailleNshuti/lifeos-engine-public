"""lifeos telegram: an hourly question on your phone, graded answers, morning plans and an evening summary.

`tick` is meant to run every hour (a scheduled job). Each run reads your replies since last time, grades them, sends the
correction when you were wrong, sends the next question, and on fixed hours the morning plan, the top three and the
evening summary. Everything is appended to `logs/hourly.jsonl`; replies that look private are refused before saving.
Only your own chat id is answered. The bot token is read from the environment, never from a file."""
import datetime as dt
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

from . import choices, daily
from .dayview import day_view
from .guard import private_patterns, scan_text

FIRST_HOUR, LAST_HOUR = 7, 21
MORNING_HOUR, TOP3_HOUR, EVENING_HOUR = 6, 9, 22
MAX_ANSWER = 200
BANK = (  # topic | question | accepted answers | explanation | three wrong options
    ("sql", "Which clause filters groups after GROUP BY?", ("having",), "HAVING filters groups; WHERE filters rows before grouping.", ("where", "order by", "limit")),
    ("sql", "Which join keeps every row of the left table, matched or not?", ("left join", "left outer join"), "LEFT JOIN keeps all left rows and fills NULL where nothing matches.", ("inner join", "right join", "cross join")),
    ("sql", "What does COUNT(*) count that COUNT(column) does not?", ("nulls", "null", "rows with null"), "COUNT(*) counts rows; COUNT(column) skips NULLs.", ("duplicates", "empty strings", "deleted rows")),
    ("sql", "How do you find rows with no match in another table, with a join?", ("left join where null", "anti join", "left join ... is null"), "LEFT JOIN, then WHERE right.key IS NULL (an anti-join).", ("inner join on the key", "cross join", "union all")),
    ("python", "What does a list comprehension return?", ("a list", "list"), "A new list built from an expression over an iterable.", ("a generator", "a tuple", "a set")),
    ("python", "Which keyword makes a function lazy, producing values one at a time?", ("yield",), "yield turns a function into a generator.", ("return", "lambda", "async")),
    ("python", "What is the result of bool([])?", ("false",), "Empty containers are falsy.", ("true", "none", "an error")),
    ("python", "Which built-in gives (index, item) pairs when looping?", ("enumerate",), "enumerate(iterable) yields (index, item).", ("zip", "range", "map")),
    ("python", "What do you use so a file is always closed, even after an error?", ("with", "with statement", "context manager"), "A with block closes the file on exit, error or not.", ("try", "assert", "global")),
    ("german", "How do you say 'I would like a coffee, please'?", ("ich möchte einen kaffee, bitte", "ich moechte einen kaffee, bitte", "ich möchte einen kaffee bitte"), "Ich möchte einen Kaffee, bitte. (möchte = would like; Kaffee is masculine: einen.)", ("ich möchte ein kaffee, bitte", "ich möchte kaffee einen, bitte", "ich bin ein kaffee, bitte")),
    ("german", "What is the article of 'Tisch' (table)?", ("der", "der tisch"), "der Tisch (masculine).", ("die", "das", "den")),
    ("data", "In machine learning, what do we call data the model never saw while training?", ("test set", "test data", "the test set"), "The test set measures how well the model generalises.", ("training set", "feature matrix", "loss curve")),
)
QUOTES = (
    "Proof or it didn't happen. Today you made some.", "Small steps every day beat big plans once a month.",
    "You do not have to feel ready. You have to start.", "What you repeat, you become.",
    "A wrong answer today is a right answer next week.", "Discipline is remembering what you want.",
    "One more hour than yesterday is how it is built.",
)


def load_bank(home):
    """Questions from life/hourly.md (`topic | question | answer; answer | explanation | wrong; wrong; wrong` (the last part is optional)) plus the built-in set."""
    items = [{"qid": f"b{i}", "topic": t, "question": q, "answers": list(a), "why": w, "wrong": list(x)}
             for i, (t, q, a, w, x) in enumerate(BANK)]
    path = Path(home) / "life" / "hourly.md"
    if path.is_file():
        for n, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines()):
            parts = [p.strip() for p in raw.lstrip("- ").split("|")]
            if len(parts) in (4, 5) and all(parts[:4]):
                items.append({"qid": f"h{n}", "topic": parts[0], "question": parts[1][:200],
                              "answers": [a.strip().lower() for a in parts[2].split(";") if a.strip()], "why": parts[3][:300],
                              "wrong": [a.lower() for a in choices.split_wrong(parts[4])] if len(parts) == 5 else []})
    items += [{k: v for k, v in q.items() if k != "date"} for q in daily.questions(home)]
    return items


def find_question(home, qid):
    return next((q for q in load_bank(home) if q["qid"] == qid), None)


def _path(home):
    return Path(home) / "logs" / "hourly.jsonl"


def read_events(home):
    out = []
    if _path(home).is_file():
        for raw in _path(home).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(raw))
            except ValueError:
                continue
    return out


def _add(home, event):
    _path(home).parent.mkdir(parents=True, exist_ok=True)
    with _path(home).open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def _norm(text):
    return " ".join(str(text).lower().strip(" .!?").split())


def _is_right(question, answer):
    given = _norm(answer)
    return any(given == _norm(a) or (len(_norm(a)) > 3 and _norm(a) in given) for a in question["answers"]) or \
        any(given == _norm(a) for a in question["answers"])


def _pending(events):
    """The last question asked that has not been answered yet, as its asked-event."""
    pending = None
    for e in events:
        if e["t"] == "asked":
            pending = e
        elif e["t"] == "answered" and pending and e["qid"] == pending["qid"]:
            pending = None
    return pending


def _due_lesson(home, count, today, topic):
    """A lesson question whose turn has come (1, 3, 7, 21 days after its lesson); oldest lesson first."""
    due = [q for q in daily.questions(home) if topic in (None, q["topic"]) and count.get(q["qid"], 0) < len(daily.INTERVALS)
           and (today - q["date"]).days >= daily.INTERVALS[count.get(q["qid"], 0)]]
    return min(due, key=lambda q: (q["date"], q["qid"]), default=None)


def _next_question(home, events, topic=None, today=None):
    bank = [q for q in load_bank(home) if topic in (None, q["topic"])]
    last, count = {}, {}
    for e in events:
        if e["t"] == "answered":
            last[e["qid"]] = e["ok"]
        if e["t"] == "asked":
            count[e["qid"]] = count.get(e["qid"], 0) + 1
    due = _due_lesson(home, count, today or dt.date.today(), topic)
    if due:
        return {k: v for k, v in due.items() if k != "date"}
    previous = next((e["qid"] for e in reversed(events) if e["t"] == "asked"), None)
    wrong = [q for q in bank if last.get(q["qid"]) is False and q["qid"] != previous]
    if wrong:
        return wrong[0]
    return min(bank, key=lambda q: (count.get(q["qid"], 0), bank.index(q)))


def _question_message(question):
    """The text of a question, and its A-D buttons when it has three written wrong options."""
    text = f"Question ({question['topic']}): {question['question']}"
    opts = choices.options(question)
    if not opts:
        return text, None
    text += "\n" + "\n".join(f"{letter}) {option}" for letter, option in zip(choices.LETTERS, opts)) + "\nTap a letter or type your answer."
    return text, [(letter, f"pick:{n}") for n, letter in enumerate(choices.LETTERS, 1)]


def _send_question(api, question):
    text, buttons = _question_message(question)
    api.send(text, buttons=buttons) if buttons else api.send(text)


def _handle_reply(home, api, text, now):
    events = read_events(home)
    pending = _pending(events)
    text = " ".join(str(text or "").split())[:MAX_ANSWER * 2]
    if not text:
        return
    if len(text) > MAX_ANSWER or scan_text(text, private_patterns(), allow_mark=False):
        api.send("Not saved: that looks too long or private. Send a short answer.")
        return
    pick = re.fullmatch(r"/pick (\d)", text)
    if pick and not pending:
        api.send("That question is already closed. Send `next` for a new one.")
        return
    if pick:
        question = find_question(home, pending["qid"])
        opts = choices.options(question) if question else []
        if not 1 <= int(pick.group(1)) <= len(opts):
            api.send("Tap A, B, C or D, or type your answer.")
            return
        text = opts[int(pick.group(1)) - 1]
    if not pending and text.endswith("?"):
        api.send("I am a quiz and log bot, not a chat. Send `next` for a question, /weak or /score for your results, "
                 "/notes for what I saved today, or /help.")
        return
    if not pending:
        _add(home, {"t": "note", "at": now.isoformat(timespec="minutes"), "text": text})
        api.send("Noted.")
        return
    question = find_question(home, pending["qid"])
    ok = bool(question) and _is_right(question, text)
    _add(home, {"t": "answered", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"], "topic": pending["topic"],
                "answer": text, "ok": ok})
    if ok:
        api.send("Right. " + (question["why"] if question else ""))
    else:
        api.send(f"Not quite. Correct answer: {question['answers'][0]}. {question['why']}" if question else "Not quite.")


def _plan_text(home, now):
    day = day_view(home, now.date().isoformat())
    lines = [f"Good morning. {day['weekday']} {day['date']}."]
    lines.append(f"Gym: {day['gym_plan'] or 'rest or free choice'}.")
    if day["classes"]:
        lines.append("Classes: " + "; ".join(day["classes"]))
    if day["tasks"]:
        lines.append("Due today: " + "; ".join(t["goal"] or t["id"] for t in day["tasks"][:5]))
    lines.append("Hard thing first. Questions come hourly from 07:00; answer in a few words.")
    return "\n".join(lines)


def _top3_text(home, now):
    day = day_view(home, now.date().isoformat())
    items = [t["goal"] or t["id"] for t in day["tasks"][:3]]
    items += ["Study block on your hardest subject", "German, 15 minutes", "Gym"][: 3 - len(items)]
    return "Top 3 for today:\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(items, 1))


def daily_grade(home, iso):
    answered = [e for e in read_events(home) if e["t"] == "answered" and e["at"].startswith(iso)]
    right = sum(e["ok"] for e in answered)
    return {"asked": len(answered), "right": right, "wrong": [e for e in answered if not e["ok"]],
            "percent": round(100 * right / len(answered)) if answered else 0}


def _evening_text(home, now):
    iso = now.date().isoformat()
    g = daily_grade(home, iso)
    lines = [f"Day summary {iso}: {g['right']}/{g['asked']} right ({g['percent']}%)."]
    for e in g["wrong"]:
        q = find_question(home, e["qid"])
        if q:
            lines.append(f"Correction: {q['question']} -> {q['answers'][0]}. {q['why']}")
    day = day_view(home, iso)
    if day["hours"]:
        lines.append("Logged: " + ", ".join(f"{h['area']} {h['hours']} h" for h in day["hours"]))
    lines.append("Quote: " + QUOTES[now.toordinal() % len(QUOTES)])
    return "\n".join(lines)


def _once(home, events, now, kind, make, api):
    iso = now.date().isoformat()
    if any(e["t"] == "brief" and e["day"] == iso and e["kind"] == kind for e in events):
        return
    api.send(make(home, now))
    _add(home, {"t": "brief", "day": iso, "kind": kind})


def tick(home, api, chat_id, now):
    """One hourly run. `api` has send(text) and updates(offset) -> list of Telegram updates."""
    events = read_events(home)
    offset = max([e["n"] for e in events if e["t"] == "offset"] or [0])
    try:
        updates = api.updates(offset)
    except Exception:  # a webhook is set (live mode): messages arrive through `reply` instead
        updates = []
    for update in updates:
        offset = max(offset, update["update_id"] + 1)
        message = update.get("message") or {}
        if (message.get("chat") or {}).get("id") == chat_id:
            _handle_reply(home, api, message.get("text"), now)
        tap = update.get("callback_query") or {}
        if ((tap.get("message") or {}).get("chat") or {}).get("id") == chat_id and re.fullmatch(r"pick:\d", str(tap.get("data"))):
            _handle_reply(home, api, "/pick " + tap["data"][5:], now)
    _add(home, {"t": "offset", "n": offset})
    events = read_events(home)
    iso = now.date().isoformat()
    if now.hour == MORNING_HOUR:
        _once(home, events, now, "morning", _plan_text, api)
    elif now.hour == TOP3_HOUR:
        _once(home, events, now, "top3", _top3_text, api)
    elif now.hour == EVENING_HOUR:
        _once(home, events, now, "evening", _evening_text, api)
    if FIRST_HOUR <= now.hour <= LAST_HOUR:
        hour_key = f"{iso}T{now.hour:02d}"
        if not any(e["t"] == "asked" and e["at"].startswith(hour_key) for e in events):
            pending = _pending(events)
            if pending:
                _add(home, {"t": "skipped", "at": now.isoformat(timespec="minutes"), "qid": pending["qid"]})
                events = read_events(home)
            question = _next_question(home, events)
            _send_question(api, question)
            _add(home, {"t": "asked", "at": now.isoformat(timespec="minutes"), "qid": question["qid"], "topic": question["topic"]})


HELP = ("Commands: next (a question now), next <topic> (e.g. next sql), /score (results by topic), /weak (what to repeat), "
        "/notes (saved today), /plan, /summary. Answer the open question by tapping A to D or in a few words, or type a short note. "
        "Voice notes are not read yet: please type.")


def _answers(home):
    return [e for e in read_events(home) if e["t"] == "answered"]


def _score_text(home):
    answered = _answers(home)
    if not answered:
        return "No answers yet. Send `next` to start."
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


def reply(home, api, text, now):
    """Handle one message right now (live mode): a command, or an answer to the open question. No polling."""
    word = " ".join(str(text or "").lower().split())
    if word in ("/start", "/help"):
        api.send(HELP)
    elif word in ("/voice", "voice"):
        api.send("I cannot read voice notes yet. Please type a short answer.")
    elif word == "/score":
        api.send(_score_text(home))
    elif word == "/weak":
        api.send(_weak_text(home))
    elif word == "/notes":
        api.send(_notes_text(home, now))
    elif word.split(" ")[0] in ("next", "/next"):
        topic = word.split(" ", 1)[1] if " " in word else None
        events = read_events(home)
        pending = _pending(events)
        if topic and topic not in {q["topic"] for q in load_bank(home)}:
            api.send("No topic '" + topic[:30] + "'. Topics: " + ", ".join(sorted({q["topic"] for q in load_bank(home)})))
            return
        if pending:
            question = find_question(home, pending["qid"])
        else:
            question = _next_question(home, events, topic)
            _add(home, {"t": "asked", "at": now.isoformat(timespec="minutes"), "qid": question["qid"], "topic": question["topic"]})
        _send_question(api, question)
    elif word == "/plan":
        api.send(_plan_text(home, now))
    elif word == "/summary":
        api.send(_evening_text(home, now))
    else:
        _handle_reply(home, api, text, now)


class TelegramApi:  # pragma: no cover - needs the network and a real bot
    def __init__(self, token, chat_id):
        self.base, self.chat_id = f"https://api.telegram.org/bot{token}", chat_id

    def _call(self, method, **params):
        data = urllib.parse.urlencode(params).encode()
        with urllib.request.urlopen(urllib.request.Request(f"{self.base}/{method}", data=data), timeout=20) as r:
            return json.loads(r.read())

    def send(self, text, buttons=None):
        extra = {"reply_markup": json.dumps({"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in buttons]]})} if buttons else {}
        self._call("sendMessage", chat_id=self.chat_id, text=text[:3900], **extra)

    def updates(self, offset):
        return self._call("getUpdates", offset=offset, timeout=0).get("result", [])


def cmd_telegram(args):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat.lstrip("-").isdigit():
        print("error: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment (see guides/telegram.md).")
        return 2
    now = dt.datetime.fromisoformat(args.at) if args.at else dt.datetime.now(__import__("zoneinfo").ZoneInfo(args.tz)).replace(tzinfo=None)
    api = TelegramApi(token, chat)
    if args.action == "reply":
        reply(Path(args.home), api, os.environ.get("TELEGRAM_TEXT", ""), now)
    else:
        tick(Path(args.home), api, int(chat), now)
    print(f"{args.action} done at {now:%Y-%m-%d %H:%M}")
    return 0
