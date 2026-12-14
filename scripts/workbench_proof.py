"""Generate a public summary of synthetic user journeys from the CI test report."""
import argparse
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

GROUPS = {
    "Saved actions and refresh": {"test_backend_flow"},
    "Study sources and reading": {"test_study_telegram_flow", "test_quiet_reader"},
    "Telegram reply to Cockpit": {"test_telegram_bridge", "test_tgresume"},
    "Cockpit navigation and focus": {"test_capture_handrail", "test_studio_continuity", "test_project_focus"},
    "Weekly agenda and direction": {"test_intake_agenda"},
}


def summarize(xml, commit):
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", commit):
        raise ValueError("An exact Git commit is required.")
    tests = ElementTree.fromstring(xml).iter("testcase")
    counts = {name: Counter() for name in GROUPS}
    for t in tests:
        klass = t.get("classname", "").split(".")
        for group, modules in GROUPS.items():
            if modules.intersection(klass):
                status = ("failed" if t.find("failure") is not None or t.find("error") is not None else
                          "skipped" if t.find("skipped") is not None else "passed")
                counts[group][status] += 1
                break
    lines = ["# LifeOS workbench proof", "", f"Tested Git commit: `{commit}`.", "",
             "| Synthetic journey | Passed | Failed | Skipped | Status |",
             "|---|---:|---:|---:|---|"]
    for group, c in counts.items():
        if c["failed"]:
            status = "Failing"
        elif c["skipped"]:
            status = "Some tests skipped" if c["passed"] else "Skipped, not verified"
        else:
            status = "Passed" if c["passed"] else "Not tested"
        lines.append(f"| {group} | {c['passed']} | {c['failed']} | {c['skipped']} | {status} |")
    lines += ["", "Synthetic data and simulated Telegram delivery only. This does not verify a private installation, live delivery, or admission results.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.write_text(summarize(args.junit.read_text(encoding="utf-8"), args.commit), encoding="utf-8")


if __name__ == "__main__":
    main()
