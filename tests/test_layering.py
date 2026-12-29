"""Layering and API-hygiene tests: the module graph may only point downwards, and the number of
cross-module uses of private (underscore) names may only shrink. Made-up data: none needed."""
import ast
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent / "lifeos"

# A module may import only from a lower layer (a smaller number). Same layer = no import.
LAYER = {
    "adventuresui": 0, "adventures": 2,
    "beyondui": 0, "beyond": 1, "publicfeed": 2, "publicfeedwrite": 3, "beyondsync": 2, "beyondtransport": 3, "tgbeyond": 3, "beyondbridge": 5,
    "weeklyhub": 1, "weeklyui": 0, "projectfocusui": 0, "priorityui": 0, "jobcontract": 3, "layoutui": 0, "learnui": 0,
    "skillproof": 2,
    "diag": -2, "storelock": -2, "restart": -2, "poolbank": 0, "paperweek": 0, "paperfile": 1, "mastery": 2, "coveredrecall": 2, "coveredscope": 1, "dbcheckpoint": 0, "store": -1, "mockcount": -1,
    "home": 0, "hooks": 0, "verify": 0, "guard": 0, "check": 0, "tasks": 0, "week": 0, "labcard": 0, "labscore": 0, "policy": 0,
    "context": 1, "history": 1, "calibrate": 1, "savings": 1, "vocab": 1, "radar": 1, "daily": 1, "scorecard": 1, "radarui": 0, "lifeui": 0, "polishui": 0, "tokens": -1, "goals": 0, "captures": 1, "captureui": 0, "privatewrite": 2, "goalsui": 0, "laws": -1, "buildui": 0, "navui": 0, "clock": -1, "eventlog": -1, "liveui": 0, "livever": 0, "minipdf": 0, "choices": 0, "pulse": 1, "life": 0, "dayview": 1, "appicon": 0, "lab": 1, "log": 1, "runs": 1, "kaizen": 1, "bakeoff": 1, "seats": 1,
    "ask": 2, "learn": 2, "experiment": 3, "mistakes": 3, "exam": 2, "showcase": 2, "studyevidence": 0, "study": 2,
    "delegate": 3, "panel": 3, "governor": 2, "canary": 3, "replay": 3, "sortcsv": 3, "router": 3, "cockpit": 3,
    "numbers": 4, "debate": 4, "debatestats": 3, "digest": 4, "demo": 4, "selftest": 4, "pipeline": 1, "applications": 1, "appplan": 2, "itemstats": 0, "surecal": 0, "bothealth": 0, "yieldplan": 1, "decision": 2, "backup": 1, "redact": 1, "release": 0, "earn": 0, "today": 4, "lint": 1, "stale": 3, "completion": 0, "console": 0, "schema": 4, "timeline": 0, "export": 2, "arch": 0, "prove": 5, "mcp": 4,
    "notes": 4, "cmds_misc": 5, "commandsdoc": 1, "sunday": 5, "egress": 2, "selfcheck": 2, "taskclose": 2, "waiting": 1, "nextup": 5, "ratewalk": 5, "cockpit_page": 0, "drill": 0, "numdrill": -1, "heat": 0, "syllabus": 0, "telegram": 4, "remindsend": 2, "remindcloud": 2, "hourlesson": 2, "quizbank": 2, "drillui": 0, "deadlines": 0, "focus": 0, "lessonplan": 0, "lowblock": 0, "forge": 3, "genq": 1, "examstyle": 0, "sqldrill": 0, "fullexam": 2, "mockui": 0, "tgstyle": 0, "tgreceipt": 0, "tgresume": 1, "tglesson": 3, "tgprep": 3, "tgkeep": 0, "answercheck": 0, "writing": 0, "brain": 4, "dashdata": 5, "cli": 6, "cliparse_tail": 3, "cockpitdata": 0, "tgtext": 3, "examday": 1, "examcalc": -1, "tgcalc": 3, "tgcovered": 3, "__main__": 7,
}

FORBIDDEN_IN_LAB = {"ask", "delegate", "mcp", "subprocess", "socket", "urllib", "http"}

# Known cross-module uses of private names (importer, owner, name). The ratchet: this set may only shrink.
# When you make a name public (or move it), delete its row here; the test then fails if a row is stale.
KNOWN_PRIVATE_USES = set()


def _modules():
    return {p.stem: ast.parse(p.read_text(encoding="utf-8")) for p in PKG.glob("*.py") if p.stem != "__init__"}


def _internal_imports(tree):
    """Yield (owner module, imported name or None) for every `from .x import y` and `from . import x`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            if node.module:
                for alias in node.names:
                    yield node.module, alias.name
            else:
                for alias in node.names:
                    yield alias.name, None


def _attribute_uses(tree, owner_names):
    """Yield (owner, attr) for `owner._name` attribute access, e.g. ask._check."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in owner_names:
            yield node.value.id, node.attr


def test_every_module_has_a_layer():
    assert set(_modules()) == set(LAYER), "add new modules to LAYER in tests/test_layering.py"


def test_imports_only_point_down():
    problems = []
    for name, tree in _modules().items():
        for owner, _ in _internal_imports(tree):
            if owner in LAYER and LAYER[owner] >= LAYER[name]:
                problems.append(f"{name} (layer {LAYER[name]}) imports {owner} (layer {LAYER[owner]})")
    assert not problems, problems


def test_interfaces_are_not_imported_by_others():
    for name, tree in _modules().items():
        for owner, _ in _internal_imports(tree):
            if owner == "cli" and name != "__main__":
                raise AssertionError(f"{name} imports cli")
            if owner == "mcp" and name != "cli":
                raise AssertionError(f"{name} imports mcp")


def test_lab_modules_never_import_models_or_network():
    for name, tree in _modules().items():
        if not name.startswith("lab"):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    assert root not in FORBIDDEN_IN_LAB, f"{name} imports forbidden module {alias.name}"
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    assert root not in FORBIDDEN_IN_LAB, f"{name} imports forbidden module {node.module}"
                for alias in node.names:
                    assert alias.name not in FORBIDDEN_IN_LAB, f"{name} imports forbidden name {alias.name}"



def test_private_cross_module_uses_only_shrink():
    found = set()
    for name, tree in _modules().items():
        for owner, imported in _internal_imports(tree):
            if imported and imported.startswith("_") and not imported.startswith("__"):
                found.add((name, owner, imported))
        for owner, attr in _attribute_uses(tree, set(LAYER) - {name}):
            if attr.startswith("_") and not attr.startswith("__"):
                found.add((name, owner, attr))
    assert not (found - KNOWN_PRIVATE_USES), f"new private cross-module use: {sorted(found - KNOWN_PRIVATE_USES)}"
    assert not (KNOWN_PRIVATE_USES - found), f"fixed: delete from KNOWN_PRIVATE_USES: {sorted(KNOWN_PRIVATE_USES - found)}"



def test_layout_layer_defines_every_spacing_token_it_uses():
    from lifeos import layoutui, tokens
    css = tokens.TOKENS_CSS + layoutui.LAYOUT_CSS
    import re
    used = set(re.findall(r"var\((--(?:sp|hair)-?[\w]*)\)", css))
    defined = set(re.findall(r"(--(?:sp|hair)-?[\w]*):", css))
    assert used <= defined, sorted(used - defined)
