"""LifeOS Learning Studio: focus, recall, exams, mastery, projects, reflection, and system health.

Supports both static single-file HTML export (`lifeos cockpit --export FILE`) and a live localhost web server
(`lifeos cockpit --serve [--port 8765]`) backed by store_lock and the privacy guard.
"""
import datetime as dt
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import secrets
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlsplit

from .guard import private_patterns, scan_text
from . import clock
from . import deadlines, hourlesson, skillproof
from .appicon import icon_png, manifest_json
from .dayview import day_view
from .kaizen import system_health
from .captureui import CAPTURE_CSS, CAPTURE_JS; from .goalsui import GOALS_CSS, GOALS_JS  # noqa: E702
from .laws import parse_laws as _parse_laws
from .life import load_life
from .privatewrite import WRITES, private_state
from .log import VALID_HOURS_AREAS, log_health, log_hours, log_ledger, log_proof
from .pulse import load_pulse, log_pulse
from .runs import summarize_runs
from .store import atomic_write_bytes
from . import applications, appplan, itemstats, surecal, bothealth, drill, examstyle, focus, fullexam, heat, quizbank, radar, scorecard, study, syllabus, yieldplan
from .drillui import DRILL_JS, NAV_BUTTON
from .buildui import BUILD_JS, NAV_BUTTON as BUILD_NAV
from .lifeui import LIFE_JS
from .mockui import MOCK_JS, NAV_BUTTON as MOCK_NAV
from .liveui import LIVE_JS
from .navui import NAV_CSS, NAV_HTML, NAV_JS; from .projectfocusui import PROJECT_FOCUS_JS
from .priorityui import PRIORITY_JS  # noqa: E702
from .livever import versions
from .polishui import POLISH_CSS; from .tokens import BASE_CSS, TOKENS_CSS  # noqa: E702
from .radarui import NAV_BUTTON as RADAR_NAV, RADAR_JS
from .tasks import list_tasks, new_task
from .week import week_numbers
from .weeklyui import WEEKLY_CSS, WEEKLY_JS
from .layoutui import LAYOUT_CSS
from .learnui import LEARN_CSS, LEARN_JS
from .cockpit_page import COCKPIT_HTML_TEMPLATE


def _classify_lane(task_id, goal):
    words = set(re.findall(r"[a-z0-9]+", f"{task_id} {goal}".lower()))
    if words & {"prompt", "lab", "card", "cards", "console"}:
        return "work"
    if words & {"study", "exam", "exams", "language", "course", "math", "stats", "python"}:
        return "study"
    if words & {"engine", "kernel", "mcp", "github", "plugin", "plugins"}:
        return "lab"
    return "personal"


DEFAULT_AREAS = [{"id": "german", "label": "german"}, {"id": "study", "label": "study"}, {"id": "lab", "label": "lab"}, {"id": "work", "label": "work"}]


def _load_profile(home):
    """Read the owner's own labels and targets from `cockpit.json` in the data home; a missing or bad file means neutral defaults."""
    profile = {"owner": "", "focus": "", "horizon": "", "targets": [], "courses": [], "career_tracks": [],
               "masters_intakes": [], "areas": [dict(a) for a in DEFAULT_AREAS]}
    try:
        raw = json.loads((Path(home) / "cockpit.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return profile
    if not isinstance(raw, dict):
        return profile
    for key in ("owner", "focus", "horizon"):
        if isinstance(raw.get(key), str):
            profile[key] = raw[key][:200]
    targets = raw.get("targets")
    if isinstance(targets, list):
        profile["targets"] = [
            {k: str(t.get(k, ""))[:300] for k in ("title", "when", "detail")}
            for t in targets if isinstance(t, dict) and t.get("title")
        ][:12]
    profile["masters_intakes"] = applications.intake_targets(raw.get("masters_intakes"))
    courses = raw.get("courses")
    if isinstance(courses, list):
        profile["courses"] = [
            {k: str(course.get(k, ""))[:300] for k in ("code", "title", "focus")}
            for course in courses if isinstance(course, dict) and course.get("title")
        ][:12]
    tracks = raw.get("career_tracks")
    if isinstance(tracks, list):
        for track in tracks[:6]:
            if not isinstance(track, dict) or not isinstance(track.get("title"), str) or not isinstance(track.get("skills"), list):
                continue
            names = [name.strip()[:100] for name in track["skills"] if isinstance(name, str) and name.strip()][:30]
            if names:
                profile["career_tracks"].append({"title": track["title"].strip()[:100], "skills": names})
    areas = raw.get("areas")
    if isinstance(areas, list):
        clean, seen = [], set()
        for a in areas:
            aid = a["id"].strip().lower() if isinstance(a, dict) and isinstance(a.get("id"), str) else ""
            if aid in VALID_HOURS_AREAS and aid not in seen:
                seen.add(aid)
                label = a.get("label").strip() if isinstance(a.get("label"), str) else ""
                clean.append({"id": aid, "label": (label or aid)[:40]})
        if clean:
            profile["areas"] = clean
    return profile


def _parse_task_detail(path):
    raw = path.read_text(encoding="utf-8")
    meta = {}
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = parts[2]
        else:
            body = raw
    else:
        body = raw

    main_body, *results = re.split(r"^## Result.*$", body, flags=re.M)
    checklist = []
    for line in main_body.splitlines():
        m = re.match(r"^\s*-\s*\[(x| )\]\s*(.+)$", line, flags=re.I)
        if m:
            checklist.append({"done": m.group(1).lower() == "x", "text": m.group(2).strip()})

    tid = meta.get("id") or path.stem
    goal = meta.get("goal") or path.stem
    return {
        "id": tid,
        "goal": goal,
        "done_when": meta.get("done_when", ""),
        "route": meta.get("route", "Claude Code -> Codex review"),
        "level": meta.get("level", "L2"),
        "status": meta.get("status", "inbox"),
        "due": meta.get("due", ""),
        "lane": _classify_lane(tid, goal),
        "checklist": checklist,
        "results_count": len(results),
        "latest_result": results[-1].strip()[:600] if results else "",
    }


def _parse_now_sections(home):
    now_path = Path(home) / "now.md"
    if not now_path.exists():
        return {"bets": [], "top3": [], "deadlines": []}
    text = now_path.read_text(encoding="utf-8")

    def grab_list(header):
        m = re.search(rf"^{re.escape(header)}.*?\n(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
        if not m:
            return []
        items = []
        for line in m.group(1).splitlines():
            cleaned = re.sub(r"^\s*(?:\d+\.|-)\s*", "", line).strip()
            if cleaned:
                items.append(cleaned)
        return items

    return {
        "bets": grab_list("## Bets"),
        "top3": grab_list("## Top 3"),
        "deadlines": grab_list("## Deadlines"),
    }


def _list_study_packs(home):
    learning = Path(home) / "learning"
    if not learning.is_dir():
        return []
    packs = []
    for p in sorted(learning.rglob("*.md")):
        rel = p.relative_to(home).as_posix()
        first_line = (p.read_text(encoding="utf-8").splitlines() or [rel])[0].lstrip("# ").strip()
        packs.append({"path": rel, "title": first_line[:90]})
    return packs


def _list_prompt_cards(home):
    cards_dir = Path(home) / "prompts" / "cards" / "final"
    if not cards_dir.is_dir():
        return []
    out = []
    for p in sorted(cards_dir.glob("*.md")):
        if p.name.lower() == "readme.md":
            continue
        txt = p.read_text(encoding="utf-8")
        name_m = re.search(r"^name:\s*(.+)$", txt, re.M)
        ver_m = re.search(r"^version:\s*(.+)$", txt, re.M)
        goal_m = re.search(r"^goal:\s*(.+)$", txt, re.M)
        out.append({
            "file": p.relative_to(home).as_posix(),
            "name": name_m.group(1).strip() if name_m else p.stem,
            "version": ver_m.group(1).strip() if ver_m else "1",
            "goal": goal_m.group(1).strip() if goal_m else "",
        })
    return out


def _parse_skills(home):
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


def _career_direction(profile, skills):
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


def _load_project_chamber(home):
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


def _learning_profile(home, tasks, packs, skills, week):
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


def _load_communications(home):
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


def exam_radar(home, limit=10):
    """Dated courses (from life/exams.md), most in need first, for the Today view."""
    if not (Path(home) / "life" / "exams.md").is_file():
        return []
    rows = [r for r in focus.ranked(home, clock.today()) if r["days_left"] is not None]
    keep = ("topic", "kind", "date", "approx", "status", "days_left", "score", "answers", "right")
    return [{k: r[k] for k in keep} for r in rows[:limit]]

def build_cockpit_data(home, week=None, month=None):
    """Collect structured, privacy-guarded learning data for the LifeOS Cockpit."""
    home = Path(home)
    tasks_dir = home / "tasks"
    detailed_tasks = []
    if tasks_dir.is_dir():
        for p in sorted(tasks_dir.glob("T-*.md")):
            detailed_tasks.append(_parse_task_detail(p))
    else:
        for t in list_tasks(home):
            detailed_tasks.append({
                **t, "done_when": "", "route": "", "level": "L2",
                "lane": _classify_lane(t["id"], t["goal"]), "checklist": [],
                "results_count": 0, "latest_result": "",
            })

    week_data = week_numbers(home, week=week)
    packs = _list_study_packs(home)
    skills = _parse_skills(home)
    profile = _load_profile(home)
    sprint = focus.sprint(home, clock.today())
    if sprint:
        sprint = focus.sprint(home, clock.today(), only={q["topic"] for q in quizbank.load_bank(home)})
    return {
        "now": _parse_now_sections(home),
        "plan_deadlines": deadlines.read(home, clock.today()),
        "laws": _parse_laws(home),
        "profile": profile,
        "week": week_data,
        "kaizen": system_health(home, month=month),
        "runs": summarize_runs(home, limit=15),
        "tasks": detailed_tasks,
        "study_packs": packs,
        "prompt_cards": _list_prompt_cards(home),
        "skills": skills,
        "career_direction": _career_direction(profile, skills),
        "skill_proof": skillproof.lines(home),
        "learning": _learning_profile(home, detailed_tasks, packs, skills, week_data),
        "study_engine": study.study_snapshot(home, include_content=True),
        "project_chamber": _load_project_chamber(home),
        "communications": _load_communications(home),
        "life": load_life(home),
        **private_state(home, clock.today()), "hourly_learning": hourlesson.summary(home, clock.today()),
        "heat": heat.heat(home, clock.today()),
        "syllabus": syllabus.for_cockpit(home),
        "pulse": {"slots": [{"hour": h, "question": q} for h, q in load_pulse(home)]},
        "scorecard": scorecard.day_card(home, clock.today()),
        "telegram_week": scorecard.telegram_week(home, week_data["from"], week_data["to"]),
        "telegram_receipts": scorecard.recent_telegram_receipts(home, week_data["from"], week_data["to"]),
        "radar": radar.summary(home, clock.today()),
        "exam_radar": exam_radar(home),
        "applications": applications.summary(home, clock.today()),
        "sure_cal": surecal.summary(home, clock.today()),
        "sprint": sprint,
        "item_flags": itemstats.summary(home),
        "app_plan": appplan.plan(home, clock.today())[:6],
        "bot": bothealth.summary(home, clock.now()),
        "best_hour": yieldplan.best_hour(home, clock.today()),
    }


def render_cockpit_html(home, week=None, month=None, write_nonce=""):
    """Render the self-contained LifeOS cockpit HTML after scanning embedded data with the privacy guard."""
    data = build_cockpit_data(home, week=week, month=month)
    payload_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    findings = scan_text(payload_json, private_patterns(), allow_mark=False)
    blocks = [f for f in findings if f[1] == "BLOCK"]
    if blocks:
        kinds = ", ".join(sorted({f[2] for f in blocks}))
        raise ValueError(f"Cockpit export refused by privacy guard ({kinds}).")
    return (COCKPIT_HTML_TEMPLATE
            .replace("__LIFEOS_NAV_HTML__", NAV_HTML)
            .replace("__LIFEOS_DRILL_NAV__", NAV_BUTTON)
            .replace("__LIFEOS_RADAR_NAV__", RADAR_NAV)
            .replace("__LIFEOS_BUILD_NAV__", BUILD_NAV + MOCK_NAV)
            .replace("__LIFEOS_DRILL_JS__", DRILL_JS + MOCK_JS + RADAR_JS + LIFE_JS + GOALS_JS + CAPTURE_JS + BUILD_JS + NAV_JS + PROJECT_FOCUS_JS + PRIORITY_JS + WEEKLY_JS + LEARN_JS)
            .replace("__LIFEOS_LIVE_JS__", LIVE_JS)
            .replace("/*__LIFEOS_TOKENS_CSS__*/", TOKENS_CSS).replace("/*__LIFEOS_POLISH_CSS__*/", POLISH_CSS + NAV_CSS + BASE_CSS + GOALS_CSS + CAPTURE_CSS + WEEKLY_CSS + LAYOUT_CSS + LEARN_CSS)
            .replace("__LIFEOS_DATA_JSON__", payload_json)
            .replace("__LIFEOS_WRITE_NONCE__", write_nonce))


def export_cockpit(home, out_path=None, week=None, month=None):
    """Write the self-contained cockpit HTML file atomically."""
    home = Path(home)
    target = Path(out_path) if out_path else (home / "cockpit" / "index.html")
    target.parent.mkdir(parents=True, exist_ok=True)
    html = render_cockpit_html(home, week=week, month=month)
    atomic_write_bytes(target, html.encode("utf-8"))
    return target


_TS_HOST = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*\.ts\.net$")


def clean_allow_host(name):
    """Validate one extra Host name for `tailscale serve`: a lowercase *.ts.net name, nothing else."""
    host = str(name or "").strip().lower()
    if not _TS_HOST.match(host) or host == "ts.net":
        raise ValueError("--allow-host must be a Tailscale name ending in .ts.net, e.g. laptop.tailnet-name.ts.net")
    return host


def _safe_message(err):
    """A validation message the owner can act on, never a path or a long internal text."""
    text = " ".join(str(err).split())
    if not text or len(text) > 160 or "/" in text or "\\" in text:
        return "Invalid or unsafe request."
    return text


PROXY_HEADERS = ("Tailscale-User-Login", "Tailscale-User-Name", "Tailscale-Headers-Info", "X-Forwarded-For", "X-Forwarded-Host",
                 "X-Forwarded-Proto", "Forwarded", "X-Real-Ip")


def make_cockpit_handler(home, allow_hosts=(), owner=""):
    """Create a localhost HTTP handler serving the cockpit UI and JSON write endpoints.

    The server still binds only to 127.0.0.1. `allow_hosts` adds named Tailscale hosts that
    `tailscale serve` forwards, so the phone can reach it over the private tailnet and nowhere else."""
    home = Path(home)
    trusted = ("127.0.0.1", "localhost", "::1") + tuple(clean_allow_host(h) for h in allow_hosts)
    write_nonce = secrets.token_urlsafe(32)
    session_id = secrets.token_urlsafe(32)
    owner = (owner or "").strip().lower()
    loopback = ("127.0.0.1", "localhost", "::1")

    class Handler(BaseHTTPRequestHandler):
        timeout = 10  # a phone that drops off the tailnet mid-request must not hold a connection open
        def log_message(self, fmt, *args):  # pragma: no cover - quiet server logs
            return

        def _send_json(self, status, obj):
            body = json.dumps(obj).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def _trusted_host(self):
            return self._host_name() in trusted

        def _host_name(self):
            try:
                return urlsplit("//" + (self.headers.get("Host") or "").strip().lower()).hostname or ""
            except ValueError:
                return ""

        def _tailnet(self):
            """A request counts as local only when its Host is loopback, it carries no proxy headers and its peer is loopback.
            The Host header is written by the sender, so it alone proves nothing."""
            if self._host_name() not in loopback:
                return True
            if any(self.headers.get(h) for h in PROXY_HEADERS):
                return True
            peer = (self.client_address or ("",))[0]
            return peer not in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

        def _person_ok(self):
            """Through Tailscale Serve only the configured owner gets in; the proxy adds the verified login header."""
            if not self._tailnet() or not owner:
                return True
            return secrets.compare_digest((self.headers.get("Tailscale-User-Login") or "").lower(), owner)

        def _has_session(self):
            """Tailnet reads and writes also need the cookie the page itself received, so a bare script cannot just fetch data."""
            if not self._tailnet():
                return True
            cookies = self.headers.get("Cookie") or ""
            return any(secrets.compare_digest(c.strip(), "lifeos_sid=" + session_id) for c in cookies.split(";"))

        def _authorized_write(self):
            return secrets.compare_digest(self.headers.get("X-LifeOS-Nonce") or "", write_nonce)

        def _send_html(self, body, status=200):
            encoding = self.headers.get("Accept-Encoding") or ""
            packed = any(re.fullmatch(r"gzip(?:\s*;\s*q\s*=\s*(?:1(?:\.0*)?|0\.\d*[1-9]\d*))?", value.strip(), re.I)
                         for value in encoding.split(","))
            body = gzip.compress(body, 6) if packed else body
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            if packed:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; font-src 'self'")
            if self._tailnet():
                self.send_header("Set-Cookie", "lifeos_sid=" + session_id + "; HttpOnly; Secure; SameSite=Strict; Path=/")
            self.end_headers()
            self.wfile.write(body)

        def _send_guarded(self, obj):
            """JSON API output goes through the same privacy guard as the page."""
            text = json.dumps(obj, ensure_ascii=False)
            if any(f[1] == "BLOCK" for f in scan_text(text, private_patterns(), allow_mark=False)):
                self._send_json(503, {"error": "The privacy guard blocked this data. Run: lifeos guard"})
                return
            self._send_json(200, obj)

        def do_GET(self):
            if not self._trusted_host():
                self._send_json(403, {"error": "Localhost access required."})
                return
            if not self._person_ok():
                self._send_json(403, {"error": "This cockpit is private to its owner."})
                return
            parsed = urlparse(self.path)
            if parsed.path.startswith("/api/") and not self._has_session():
                self._send_json(403, {"error": "Open the cockpit page first, then retry."})
                return
            if parsed.path == "/api/version":
                self._send_json(200, versions(home))
                return
            if parsed.path == "/api/state":
                self._send_guarded(build_cockpit_data(home))
                return
            if parsed.path == "/manifest.webmanifest" or re.fullmatch(r"/icon-(180|192|512)\.png", parsed.path):
                body, kind = (manifest_json().encode(), "application/manifest+json") if parsed.path.endswith("webmanifest") else (icon_png(int(parsed.path[6:-4])), "image/png")
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "max-age=3600")
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/day":
                try:
                    self._send_guarded(day_view(home, (parse_qs(parsed.query).get("date") or [""])[0]))
                except ValueError as err:
                    self._send_json(400, {"error": str(err)})
                return
            if parsed.path != "/":
                self._send_json(404, {"error": "Not found"})
                return
            try:
                page = render_cockpit_html(home, write_nonce=write_nonce)
            except ValueError:
                self._send_html(b'<!doctype html><html lang="en"><meta charset="utf-8">'
                                b'<meta name="viewport" content="width=device-width, initial-scale=1">'
                                b'<title>Cockpit unavailable</title><main><h1>Cockpit unavailable</h1>'
                                b'<p>The privacy guard blocked this page. Check your local data with '
                                b'<code>lifeos guard</code> and reload.</p></main></html>', 503)
                return
            self._send_html(page.encode("utf-8"))

        def do_POST(self):
            if not self._trusted_host() or not self._authorized_write() or not self._person_ok() or not self._has_session():
                self._send_json(403, {"error": "Local cockpit authorization required."})
                return
            parsed = urlparse(self.path)
            if (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower() != "application/json":
                self._send_json(415, {"error": "JSON request required."})
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            max_length = 262_144 if parsed.path in ("/api/study/note", "/api/drill/grade", "/api/exam/mark") else 16_384
            if length < 0 or length > max_length:
                self._send_json(413, {"error": "Request too large."})
                return
            try:
                raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise ValueError("JSON object required")
                if parsed.path == "/api/log":
                    act = body.get("action")
                    if act == "hours":
                        line = log_hours(home, body.get("area", ""), body.get("hours", ""), note=body.get("note", ""))
                    elif act == "health":
                        line = log_health(home, body.get("sleep", ""), body.get("gym", ""), body.get("energy", ""), note=body.get("note", ""))
                    elif act == "pulse":
                        line = log_pulse(home, body.get("answer", ""))
                    elif act == "proof":
                        line = log_proof(home, body.get("area", ""), body.get("proof", ""), body.get("link", ""))
                    elif act == "ledger":
                        line = log_ledger(home, body.get("task", ""), body.get("model", ""), body.get("minutes", ""), body.get("note", ""))
                    else:
                        raise ValueError(f"Unknown log action '{act}'.")
                    self._send_json(200, {"ok": True, "line": line})
                    return
                if parsed.path in WRITES:
                    self._send_json(200, {"ok": True, "result": WRITES[parsed.path](home, body)})
                    return
                if parsed.path == "/api/task":
                    path = new_task(home, body.get("sentence", ""), level=body.get("level", "L2"))
                    self._send_json(200, {"ok": True, "path": path.relative_to(home).as_posix()})
                    return
                if parsed.path == "/api/study/note":
                    path = study.save_note(
                        home, body.get("title", ""), body.get("subject", "general"),
                        body.get("content", ""), source_url=body.get("source_url", ""),
                    )
                    self._send_json(200, {"ok": True, "path": path.relative_to(home).as_posix()})
                    return
                if parsed.path == "/api/study/bank":
                    path = study.write_question_bank(home, body.get("source", ""), overwrite=bool(body.get("overwrite")))
                    self._send_json(200, {"ok": True, "path": path.relative_to(home).as_posix()})
                    return
                if parsed.path == "/api/study/refresh":
                    self._send_json(200, {"ok": True, **study.refresh_question_banks(home, body.get("curriculum", ""))})
                    return
                if parsed.path == "/api/study/trust":
                    result = study.set_question_trust(
                        home, body.get("bank", ""), body.get("question_id", ""), body.get("trust", "verified"),
                    )
                    self._send_json(200, {"ok": True, **result})
                    return
                if parsed.path == "/api/study/answer":
                    self._send_json(200, {"ok": True, **study.get_question_answer(home, body.get("question_id", ""))})
                    return
                if parsed.path == "/api/study/submit":
                    self._send_json(200, {"ok": True, **study.submit_answer(
                        home, body.get("question_id", ""), body.get("response", ""),
                        elapsed_seconds=body.get("elapsed_seconds", 0),
                    )})
                    return
                if parsed.path == "/api/study/review-answer":
                    self._send_json(200, {"ok": True, **study.get_question_for_review(home, body.get("question_id", ""))})
                    return
                if parsed.path == "/api/study/attempt":
                    result = study.record_attempt(
                        home, body.get("question_id", ""), body.get("rating", ""),
                        elapsed_seconds=body.get("elapsed_seconds", 0), exam_id=body.get("exam_id", ""),
                        response=body.get("response", ""),
                    )
                    self._send_json(200, {"ok": True, **result})
                    return
                if parsed.path == "/api/syllabus/read":
                    self._send_json(200, syllabus.read(home, str(body.get("repo", ""))[:200], str(body.get("path", ""))[:300]))
                    return
                if parsed.path == "/api/drill/new":
                    self._send_json(200, drill.new_drill(home, body.get("kind", ""), body.get("subject", "")))
                    return
                if parsed.path == "/api/drill/grade":
                    if self._tailnet():
                        self._send_json(403, {"error": "Python grading runs only on the laptop itself."})
                        return
                    answers = {str(k)[:8]: str(v)[:4000] for k, v in (body.get("answers") or {}).items()}
                    self._send_json(200, drill.grade(home, body.get("kind", ""), body.get("subject", ""), body.get("seed", 0), answers))
                    return
                if parsed.path == "/api/choice/new":
                    self._send_json(200, quizbank.make_quiz(home, body.get("kind", "quiz"), topic=str(body.get("topic", ""))[:20] or None))
                    return
                if parsed.path == "/api/choice/grade":
                    answers = {str(k)[:60]: str(v)[:300] for k, v in list((body.get("answers") or {}).items())[:40]}
                    self._send_json(200, quizbank.grade_quiz(home, answers, body.get("proofs") if isinstance(body.get("proofs"), dict) else None))
                    return
                if parsed.path == "/api/drill/retry":
                    if self._tailnet():
                        self._send_json(403, {"error": "Python grading runs only on the laptop itself."})
                        return
                    ok, note = drill.retry(home, body.get("kind", ""), body.get("subject", ""), body.get("seed", 0),
                                           str(body.get("qid", ""))[:8], str(body.get("answer", ""))[:4000], weak=body.get("weak") or [])
                    self._send_json(200, {"ok": ok, "note": note})
                    return
                if parsed.path == "/api/exam/topics":
                    self._send_json(200, {"topics": fullexam.topics(home), "history": fullexam.history(home)})
                    return
                if parsed.path == "/api/exam/new":
                    wanted = str(body.get("topic", "")).strip().lower()
                    topic = next((t for t in fullexam.topics(home) if t.lower() == wanted), None)
                    if topic is None:
                        raise ValueError("Unknown topic.")
                    seed = secrets.randbelow(900_000) + 1
                    style = examstyle.load(home)
                    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-") or "topic"
                    name = f"exam-{slug}-{clock.today().isoformat()}-s{seed}"
                    fullexam.build(home, topic, seed, clock.today().isoformat(), style, name=name)
                    sheet = fullexam.public(home, name, style)
                    if self._tailnet() and any(i.get("kind") == "sql" for i in sheet["items"]):
                        for suffix in (".md", ".key.json"):  # a sheet that cannot be marked here is not kept
                            (Path(home) / "reviews" / (name + suffix)).unlink(missing_ok=True)
                        self._send_json(403, {"error": "This topic has SQL questions, which are marked only on the laptop. Open the Cockpit there."})
                        return
                    self._send_json(200, sheet)
                    return
                if parsed.path == "/api/exam/mark":
                    key_file = fullexam.sheet_path(home, str(body.get("id", ""))).with_suffix(".key.json")
                    has_sql = bool(json.loads(key_file.read_text(encoding="utf-8")).get("sql")) if key_file.exists() else True
                    if self._tailnet() and has_sql:
                        self._send_json(403, {"error": "SQL marking runs only on the laptop itself."})
                        return
                    answers = body.get("answers") or {}
                    given = {int(k): str(v)[:4000] for k, v in list(answers.items())[:60]}
                    meta = {"elapsed": int(body.get("elapsed") or 0), "sure": {str(k): bool(v) for k, v in list((body.get("sure") or {}).items())[:60]}}
                    self._send_json(200, fullexam.finish(home, fullexam.sheet_path(home, str(body.get("id", ""))), given, clock.today(), meta=meta))
                    return
                if parsed.path == "/api/study/exam":
                    result = study.compose_exam(
                        home, title=body.get("title", "Practice Exam"), subject=body.get("subject", ""),
                        count=body.get("count", 10), minutes=body.get("minutes", 60),
                    )
                    self._send_json(200, {
                        "ok": True, "exam_id": result["exam_id"],
                        "exam_path": result["exam_path"].relative_to(home).as_posix(),
                        "key_path": result["key_path"].relative_to(home).as_posix(),
                    })
                    return
                self._send_json(404, {"error": "Not found"})
            except ValueError as err:
                self._send_json(400, {"error": _safe_message(err)})
            except Exception:
                self._send_json(400, {"error": "Invalid or unsafe request."})

    Handler.lifeos_write_nonce = write_nonce
    return Handler


def serve_cockpit(home, host="127.0.0.1", port=8765, allow_hosts=(), owner=""):  # pragma: no cover - interactive server loop
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("Refused non-local host: cockpit server binds only to localhost.")
    ThreadingHTTPServer.daemon_threads = True
    server = ThreadingHTTPServer((host, int(port)), make_cockpit_handler(home, allow_hosts=allow_hosts, owner=owner))
    try:
        server.serve_forever()
    finally:
        server.server_close()
