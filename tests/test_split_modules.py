"""The oversized files were split; the old names and every command must still work."""
from lifeos import cliparse_tail, cockpit, cockpitdata, tgtext, telegram
from lifeos.cli import build_parser


def test_late_commands_are_still_registered():
    parser = build_parser()
    choices = next(a for a in parser._actions if getattr(a, "choices", None) and "task" in a.choices).choices
    for command in ("lab", "log", "runs", "verify", "replay", "cockpit", "study", "exam", "bakeoff", "showcase"):
        assert command in choices
    assert callable(cliparse_tail.add_tail_commands)


def test_split_names_are_kept_for_callers():
    assert cockpit._parse_skills is cockpitdata.parse_skills
    assert cockpit._learning_profile is cockpitdata.learning_profile
    assert telegram._plan_text is tgtext.plan_text
    assert telegram._due_lines is tgtext.due_lines
