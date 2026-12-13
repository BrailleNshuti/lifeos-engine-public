"""How the university asks: learn the style of real exam papers and apply it to every course.

Only counts and conventions are kept in life/exam-style.json (task formats and their points, command verbs,
marking rule, minutes per point, option count, absolute-word habit in options). No exam text is stored.
"""
import json
import re
from pathlib import Path

VERBS = ("Calculate", "Compute", "Describe", "State", "Explain", "Select", "Write", "Show", "Determine", "Derive", "Name", "Compare",
         "List", "Identify", "Define", "Give", "Sketch", "Evaluate", "Justify", "Draw", "Prove")
ABSOLUTES = re.compile(r"\b(always|never|cannot|must|only|none|all|independently|identical|any)\b", re.I)
NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def path(home):
    return Path(home) / "life" / "exam-style.json"


def load(home):
    try:
        return json.loads(path(home).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(home, profile):
    path(home).parent.mkdir(parents=True, exist_ok=True)
    path(home).write_text(json.dumps(profile, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def _tasks(text):
    heads = list(re.finditer(r"^TASK\s+\S+\s*[—–-]\s*([A-Z][A-Z ]+?)\s*:", text, re.M))
    for i, m in enumerate(heads):
        block = text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        pts = re.search(r"(\d+)\s+points?\s*;", block)
        yield m.group(1).strip().lower(), int(pts.group(1)) if pts else None


def _clean(body):
    skip = re.compile(r"^(MASTERSOLUTION|Marked out of.*|[A-Z]{6,}\d\w*.*|EXAMID.*|Select one:|\d{2}\.\d{2}\.\d{4}.*|\d+/\d+)$")
    return [l.strip() for l in body.splitlines() if len(l.strip()) > 3 and not skip.match(l.strip())]


def _moodle(text, p):
    """The online-exam layout: 'QUESTION n OF m', 'Marked out of 3.00', 'Select one:', 'The correct answer is:'. Counts only."""
    blocks = re.split(r"QUESTION\s+\d+\s+OF\s+\d+", text)[1:]
    fm, stems = p.setdefault("formats", {}), p.setdefault("stems", {})
    for b in blocks:
        pts = re.search(r"Marked out of\s*([\d.]+)", b)
        mc = "Select one:" in b
        f = fm.setdefault("multiple choice" if mc else "written", {"n": 0, "points": []})
        f["n"] += 1
        if pts:
            f["points"].append(int(float(pts.group(1))))
        head = _clean(b.split("Select one:")[0] if mc else b)
        if head:
            w = re.match(r"[A-Za-z]+", head[0])
            if w:
                stems[w.group(0).lower()] = stems.get(w.group(0).lower(), 0) + 1
        if mc:
            p["mc_n"] = p.get("mc_n", 0) + 1
            if re.search(r"\b(incorrect|not|cannot|never)\b", " ".join(head), re.I):
                p["stem_negative"] = p.get("stem_negative", 0) + 1
            parts = b.split("Select one:", 1)[1].split("The correct answer is:")
            region, right = " ".join(_clean(parts[0])), " ".join(_clean(parts[1])) if len(parts) > 1 else ""
            if right:
                a_c = len(ABSOLUTES.findall(right))
                p["abs_correct"] = p.get("abs_correct", 0) + a_c
                p["abs_wrong"] = p.get("abs_wrong", 0) + max(0, len(ABSOLUTES.findall(region)) - a_c)
                wrong_avg = max(1, (len(region) - len(right)) / 3)
                p.setdefault("len_ratio", []).append(round(len(right) / wrong_avg, 2))


def learn(text, profile):
    """Add what one exam paper shows to the profile (counts and conventions only)."""
    p = json.loads(json.dumps(profile)) if profile else {}
    p["sources"] = p.get("sources", 0) + 1
    if "Marked out of" in text:
        _moodle(text, p)
    fm = p.setdefault("formats", {})
    for name, pts in _tasks(text):
        f = fm.setdefault(name, {"n": 0, "points": []})
        f["n"] += 1
        if pts is not None:
            f["points"].append(pts)
    p.setdefault("parts", []).extend(int(x) for x in re.findall(r"^\s*\([a-z]\)\s*(\d+)\s+points?\.", text, re.M))
    verbs = p.setdefault("verbs", {})
    for v in re.findall(r"(?:^|[.?!]\s)\s*(%s)\b" % "|".join(VERBS), text, re.M):
        verbs[v.lower()] = verbs.get(v.lower(), 0) + 1
    t = re.search(r"Time:\s*(\d+)\s*minutes.*?Maximum:\s*(\d+)", text, re.S)
    if t and int(t.group(2)):
        p["minutes_per_point"] = round(int(t.group(1)) / int(t.group(2)), 2)
    opts = re.findall(r"^\s*[☐□○]?\s*([A-F])\.\s+(.+)$", text, re.M)
    if opts:
        p["options"] = max(p.get("options", 0), len({letter for letter, _ in opts[:6]}))
        p["absolutes"] = p.get("absolutes", 0) + sum(1 for _, o in opts if ABSOLUTES.search(o))
        p["option_lines"] = p.get("option_lines", 0) + len(opts)
    if re.search(r"incorrect, missing or multiple|earns 0 points", text):
        p["wrong_is_zero"] = True
    c = p.setdefault("conventions", {})
    c["units"] = c.get("units", False) or bool(re.search(r"\bunits?\b", text))
    c["formula_sheet"] = c.get("formula_sheet", False) or "formula sheet" in text.lower()
    c["calculator"] = c.get("calculator", False) or "calculator" in text.lower()
    d = re.search(r"(\w+)\s+decimal places", text)
    if d:
        c["decimals"] = int(d.group(1)) if d.group(1).isdigit() else NUMWORDS.get(d.group(1).lower(), c.get("decimals"))
    return p


def _mean(xs):
    return int(sum(xs) / len(xs) + 0.5) if xs else 0


def points(profile, numeric):
    """Typical points for a calculation part or a single-choice question in this paper style."""
    if numeric:
        return _mean(profile.get("parts", [])) or 4
    fm = profile.get("formats", {})
    return _mean((fm.get("single choice") or fm.get("multiple choice") or {}).get("points", [])) or 3


def frame(q, profile, numeric):
    """The question worded the way the paper words it: the points, and 'Select one answer only' for choice questions."""
    if not profile:
        return q
    n = points(profile, numeric)
    text = q["question"].rstrip()
    if not numeric:
        text += " Select one answer only."
    return {**q, "question": f"{text} ({n} points)", "points": n}


def minutes(profile, total_points):
    return round(total_points * (profile.get("minutes_per_point") or 1.0))


PHYSICAL = {"robotics", "cloud"}


def rules(profile, topic=""):
    """The instruction lines for a mock sheet, taken from the learned paper."""
    out = []
    c = profile.get("conventions", {})
    if c.get("calculator") or c.get("formula_sheet"):
        out.append("Aids: a scientific calculator and your formula sheet.")
    if profile.get("wrong_is_zero"):
        out.append("A wrong, missing or multiple answer earns 0 points.")
    if c.get("units") and topic in PHYSICAL:
        out.append("Show your steps and give units.")
    if c.get("decimals") and topic == "robotics":
        out.append(f"Round to {c['decimals']} decimal places unless told otherwise.")
    return out


def summary(profile):
    if not profile:
        return "No exam style learned yet: lifeos forge style <exam text or pdf>"
    top = ", ".join(f"{v} {n}" for v, n in sorted(profile.get("verbs", {}).items(), key=lambda kv: -kv[1])[:6])
    fm = ", ".join(f"{k} ({_mean(v['points'])} pts)" for k, v in profile.get("formats", {}).items())
    lr = profile.get("len_ratio", [])
    extra = (f" Multiple choice: {profile['mc_n']} questions, {profile.get('stem_negative', 0)} with a negative stem (incorrect / not); "
             f"absolute words in {profile.get('abs_correct', 0)} correct vs {profile.get('abs_wrong', 0)} wrong options; the correct option is on average "
             f"{round(sum(lr) / len(lr), 2)}x the length of a wrong one.") if profile.get("mc_n") else ""
    return (f"Learned from {profile.get('sources', 0)} paper(s). Formats: {fm or 'none'}. Verbs: {top or 'none'}. "
            f"{profile.get('minutes_per_point', '?')} min per point, {profile.get('options', '?')} options per choice question, "
            f"{profile.get('absolutes', 0)} of {profile.get('option_lines', 0)} options use absolute words." + extra)
