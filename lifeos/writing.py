"""Written answers marked by your own mark scheme, no model: each task lists the points a full answer must make.

Rubric lines (in your own words): `topic | points | task | concept: keyword, keyword; concept=2: keyword`, optionally followed by
`| L: db-07` (the lesson it traces to), `| model: a model answer` and `| src: paper-01#15` (a practice-paper part).
A concept counts when its name or one of its keywords appears (only a keyword when it has a weight or a number to compute),
not negated, inside a sentence of at least three words that is not just a list of keywords (a worked calculation may be).
`=2` gives a concept its share of the points (default: equal shares). Repeated sentences and long filler cost a little, and
every point gets one feedback line. What this cannot judge: whether the sentence around a keyword
is true or well argued. Compare with the model answer.
"""
import re
from pathlib import Path

META = ("l", "model", "src")
CONTEXT_WORDS = 3  # a key term counts only inside a sentence of at least this many words
LIST_SHARE = 0.85  # a sentence made almost only of keywords is a list, not an explanation
FILLER_SENTENCES = 4  # this many sentences without any point, and more than half of all, is padding
_SPLIT = r"(?<!e\.g\.)(?<!i\.e\.)(?<=[.!?])\s+|\n+"  # "e.g." does not end a sentence


def _concepts(text):
    out = []
    for c in text.split(";"):
        label, _, keys = c.partition(":")
        name, _, weight = label.strip().partition("=")
        name = name.strip()
        if name:
            w = float(weight) if re.fullmatch(r"\d+(\.\d+)?", weight.strip()) else 1
            given = [k.strip().lower() for k in keys.split(",") if k.strip()]
            numeric = any(re.search(r"\d", k) for k in given)  # a result to compute: the number counts, not the concept's name
            named = not numeric and not (weight.strip() and given)  # in a weighted scheme the name is only a label
            out.append({"label": name, "weight": int(w) if w == int(w) else w, "keys": ([name.lower()] if named else []) + given,
                        "numeric": numeric})
    return out


def _meta(part):
    key, _, value = part.partition(":")
    key, value = key.strip().lower(), value.strip()
    if key in META and value and (key != "l" or re.fullmatch(r"[a-z]+-\d{2}", value)):
        return key, value
    return None


def parse(text):
    tasks = []
    for raw in text.splitlines():
        parts = [p.strip() for p in raw.split("|")]
        if raw.lstrip().startswith("#") or len(parts) < 4 or not parts[1].replace(".", "").isdigit():
            continue
        meta = dict(m for m in map(_meta, parts[3:]) if m)
        concepts = _concepts("|".join(p for p in parts[3:] if not _meta(p)))
        if concepts:
            tasks.append({"topic": parts[0].lower(), "points": float(parts[1]), "task": parts[2], "concepts": concepts,
                          "lesson": meta.get("l"), "model": meta.get("model", ""), "src": meta.get("src")})
    return tasks


NEGATIONS = ("not", "no", "never", "without", "isn't", "isnt", "doesn't", "doesnt", "don't", "dont", "cannot", "nor")


ADMISSIONS = ("do not know", "don't know", "dont know", "no idea", "not sure", "just a guess")


def _has(low, key):
    """The keyword as a whole word (a plural s is fine) and not negated in the three words before it."""
    for m in re.finditer(r"(?<![\w'])" + re.escape(key) + r"(?:s|es|ed|d|ing)?(?![\w'])", low):
        before = re.findall(r"[\w']+", low[:m.start()])[-3:]
        if not any(w in NEGATIONS for w in before):
            return True
    return False


def _sentences(low):
    """Sentences (split at . ! ? before a space, and at line breaks), each once; and whether any sentence was repeated."""
    raw = [s.strip() for s in re.split(_SPLIT, low) if re.findall(r"[\w']+", s)]
    seen, out = set(), []
    for s in raw:
        norm = " ".join(re.findall(r"[\w']+", s))
        if norm not in seen:
            seen.add(norm)
            out.append(s)
    return out, len(raw) > len(out)


def _keywords(task):
    return {w for c in task["concepts"] for k in c["keys"] for w in re.findall(r"[\w']+", k.lower())}


def _in_context(sentence, keys, numeric=False):
    """Long enough, and not a bare keyword list (a worked calculation is dense by nature, so a number to compute skips that)."""
    words = re.findall(r"[\w']+", sentence)
    return len(words) >= CONTEXT_WORDS and (numeric or sum(w in keys for w in words) / len(words) <= LIST_SHARE)


def _shares(task):
    total = sum(c.get("weight", 1) for c in task["concepts"]) or 1
    return {c["label"]: task["points"] * c.get("weight", 1) / total for c in task["concepts"]}


def _found(task, sentences, keys):
    hit, bare = [], []
    for c in task["concepts"]:
        named = [s for s in sentences if any(_has(s, k) for k in c["keys"])]
        if any(_in_context(s, keys, c.get("numeric")) for s in named):
            hit.append(c["label"])
        elif named:
            bare.append(c["label"])
    return hit, bare


def _cap(task, low, words, keys):
    cap = min(1.0, len(words) / (2 * len(task["concepts"])))
    if words and sum(1 for w in words if w in keys) / len(words) > LIST_SHARE:
        cap = min(cap, 0.3)
    if any(p in low for p in ADMISSIONS):
        cap = min(cap, 0.5)  # an admission such as "I do not know the rest" earns at most half
    return cap


def _lines(task, share, hit, bare):
    out = []
    for c in task["concepts"]:
        pts = round(share[c["label"]], 2)
        if c["label"] in hit:
            out.append(f"✓ {c['label']} {pts:g}/{pts:g}")
        elif c["label"] in bare:
            out.append(f"✗ {c['label']} 0/{pts:g}: named but not in a full sentence; explain it.")
        else:
            out.append(f"✗ {c['label']} 0/{pts:g}: expected, e.g. {', '.join([k for k in c['keys'] if k != c['label'].lower()][:2] or c['keys'][:1])}.")
    return out


def mark_detail(task, answer):
    """{earned, points, hit, missing, lines}: one feedback line per point of the scheme, then caps and padding."""
    low = re.sub(r"(?<=\d)[,'](?=\d{3}(?!\d))", "", str(answer).lower())  # 13,500 and 13500 are the same number
    sentences, repeated = _sentences(low)
    keys = _keywords(task)
    share = _shares(task)
    hit, bare = _found(task, sentences, keys)
    words = [w for s in sentences for w in re.findall(r"[\w']+", s)]
    full = sum(share[h] for h in hit)
    got = min(full, task["points"] * _cap(task, low, words, keys))
    filler = [s for s in sentences if not any(_has(s, k) for c in task["concepts"] for k in c["keys"])]
    padded = repeated or (len(filler) >= FILLER_SENTENCES and len(filler) * 2 > len(sentences))
    lines = _lines(task, share, hit, bare)
    if got < full:
        lines.append(f"capped at {round(got * 2) / 2:g}: too short, a keyword list, or an admission of not knowing.")
    if padded and got:
        got = max(0.0, got - max(0.5, round(task["points"] * 0.1 * 2) / 2))
        lines.append("padding: repeated or off-point sentences cost marks; keep to the points asked.")
    return {"earned": round(got * 2) / 2, "points": task["points"], "hit": hit,
            "missing": [c["label"] for c in task["concepts"] if c["label"] not in hit], "lines": lines}


def mark(task, answer):
    """(earned, hit concepts, missing concepts): see mark_detail."""
    d = mark_detail(task, answer)
    return d["earned"], d["hit"], d["missing"]


def report(task, answer):
    """The phone text after a written answer: score, one line per point, the model answer when points were lost."""
    d = mark_detail(task, answer)
    model = f"\nModel answer: {task['model']}" if task.get("model") and d["earned"] < d["points"] else ""
    lesson = f" (lesson {task['lesson']})" if task.get("lesson") else ""
    return (f"{d['earned']:g}/{d['points']:g}{lesson}\n" + "\n".join(d["lines"]) + model
            + "\n(Checked against the mark scheme by key terms in sentences; it cannot judge whether a sentence is true.)")


def sheet(path):
    tasks = parse(Path(path).read_text(encoding="utf-8-sig"))
    total = sum(t["points"] for t in tasks)
    body = [f"# Written tasks\nMaximum: {total:g} points. Write in full sentences, answer file `1: <text>`, `2: ...`. "
            "Mark: lifeos forge write <rubric> <answers file>\n"]
    body += [f"{i}. ({t['points']:g} points) {t['task']}" for i, t in enumerate(tasks, 1)]
    return "\n".join(body)


def _answers(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^\s*(\d+)\s*[:.)]\s?(.*)$", line)
        if m and int(m.group(1)) == len(out) + 1:
            cur = int(m.group(1))
            out[cur] = m.group(2) + "\n"
        elif cur:
            out[cur] += line + "\n"
    return out


def mark_file(rubric, answers):
    """(lines, earned, total, [(topic, missing concept)])"""
    tasks = parse(Path(rubric).read_text(encoding="utf-8-sig"))
    given = _answers(Path(answers).read_text(encoding="utf-8-sig"))
    lines, earned, gaps = [], 0.0, []
    for i, t in enumerate(tasks, 1):
        got, hit, missing = mark(t, given.get(i, ""))
        earned += got
        gaps += [(t["topic"], m) for m in missing]
        lines.append(f"{i}. {got:g}/{t['points']:g}" + (f" · missing: {', '.join(missing)}" if missing else " · all concepts present"))
    return lines, earned, sum(t["points"] for t in tasks), gaps
