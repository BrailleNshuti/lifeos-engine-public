"""The brain: questions the system makes itself (no model), timed mock exams, why-I-missed-it causes and an honest grade forecast.

`lifeos forge gen [add]`      computed questions for the topic that needs it most (or --topic); `add` files them into life/hourly.md
`lifeos forge mock`           a timed sheet of fresh questions with no key; give it back with your answers (`1 B 2`, confidence 1-3) to mark it
`lifeos forge miss T CAUSE`   record why you missed something: concept, misread, slip, time or guess
`lifeos forge forecast`       a grade range per exam from mock exams only; hidden until there are three, because quiz answers measure recognition
`lifeos forge facts FILE`     conceptual questions from your own fact table (`group | member; member`), `add` files them
`lifeos forge style FILE`    learn how your university words and marks its exams from a paper (text or pdf); mocks then follow that style in every course
`lifeos forge sql [SHEET ANSWERS]`  SQL tasks on a fresh database; your SQL is run and given step marks
`lifeos forge write RUBRIC [ANSWERS]` written tasks marked against your own concept rubric (keyword check)
`lifeos forge exam TOPIC [SHEET ANSWERS]`  a full paper in the real exam's shape (multiple choice + SQL + written, 90 points) and its mark
`lifeos forge rules`          which wrong-answer rules nobody ever picks (retired after 20 sightings)
`lifeos forge skills`         which question skills are due for practice (half-life memory per skill, fed by mock exams)"""
import datetime as dt
import json
import random
import re
import shutil
import subprocess
from pathlib import Path

from . import examstyle, focus, forge, fullexam, genq, sqldrill, writing

ACTIONS = ("gen", "mock", "miss", "forecast", "facts", "skills", "style", "sql", "write", "exam", "rules")
CAUSES = {"concept": "you did not know the idea: re-read the source, then write it in your own words",
          "misread": "you misread the question: underline the unknown and the units before you start",
          "slip": "the method was right, the arithmetic or sign was not: redo it with the units written at each step",
          "time": "you ran out of time: practise the same item type against a clock",
          "guess": "you guessed: treat it as not known and revisit it in three days"}
SLIP_RULES = {"degree-radian", "sign", "unit", "off-by-one", "forgot-turn", "forgot-bias", "forgot-factor-2", "forgot-padding", "padding-once",
              "sin-cos", "swap", "forgot-angle", "forgot-input", "forgot-relu", "near-miss"}
DUE = 0.85
CONFIDENCE = {1: 0.4, 2: 0.7, 3: 0.9}
GRADES = ((95, 1.0), (90, 1.3), (85, 1.7), (80, 2.0), (75, 2.3), (70, 2.7), (65, 3.0), (60, 3.3), (55, 3.7), (50, 4.0))
TARGET = 2.3
MIN_MOCKS = 3


def grade_for(pct):
    return next((g for floor, g in GRADES if pct >= floor), 5.0)


def _read(path):
    p = Path(path)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.is_file() else []


def _append(home, name, row):
    path = Path(home) / "logs" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def skill_state(home, today):
    """Recall per skill from mock results: the half-life doubles after a right answer and halves after a miss; recall = 2^(-days/half-life)."""
    state = {}
    for r in _read(Path(home) / "logs" / "skillruns.jsonl"):
        half, _ = state.get(r["skill"], (2.0, r["date"]))
        state[r["skill"]] = (min(60.0, half * 2) if r["ok"] else max(0.5, half / 2), r["date"])
    out = {}
    for skill, (half, last) in state.items():
        days = max(0, (today - dt.date.fromisoformat(last)).days)
        out[skill] = round(2 ** (-days / half), 3)
    return out


def target_level(home, topic, window=24):
    """The level to serve next: one above the highest level you get right at least 75% of the time (levels with fewer than 3 recent tries count as passed)."""
    runs = [r for r in _read(Path(home) / "logs" / "skillruns.jsonl") if r["skill"].startswith(topic + ":")][-window:]
    names = {f"{topic}:{g.__name__}": genq.level(g.__name__) for g in genq.GENERATORS.get(topic, ())}
    target = 1
    for lvl in (1, 2, 3):
        rs = [r["ok"] for r in runs if names.get(r["skill"]) == lvl]
        if len(rs) >= 3 and sum(rs) / len(rs) < 0.75:
            return lvl
        target = min(3, lvl + 1) if lvl < 3 else 3
    return target


def rule_stats(home):
    """{rule: (times shown, times picked)} from your marked mocks."""
    out = {}
    for r in _read(Path(home) / "logs" / "rulepicks.jsonl"):
        s, p = out.get(r["rule"], (0, 0))
        out[r["rule"]] = (s + 1, p + (1 if r["picked"] else 0))
    return out


def retired(home, min_shown=20):
    return {rule for rule, (shown, picked) in rule_stats(home).items() if shown >= min_shown and picked == 0}


def generate(topic, count, seed, home=None, today=None):
    """Up to `count` distinct computed questions; skills that are due (low recall) or unseen come up more often."""
    recall = skill_state(home, today) if home and today else {}
    n = len(genq.GENERATORS.get(topic, ()))
    names = [f"{topic}:{g.__name__}" for g in genq.GENERATORS.get(topic, ())]
    target = target_level(home, topic) if home else 3
    fit = {t: (2.0 if t == target else 1.0 if t < target else 0.25) for t in (1, 2, 3)}
    weights = [(1 + 3 * (1 - recall.get(name, 0.5))) * fit[genq.level(g.__name__)] for name, g in zip(names, genq.GENERATORS.get(topic, ()))]
    genq.RETIRED = retired(home) if home else set()
    rng = random.Random(f"{topic}:{seed}:pick")
    out, seen, tries = [], set(), 0
    while n and len(out) < count and tries < count * 8:
        which = rng.choices(range(n), weights=weights)[0]
        q = genq.make(topic, seed * 1000 + tries, which=which)
        tries += 1
        if q and q["question"] not in seen:
            seen.add(q["question"])
            out.append(q)
    return out


def _topic(args, home, today):
    return (args.topic or focus.pick_topic(home, today, only=set(genq.topics()), seed=args.seed) or "robotics").lower()


def add_lines(home, lines, today):
    """File lines into life/hourly.md after the forge check (format, three distinct wrong options, no duplicates)."""
    good, bad = forge.check(home, lines)
    if good:
        target = Path(home) / "life" / "hourly.md"
        old = target.read_text(encoding="utf-8-sig") if target.is_file() else ""
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(old.rstrip("\n") + f"\n# brain {today.isoformat()}\n" + "\n".join("- " + g for g in good) + "\n", encoding="utf-8")
    return len(good), len(bad)


def _numbers(text):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", str(text))]


def same_answer(given, truth):
    """Free-entry check: the same numbers within a small tolerance (units ignored), or the same words."""
    a, b = _numbers(given), _numbers(truth)
    if b:
        return len(a) == len(b) and all(abs(x - y) <= max(0.011, abs(y) * 0.005) for x, y in zip(a, b))
    return re.sub(r"\W+", " ", str(given).lower()).strip() == re.sub(r"\W+", " ", str(truth).lower()).strip()


def mock(args, home, today):
    topic = _topic(args, home, today)
    qs = generate(topic, args.count, args.seed, home, today)
    if not qs:
        print(f"No generator for {topic}. Topics with one: {', '.join(genq.topics())}")
        return 1
    style = examstyle.load(home)
    qs = [examstyle.frame(q, style, any(ch.isdigit() for ch in q["answer"])) for q in qs]
    rng = random.Random(args.seed)
    key, options, ask, opts = {}, [], [], []
    for n, q in enumerate(qs, 1):
        letters = [q["answer"]] + list(q["wrong"])
        rng.shuffle(letters)
        key[str(n)] = "ABCD"[letters.index(q["answer"])]
        options.append({"ABCD"[i]: t for i, t in enumerate(letters)})
        ask.append(f"{n}. {q['question']}")
        opts.append(f"{n}. {q['question']}\n" + "\n".join(f"   {'ABCD'[i]}) {t}" for i, t in enumerate(letters)))
    base = Path(home) / "reviews" / f"mock-{topic}-{today.isoformat()}"
    base.parent.mkdir(parents=True, exist_ok=True)
    total = sum(q.get("points", 0) for q in qs)
    minutes = examstyle.minutes(style, total) if style else max(5, round(len(qs) * 90 / 45))
    extra = (f"Maximum: {total} points. " + " ".join(examstyle.rules(style, topic)) + "\n") if style else ""
    head = (f"# Mock exam: {topic} · {today.isoformat()}\nTime: {minutes} minutes, no AI, no feedback until you finish.\n{extra}"
            "Round 1: write your own answer first, as `3: 3.46 m @2` (question, answer, @confidence 1 unsure, 2 fairly, 3 certain). "
            "Round 2 (only for what you could not solve): the options are in the .options.md file; answer as `3 B 2`.\n\n")
    base.with_suffix(".md").write_text(head + "\n\n".join(ask) + "\n", encoding="utf-8")
    base.with_suffix(".options.md").write_text(f"# Options · {topic}\n\n" + "\n\n".join(opts) + "\n", encoding="utf-8")
    base.with_suffix(".key.json").write_text(json.dumps({"topic": topic, "key": key, "options": options, "why": [q["explanation"] for q in qs],
                                                          "answers": [q["answer"] for q in qs], "skills": [q["skill"] for q in qs],
                                                          "tags": [q["tags"] for q in qs], "points": [q.get("points", 0) for q in qs]}, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {base.with_suffix('.md')} ({len(qs)} questions, {minutes} minutes; options in {base.with_suffix('.options.md').name}). Mark it: lifeos forge mock {base.with_suffix('.md')} <your answers file>")
    return 0


def mark(args, home, today):
    sheet = Path(args.arg)
    info = json.loads(sheet.with_suffix(".key.json").read_text(encoding="utf-8"))
    ok, said, conf, free = {}, {}, {}, set()
    for raw in Path(args.answers).read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^\s*(\d+)\s*(?:[.:)\-]\s*|\s+)(.+?)\s*(?:@\s*([123]))?\s*$", raw)
        if not m or m.group(1) not in info["key"]:
            continue
        n, body = m.group(1), m.group(2).strip()
        letter = re.fullmatch(r"([A-Da-d])(?:\s+([123]))?", body)
        if letter:
            said[n] = info["options"][int(n) - 1].get(letter.group(1).upper(), "")
            ok[n] = letter.group(1).upper() == info["key"][n]
            level = letter.group(2) or m.group(3)
        else:
            said[n], level = body, m.group(3)
            ok[n] = same_answer(body, info["answers"][int(n) - 1])
            free.add(n)
        if level:
            conf[n] = CONFIDENCE[int(level)]
    total, right = len(info["key"]), sum(ok.values())
    brier = [(conf[n] - (1 if ok[n] else 0)) ** 2 for n in conf]
    _append(home, "mocks.jsonl", {"date": today.isoformat(), "topic": info["topic"], "n": total, "right": right,
                                  "brier": round(sum(brier) / len(brier), 3) if brier else None, "free": len(free)})
    tagged = 0
    for n in info["key"]:
        i = int(n) - 1
        _append(home, "skillruns.jsonl", {"date": today.isoformat(), "skill": info["skills"][i], "ok": bool(ok.get(n))})
        if n in said:
            for opt, rule in info["tags"][i].items():
                if rule != "near-miss":
                    _append(home, "rulepicks.jsonl", {"date": today.isoformat(), "rule": rule, "picked": opt == said[n] or same_answer(said[n], opt) and n in free})
        if ok.get(n):
            continue
        sure = " (you were certain: an illusion of knowing)" if conf.get(n, 0) >= 0.9 else ""
        rule = _rule(said.get(n, ""), info["tags"][i])
        why = ""
        if rule:
            cause = "slip" if rule in SLIP_RULES else "concept"
            _append(home, "misses.jsonl", {"date": today.isoformat(), "topic": info["topic"], "cause": cause, "rule": rule})
            tagged += 1
            why = f" Looks like: {rule} ({cause})."
        print(f"- question {n}: " + (f"you said {said[n]}, " if n in said else "no answer, ") + f"right is {info['answers'][i]}{sure}.{why} {info['why'][i]}")
    pts = info.get("points") or []
    score = f" {sum(pts[int(n) - 1] for n in ok if ok[n])} of {sum(pts)} points." if sum(pts) else ""
    print(f"{info['topic']}: {right} of {total} right ({100 * right // total}%);{score} {len(free)} answered in your own words first. {tagged} miss(es) tagged automatically.")
    left = total - right - tagged
    if left > 0:
        print(f"For the {left} the system could not classify: lifeos forge miss {info['topic']} <concept|misread|slip|time|guess>")
    return 0


def _rule(said, tags):
    """The error rule behind a wrong answer: the option it matches, or a free number matching a wrong option's numbers."""
    if said in tags:
        return tags[said]
    given = _numbers(said)
    for text, rule in tags.items():
        if given and same_answer(said, text):
            return rule
    return None


def style(args, home, today):
    if not args.arg:
        print(examstyle.summary(examstyle.load(home)))
        return 0
    src = Path(args.arg)
    if src.suffix.lower() == ".pdf":
        exe = shutil.which("pdftotext")
        if not exe:
            print("Reading a pdf needs pdftotext; give a text copy instead.")
            return 1
        text = subprocess.run([exe, "-layout", str(src), "-"], capture_output=True, text=True, check=False).stdout
    else:
        text = src.read_text(encoding="utf-8-sig")
    profile = examstyle.learn(text, examstyle.load(home))
    examstyle.save(home, profile)
    print(examstyle.summary(profile))
    return 0


def sql(args, home, today):
    if args.arg and args.answers:
        lines, earned, total = sqldrill.mark_sheet(args.arg, args.answers)
        print("\n".join(lines))
        print(f"SQL: {earned:g} of {total} points.")
        return 0
    mpp = examstyle.load(home).get("minutes_per_point") or 1.0
    sheet, tasks = sqldrill.write_sheet(home, args.count, args.seed, today.isoformat(), mpp)
    print(f"wrote {sheet} ({len(tasks)} tasks, {sum(t['points'] for t in tasks)} points). Answer as `1: SELECT ...` and mark: lifeos forge sql {sheet} <answers file>")
    return 0


def write(args, home, today):
    if not args.arg:
        print("Give a rubric file: lifeos forge write <rubric> [answers]")
        return 1
    if not args.answers:
        print(writing.sheet(args.arg))
        return 0
    lines, earned, total, gaps = writing.mark_file(args.arg, args.answers)
    for topic, concept in gaps:
        _append(home, "misses.jsonl", {"date": today.isoformat(), "topic": topic, "cause": "concept", "rule": f"missing:{concept}"})
    print("\n".join(lines))
    print(f"Written: {earned:g} of {total:g} points (keyword check; compare with the master solution).")
    return 0


def exam(args, home, today):
    style = examstyle.load(home)
    if args.answers and args.arg and Path(args.arg).suffix == ".md":
        lines, parts, picks, runs, gaps, topic = fullexam.mark(args.arg, args.answers)
        for rule, picked in picks:
            _append(home, "rulepicks.jsonl", {"date": today.isoformat(), "rule": rule, "picked": picked})
        for skill, ok in runs:
            _append(home, "skillruns.jsonl", {"date": today.isoformat(), "skill": skill, "ok": ok})
        for t, concept in gaps:
            _append(home, "misses.jsonl", {"date": today.isoformat(), "topic": t, "cause": "concept", "rule": f"missing:{concept}"})
        got, top = sum(v[0] for v in parts.values()), sum(v[1] for v in parts.values())
        pct = 100 * got / top if top else 0
        _append(home, "mocks.jsonl", {"date": today.isoformat(), "topic": topic, "n": top, "right": got, "brier": None, "free": 0, "full": True})
        print("\n".join(lines))
        print("; ".join(f"{k}: {v[0]:g}/{v[1]:g}" for k, v in parts.items()))
        print(f"{topic}: {got:g} of {top:g} points ({int(pct)}%), grade about {grade_for(pct)} on the mock scale. Written parts are keyword-marked: read the master solution for depth.")
        return 0
    topic = (args.arg or args.topic or "database").lower()
    sheet, total = fullexam.build(home, topic, args.seed, today.isoformat(), style)
    print(f"wrote {sheet} ({total:g} points). Mark it: lifeos forge exam {sheet} <answers file>")
    return 0


def rules(home):
    stats = rule_stats(home)
    gone = retired(home)
    if not stats:
        print("No rule sightings yet: mark a mock first.")
        return 0
    for rule, (shown, picked) in sorted(stats.items(), key=lambda kv: kv[1][1] / max(kv[1][0], 1)):
        flag = "RETIRED" if rule in gone else "ok     "
        print(f"{flag} {rule}: picked {picked} of {shown} times")
    print(f"Retired rules ({len(gone)}) are replaced by near misses. A rule is retired after 20 sightings with no pick.")
    return 0


def skills(home, today):
    rec = skill_state(home, today)
    if not rec:
        print("No skill history yet: mark a mock exam first (`lifeos forge mock`).")
        return 0
    for t in sorted({k.split(":")[0] for k in rec if k.split(":")[0] in genq.GENERATORS}):
        print(f"level {target_level(home, t)} next for {t}")
    for skill, r in sorted(rec.items(), key=lambda kv: kv[1]):
        print(f"{'DUE ' if r < DUE else 'ok  '}{skill}  recall {int(r * 100)}%")
    return 0


def facts(args, home, today):
    text = Path(args.arg).read_text(encoding="utf-8-sig")
    topic = (args.topic or Path(args.arg).stem).lower()
    qs = genq.facts_questions(topic, text, args.count, args.seed)
    if not qs:
        print("Need at least two groups with two members each: `group | member; member; member`.")
        return 1
    lines = [genq.line(q) for q in qs]
    if args.answers == "add":
        added, rejected = add_lines(home, lines, today)
        print(f"{topic}: added {added}, rejected {rejected}")
    else:
        print("\n".join(lines))
    return 0


def miss(args, home, today):
    topic, cause = (args.arg or "").lower(), (args.answers or "").lower()
    if cause not in CAUSES or not topic:
        print("Usage: lifeos forge miss <topic> <" + "|".join(CAUSES) + ">")
        return 1
    _append(home, "misses.jsonl", {"date": today.isoformat(), "topic": topic, "cause": cause})
    mine = [r["cause"] for r in _read(Path(home) / "logs" / "misses.jsonl") if r.get("topic") == topic]
    counts = sorted(((mine.count(c), c) for c in CAUSES if c in mine), reverse=True)
    print(f"{topic}: " + ", ".join(f"{c} {n}" for n, c in counts) + f". Biggest cause: {counts[0][1]}: {CAUSES[counts[0][1]]}.")
    return 0


def forecast(home, today):
    rows = _read(Path(home) / "logs" / "mocks.jsonl")
    exams = {r["topic"]: r for r in focus.read_exams(home, today)}
    print("Grade forecast from mock exams only (quiz answers measure recognition, not exam skill).")
    topics = sorted({r["topic"] for r in rows} | set(exams))
    for t in topics:
        mine = [100 * r["right"] / r["n"] for r in rows if r["topic"] == t][-MIN_MOCKS:]
        when = f", exam {exams[t]['date']}" if t in exams else ""
        if len(mine) < MIN_MOCKS:
            print(f"- {t}{when}: hidden until {MIN_MOCKS} mock exams ({len(mine)} so far). A forecast from fewer would be a guess.")
            continue
        lo, hi = max(0, min(mine) - 5), min(100, max(mine) + 5)
        glo, ghi = grade_for(hi), grade_for(lo)
        gap = "on target" if ghi <= TARGET else f"{round(ghi - TARGET, 1)} above the {TARGET} target in the worst case"
        print(f"- {t}{when}: {int(lo)}-{int(hi)}% in mocks, grade {glo} to {ghi}; {gap}. Mocks are fresh questions; real exams also test explanations, so keep the margin.")
    return 0


def run(args, home, today):
    if args.action == "gen":
        topic = _topic(args, home, today)
        qs = generate(topic, args.count, args.seed, home, today)
        lines = [genq.line(q) for q in qs]
        if not lines:
            print(f"No generator for {topic}. Topics with one: {', '.join(genq.topics())}")
            return 1
        if args.arg == "add":
            added, rejected = add_lines(home, lines, today)
            print(f"{topic}: added {added}, rejected {rejected} (duplicates or weak lines)")
        else:
            print("\n".join(lines))
        return 0
    if args.action == "mock":
        return mark(args, home, today) if args.arg and args.answers else mock(args, home, today)
    if args.action == "miss":
        return miss(args, home, today)
    if args.action == "facts":
        return facts(args, home, today)
    if args.action == "skills":
        return skills(home, today)
    if args.action == "exam":
        return exam(args, home, today)
    if args.action == "rules":
        return rules(home)
    if args.action == "sql":
        return sql(args, home, today)
    if args.action == "write":
        return write(args, home, today)
    if args.action == "style":
        return style(args, home, today)
    return forecast(home, today)
