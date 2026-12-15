"""Code shape ratchets: no new long lines and no new long functions. The line-count budget in test_budgets.py could be
gamed by packing code into very long lines (cockpit_page.py has lines of 2,000 characters; the *ui.py page fragments hold
hundreds), so line length and function length are checked here, for every module, the UI files included.

Existing offenders are grandfathered below with their current numbers. The lists may only shrink: when you shorten a file or
a function, lower its entry (the test tells you the new value); when it is within the limit, delete the entry. Never raise a
number or add an entry; split the code instead. No made-up data needed."""
import ast
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "lifeos"
MAX_LINE = 160
MAX_FUNCTION = 80  # lines from `def` to the last line of the body

# file: (longest line, number of lines over MAX_LINE), as of 2026-12-15. Mostly HTML/JS/CSS strings in the UI modules.
LONG_LINES = {
    "applications.py": (175, 1),
    "arch.py": (182, 1),
    "brain.py": (219, 6),
    "buildui.py": (913, 53),
    "captureui.py": (732, 35),
    "cli.py": (446, 7),
    "cliparse_tail.py": (181, 2),
    "cmds_misc.py": (170, 1),
    "cockpit.py": (224, 6),
    "cockpit_page.py": (2012, 131),
    "cockpitdata.py": (168, 1),
    "daily.py": (231, 1),
    "drill.py": (163, 1),
    "drillui.py": (611, 16),
    "exam.py": (263, 13),
    "forge.py": (203, 7),
    "fullexam.py": (246, 2),
    "genq.py": (329, 48),
    "goals.py": (214, 1),
    "goalsui.py": (516, 15),
    "layoutui.py": (283, 14),
    "learnui.py": (367, 21),
    "lifeui.py": (1196, 33),
    "liveui.py": (292, 1),
    "mcp.py": (335, 7),
    "mockui.py": (613, 28),
    "navui.py": (765, 49),
    "numdrill.py": (203, 16),
    "polishui.py": (391, 2),
    "priorityui.py": (361, 4),
    "projectfocusui.py": (259, 5),
    "quizbank.py": (353, 12),
    "radarui.py": (468, 10),
    "scorecard.py": (165, 1),
    "seats.py": (210, 1),
    "showcase.py": (316, 2),
    "sqldrill.py": (213, 14),
    "telegram.py": (553, 7),
    "tgkeep.py": (162, 1),
    "tgtext.py": (198, 2),
    "today.py": (184, 1),
    "tokens.py": (446, 6),
    "weeklyui.py": (364, 26),
    "writing.py": (170, 1),
    "yieldplan.py": (194, 1),
}

# (file, qualified function name): length in lines, as of 2026-12-15. Too big to split safely in a ratchet commit.
LONG_FUNCTIONS = {
    ("cli.py", "build_parser"): 323,
    ("cockpit.py", "make_cockpit_handler"): 301,
    ("ask.py", "run_review"): 237,
    ("cockpit.py", "make_cockpit_handler.Handler.do_POST"): 160,
    ("cliparse_tail.py", "add_tail_commands"): 155,
    ("ask.py", "run_ask"): 121,
    ("router.py", "evaluate_route"): 113,
    ("mcp.py", "_run_tool"): 109,
    ("study.py", "study_snapshot"): 106,
    ("study.py", "build_question_candidates"): 92,
    ("telegram.py", "_handle_reply"): 88,
    ("telegram.py", "_reply_body"): 83,
}


def _line_stats():
    out = {}
    for path in sorted(PKG.glob("*.py")):
        long = [len(line) for line in path.read_text(encoding="utf-8").splitlines() if len(line) > MAX_LINE]
        out[path.name] = (max(long), len(long)) if long else None
    return out


def _functions(tree, prefix=""):
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            name = prefix + node.name
            if not isinstance(node, ast.ClassDef):
                yield name, node.end_lineno - node.lineno + 1
            yield from _functions(node, name + ".")
        else:
            yield from _functions(node, prefix)


def _function_lengths():
    return {(path.name, name): n for path in sorted(PKG.glob("*.py"))
            for name, n in _functions(ast.parse(path.read_text(encoding="utf-8")))}


def test_no_line_is_longer_than_the_limit_or_its_grandfathered_ceiling():
    problems = []
    for name, stats in _line_stats().items():
        allowed = LONG_LINES.get(name)
        if stats and not allowed:
            problems.append(f"{name}: a line of {stats[0]} characters (limit {MAX_LINE}); wrap it")
        elif stats and (stats[0] > allowed[0] or stats[1] > allowed[1]):
            problems.append(f"{name}: {stats} exceeds the grandfathered {allowed}; shorten the new long line")
    assert not problems, problems


def test_the_long_line_allowlist_only_shrinks():
    stats = _line_stats()
    stale = [f"{name}: entry {v}, now {stats.get(name)}; lower or delete the entry"
             for name, v in LONG_LINES.items() if stats.get(name) != v]  # never higher: the test above
    assert not stale, stale


def test_no_function_is_longer_than_the_limit_or_its_grandfathered_length():
    problems = []
    for key, n in _function_lengths().items():
        allowed = LONG_FUNCTIONS.get(key, MAX_FUNCTION)
        if n > allowed:
            problems.append(f"{key[0]} {key[1]}: {n} lines (allowed {allowed}); split it")
    assert not problems, problems


def test_the_long_function_allowlist_only_shrinks():
    lengths = _function_lengths()
    stale = [f"{key[0]} {key[1]}: entry {n}, now {lengths.get(key)}; lower or delete the entry"
             for key, n in LONG_FUNCTIONS.items() if lengths.get(key) != n]  # never higher: the test above
    assert not stale, stale


def test_the_ui_modules_and_the_page_template_are_checked():
    names = {p.name for p in PKG.glob("*.py")}
    assert "cockpit_page.py" in names and len([n for n in names if n.endswith("ui.py")]) >= 10
    assert all(n in _line_stats() for n in names if n.endswith("ui.py") or n == "cockpit_page.py")
