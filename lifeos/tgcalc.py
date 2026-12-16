"""/calc on the phone: one exam calculation with fresh numbers, marked with rounding tolerance, then the worked solution.

Only calculations of lessons already taught are offered (`/calc` all courses, `/calc de`, `/calc itp`, `/calc db`), and never
for a course whose exam is behind. Not-yet-mastered calculations come first (mastered = right on two different days, last answer
right), then the least practised. `/calc stats` lists each calculation's state. Events: `calcask` and `calcmark` in the log."""
import datetime as dt

from . import daily, examcalc, fullexam, lessonplan, tgreceipt

CODES = {"db": "db", "de": "de", "itp": "itp", "ita": "ita"}


def _taught(home, today):
    out = set()
    for row in daily.load(home):
        parts = row["lesson"].split("-")
        if row.get("track") == lessonplan.TRACK and len(parts) > 2 and row.get("date", "") <= today.isoformat():
            out.add(f"{parts[1]}-{parts[2]}")
    return out


def stats(events):
    """{generator: {"n", "right_days", "last"}} from the calcmark events."""
    out = {}
    for e in events:
        if e.get("t") == "calcmark" and e.get("gen") and not e.get("skipped"):
            s = out.setdefault(e["gen"], {"n": 0, "right_days": set(), "last": None})
            s["n"] += 1
            s["last"] = bool(e.get("ok"))
            if e.get("ok"):
                s["right_days"].add(str(e.get("at", ""))[:10])
    return out


def mastered(s):
    return bool(s) and len(s["right_days"]) >= 2 and s["last"] is True


def available(home, today, course=None):
    taught, done = _taught(home, today), lessonplan.taken(home, today)
    probe = {name: examcalc.make(name, 0) for name in examcalc.GENERATORS}
    return [name for name, q in sorted(probe.items()) if q["lesson"] in taught and examcalc.course_of(q) not in done
            and (course is None or q["lesson"].startswith(course + "-"))]


def choose(home, events, today, course=None):
    st, names = stats(events), available(home, today, course)
    asked = sum(1 for e in events if e.get("t") == "calcask")
    if not names:
        return None
    ranked = sorted(names, key=lambda n: (mastered(st.get(n)), st.get(n, {}).get("last") is not False, st.get(n, {}).get("n", 0)))
    top = [n for n in ranked if ranked.index(n) < 3]  # rotate among the three most needed, so one weak item does not repeat forever
    return top[asked % len(top)]


def command(home, api, word, now, events):
    """/calc ... or /papers (today's mock papers, as in the 06:00 plan)."""
    if word.startswith("/papers"):
        api.send("\n".join(fullexam.paper_lines(home, now.date())) or "No mock papers today.")
    else:
        ask(home, api, word, now, events)


def ask(home, api, word, now, events):
    arg = word.split(" ", 1)[1].strip() if " " in word else ""
    if arg == "stats":
        api.send(stats_text(home, events, now.date()))
        return
    course = CODES.get(arg)
    if arg and not course:
        api.send("Use /calc, /calc db, /calc de, /calc itp or /calc stats.")
        return
    name = choose(home, events, now.date(), course)
    if not name:
        api.send("No calculation is taught yet for that course: they open with their lesson.")
        return
    seed = int(now.strftime("%y%m%d%H%M")) * 100 + sum(1 for e in events if e.get("t") == "calcask") % 100
    q = examcalc.make(name, seed)
    tgreceipt.append(home, {"t": "calcask", "at": now.isoformat(timespec="minutes"), "gen": name, "seed": seed,
                            "topic": examcalc.course_of(q)})
    api.send(f"🧮 {q['prompt']}\nReply with the number (lesson {q['lesson']}).")


def mark(home, api, drill, text, now, events):
    q = examcalc.make(drill["gen"], drill["seed"])
    ok = examcalc.check(q, text)
    tgreceipt.append(home, {"t": "calcmark", "at": now.isoformat(timespec="minutes"), "gen": drill["gen"], "ok": ok,
                            "earned": int(ok), "points": 1, "topic": examcalc.course_of(q)})
    s = stats(events + [{"t": "calcmark", "gen": drill["gen"], "ok": ok, "at": now.isoformat(timespec="minutes")}]).get(drill["gen"])
    state = "mastered" if mastered(s) else f"right on {len(s['right_days'])} of 2 days to master"
    head = "✅ Right." if ok else f"❌ Not quite. Answer: {q['answer']:g}." if isinstance(q["answer"], float) else f"❌ Not quite. Answer: {q['answer']}."
    api.send(f"{head}\nWorked: {q['solution']}\n{q['name']}: {state}. Send /calc for another.")


def stats_text(home, events, today):
    st, names = stats(events), available(home, today)
    if not names:
        return "No calculation is taught yet: they open with their lesson."
    lines = [f"🧮 Calculations: {sum(mastered(st.get(n)) for n in names)}/{len(names)} mastered (right on 2 days)."]
    for n in names:
        s = st.get(n)
        lines.append(f"- {n}: " + ("mastered" if mastered(s) else f"{len(s['right_days'])} right day(s), last {'right' if s['last'] else 'wrong'}"
                                   if s else "not tried"))
    return "\n".join(lines)


def eod_line(events, today):
    """22:00: how many calculations were answered today and how many were right (empty when none)."""
    day = today.isoformat() if isinstance(today, dt.date) else str(today)
    rows = [e for e in events if e.get("t") == "calcmark" and str(e.get("at", "")).startswith(day) and not e.get("skipped")]
    return [f"🧮 Calculations today: {sum(bool(e.get('ok')) for e in rows)}/{len(rows)} right."] if rows else []
