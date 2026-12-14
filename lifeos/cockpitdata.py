"""Data loaders for the Cockpit: skills, study packs, prompt cards, career direction, learning profile, projects and replies."""
import datetime as dt
import json
from pathlib import Path
from . import clock


def parse_skills(home):
    p = Path(home) / "logs" / "skills.md"
    if not p.exists():
        return []
    skills = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 6 or cells[0].lower() in ("skill", "---") or set(cells[0]) <= {"-"}:
            continue
        try:
            lvl = int(cells[1]) if cells[1].strip().isdigit() else 0
        except ValueError:
            lvl = 0
        try:
            tgt = int(cells[2]) if cells[2].strip().isdigit() else 4
        except ValueError:
            tgt = 4
        skills.append({
            "skill": cells[0],
            "level": lvl,
            "target": tgt,
            "proof": cells[3],
            "last_practice": cells[4],
            "next_proof": cells[5],
        })
    return skills


def career_direction(profile, skills):
    """Measure configured role coverage from the same evidence levels as the Knowledge Map."""
    by_name = {row["skill"].casefold(): row for row in skills}
    tracks = []
    for track in profile.get("career_tracks", []):
        rows = []
        for name in track["skills"]:
            skill = by_name.get(name.casefold())
            target = max(1, int(skill.get("target", 4))) if skill else 4
            level = min(target, max(0, int(skill.get("level", 0)))) if skill else 0
            rows.append({
                "name": name, "level": level, "target": target,
                "next_proof": skill.get("next_proof", "") if skill else "Add this skill to logs/skills.md with a proof.",
            })
        earned = sum(row["level"] for row in rows)
        possible = sum(row["target"] for row in rows)
        weakest = min(rows, key=lambda row: (row["level"] / row["target"], row["name"].casefold()))
        tracks.append({
            "title": track["title"],
            "evidence_pct": int(100 * earned / possible + 0.5),
            "proved": sum(row["level"] >= row["target"] for row in rows),
            "total": len(rows),
            "next_skill": weakest["name"],
            "next_proof": weakest["next_proof"],
        })
    weakest_track = min(tracks, key=lambda row: row["evidence_pct"])["title"] if tracks else ""
    return {"tracks": tracks, "weakest_track": weakest_track}


def load_project_chamber(home):
    """Load the versioned, user-owned career project roadmap without coupling it to the engine."""
    path = Path(home) / "learning" / "career-mastery" / "project-building-chamber.json"
    empty = {
        "schema_version": 1,
        "updated": "",
        "region": "",
        "market_signals": [],
        "build_method": [],
        "projects": [],
        "interview_rubric": [],
        "sources": [],
    }
    if not path.is_file():
        return empty
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return empty
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        return empty
    for key in ("market_signals", "build_method", "projects", "interview_rubric", "sources"):
        if not isinstance(payload.get(key), list):
            payload[key] = []
    payload["updated"] = str(payload.get("updated", ""))
    payload["region"] = str(payload.get("region", ""))
    return {**empty, **payload}


def learning_profile(home, tasks, packs, skills, week):
    """Build a deterministic learning queue from tasks, practice dates and study packs."""
    today = clock.today()
    study_tasks = [t for t in tasks if t.get("lane") == "study" and t.get("status") != "done"]
    study_tasks.sort(key=lambda t: (t.get("due") or "9999-99-99", t.get("status") != "doing", t.get("id", "")))

    due_skills = []
    for skill in skills:
        raw = (skill.get("last_practice") or "").strip()
        try:
            practiced = dt.date.fromisoformat(raw[:10])
        except ValueError:
            practiced = None
        days = (today - practiced).days if practiced else None
        gap = max(0, int(skill.get("target", 0)) - int(skill.get("level", 0)))
        if gap and (days is None or days >= 7):
            due_skills.append({**skill, "days_since_practice": days, "gap": gap})
    due_skills.sort(key=lambda s: (-s["gap"], -(s["days_since_practice"] or 9999), s["skill"]))

    groups = {}
    for pack in packs:
        parts = pack["path"].split("/")
        group = parts[1] if len(parts) > 2 else "general"
        groups[group] = groups.get(group, 0) + 1

    exam_dir = Path(home) / "reviews"
    exams = []
    if exam_dir.is_dir():
        for path in sorted(exam_dir.glob("exam-*.md"), reverse=True):
            exams.append({"path": path.relative_to(home).as_posix(), "title": path.stem.replace("exam-", "Exam ")})

    # Per skill, a level above its target does not count twice or hide a gap in another skill.
    level_total = sum(min(max(0, int(s.get("level", 0))), max(1, int(s.get("target", 0)))) for s in skills)
    target_total = sum(max(1, int(s.get("target", 0))) for s in skills)
    mastery = round(100 * level_total / target_total) if target_total else 0
    hours_by_area = week.get("hours_by_area") or {}
    return {
        "focus_tasks": study_tasks[:3],
        "open_study_tasks": len(study_tasks),
        "due_skills": due_skills,
        "due_count": len(due_skills),
        "mastery_pct": mastery,
        "pack_groups": [{"name": name, "count": count} for name, count in sorted(groups.items())],
        "exam_drafts": exams,
        "study_hours": float(hours_by_area.get("study", 0) or 0),
        "german_hours": float(hours_by_area.get("german", 0) or 0),
    }


def load_communications(home):
    """Load a credential-free channel manifest; secrets never enter the Cockpit export."""
    default = {
        "schema_version": 1,
        "channels": [
            {"id": "gmail", "label": "Gmail", "status": "setup", "detail": "Not connected yet. Connect your mail account to read on request."},
            {"id": "outlook", "label": "Outlook", "status": "setup", "detail": "Not connected yet. Connect your mail account to read on request."},
            {"id": "whatsapp", "label": "WhatsApp Business", "status": "planned", "detail": "Requires an official Meta business number, Cloud API and HTTPS webhooks."},
        ],
        "policy": {"read": "manual", "draft": "allowed", "send": "explicit_confirmation", "delete": "never"},
    }
    path = Path(home) / "system" / "communications.json"
    if not path.is_file():
        return default
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
    if not isinstance(payload, dict) or not isinstance(payload.get("channels"), list):
        return default
    return {**default, **payload}
