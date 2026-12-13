"""The public repo carries no owner names, cities or private repo names (LICENSE and its test keep the copyright holder)."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANNED = ["Brai" + "lle", "Bo" + "nn", "K" + "öln", "Colo" + "gne", "DLBC" + "S"]
ALLOWED = {"LICENSE", "tests/test_release_files.py", "CHANGELOG.md"}


def test_no_personal_identifiers_in_tracked_files():
    files = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    hits = []
    for name in files:
        if name in ALLOWED or name.endswith((".png", ".ico", ".jpg", ".pdf")):
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        hits += [f"{name}: {w}" for w in BANNED if w in text]
    assert not hits, hits
