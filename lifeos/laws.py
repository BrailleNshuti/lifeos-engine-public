"""Numbered rules from the owner's rules file, for the Cockpit.
"""
import re
from pathlib import Path


def parse_laws(home):
    """Numbered rules under '## The Code' in the owner's rules.md: title is the first sentence, detail the rest."""
    try:
        text = (Path(home) / "rules.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    m = re.search(r"^## The Code.*?\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    laws = []
    body = m.group(1) if m else ""
    for num, text in re.findall(r"(?:^|\s)(\d{1,2})\.\s+(.*?)(?=\s\d{1,2}\.\s+\S|\Z)", body, flags=re.S):
        text = " ".join(text.split())
        split = re.match(r"(.*?[.!?:])(?=\s|$)(?:\s+(.*))?$", text, re.S)
        title, detail = (split.group(1), split.group(2)) if split else (text, "")
        laws.append({"n": int(num), "title": title.strip(), "detail": (detail or "").strip()})
    return laws[:20]
