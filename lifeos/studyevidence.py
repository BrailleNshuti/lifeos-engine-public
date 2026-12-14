"""Integrity checks for the local Study source → question trust chain."""
import hashlib
import json
from pathlib import Path
import re

MAX_SOURCE_BYTES = 262_144


def _slug(value):
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")[:80] or "concept"


def _source(home, rel_path, error):
    home = Path(home).resolve()
    rel = Path(str(rel_path).replace("\\", "/"))
    if rel.is_absolute() or ".." in rel.parts or not rel.parts or rel.parts[0] != "learning":
        raise error("Study evidence path must stay inside the LifeOS learning folder.")
    path = (home / rel).resolve()
    try:
        path.relative_to(home)
    except ValueError as caught:
        raise error("Study evidence path escaped the LifeOS home.") from caught
    if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
        raise error("Study evidence source is missing or unreadable.")
    if path.stat().st_size > MAX_SOURCE_BYTES:
        raise error("Study evidence source is too large.")
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as caught:
        raise error("Study evidence source must be UTF-8 text.") from caught


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _norm(value):
    value = re.sub(r"```.*?```", "", str(value or ""), flags=re.S)
    value = re.sub(r"!\[[^]]*\]\([^)]*\)", "", value)
    value = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"^\s*[-*+]\s+", "", value, flags=re.M)
    return " ".join(value.split())


def _concepts(text):
    if text.startswith("---\n"):
        parts = text.split("---", 2)
        text = parts[2].lstrip("\r\n") if len(parts) == 3 else text
    found = []
    for match in re.finditer(r"^#{2,4}\s+(.+?)\s*$", text, re.M):
        concept = _slug(match.group(1))
        if concept not in found:
            found.append(concept)
    return found


def _concept_at(text, source_rel, citation):
    match = re.fullmatch(re.escape(source_rel) + r":L(\d+)-L(\d+)", str(citation or ""))
    if not match:
        return ""
    line_start = int(match.group(1))
    found = ""
    for number, line in enumerate(text.splitlines(), 1):
        if number > line_start:
            break
        heading = re.match(r"^#{2,4}\s+(.+?)\s*$", line)
        if heading:
            found = _slug(heading.group(1))
    return found


def assert_question(home, question, error=ValueError):
    """Return the exact cited span, or raise if the question no longer matches."""
    source_rel = str(question.get("source_path", ""))
    source_text = _source(home, source_rel, error)
    if _sha(source_text) != question.get("source_sha256"):
        raise error("Source changed after this question was grounded; regenerate its bank.")
    lines = source_text.splitlines()
    match = re.fullmatch(re.escape(source_rel) + r":L(\d+)-L(\d+)", str(question.get("citation", "")))
    if (not match or int(match.group(1)) < 1 or int(match.group(2)) < int(match.group(1))
            or int(match.group(2)) > len(lines)):
        raise error("Question citation is invalid; regenerate its bank.")
    start, end = int(match.group(1)), int(match.group(2))
    span = lines[start - 1:end]
    answer, cited = _norm(question.get("answer", "")), _norm("\n".join(span))
    prompt = re.match(r"^\s*(?:Q|Question)\s*:\s*(.+)$", span[0], re.I)
    explicit = re.match(r"^\s*(?:A|Answer)\s*:\s*(.+)$", span[1], re.I) if prompt and len(span) > 1 else None
    supported = answer == _norm(explicit.group(1)) if explicit else re.search(
        r"(?<![\w+\-−.])" + re.escape(answer) + r"(?!\w)", cited,
    )
    if not answer or not supported:
        raise error("Question answer is not supported by its cited source span.")
    if explicit and _norm(prompt.group(1)) != _norm(question.get("prompt")):
        raise error("Question prompt is not supported by its cited source span.")
    heading = re.match(r"^#{2,4}\s+(.+)$", span[0])
    if heading:
        title = heading.group(1).strip()
        expected_prompt = title if title.endswith("?") else f"Explain {title} from memory."
        section_end = next((i for i in range(start, len(lines)) if re.match(r"^#{2,4}\s+(.+)$", lines[i])), len(lines))
        expected_answer = _norm("\n".join(lines[start:section_end]))[:900]
        if question.get("prompt") != expected_prompt or answer != expected_answer.strip():
            raise error("Question is not supported by its full source section.")
    rubric_line = lines[start + 1] if explicit and start + 1 < len(lines) else ""
    rubric = re.match(r"^\s*Key\s*points?\s*:\s*(.+)$", rubric_line, re.I)
    expected = [v.strip()[:180] for v in re.split(r"\s*[|;]\s*", rubric.group(1)) if v.strip()][:8] if rubric else []
    if question.get("key_points", []) != expected:
        raise error("Question rubric is not supported by its source.")
    return "\n".join(span)


def audit(home, sources, banks, curricula, error=ValueError):
    """Return integrity problems and verified concept coverage without source text."""
    problems, stale, invalid, unsupported = [], [], [], []
    verified, verified_tags = 0, {}
    for bank in banks:
        bank_path, source_info = bank["path"], bank.get("source", {})
        source_rel = str(source_info.get("path", ""))
        try:
            source_text = _source(home, source_rel, error)
        except error:
            stale.append(bank_path)
            problems.append(f"stale bank {bank_path}: source is missing or unreadable")
            continue
        source_sha = _sha(source_text)
        if source_sha != source_info.get("sha256"):
            stale.append(bank_path)
            problems.append(f"stale bank {bank_path}: source hash changed")
            continue
        for question in bank.get("questions", []):
            qid = str(question.get("id", "unknown"))
            if question.get("source_path") != source_rel or question.get("source_sha256") != source_sha:
                invalid.append(qid)
                problems.append(f"invalid source provenance for question {qid}")
                continue
            try:
                assert_question(home, question, error)
            except error as caught:
                if "not supported" in str(caught):
                    unsupported.append(qid)
                    problems.append(f"answer for question {qid} is not supported by its cited source span")
                else:
                    invalid.append(qid)
                    problems.append(f"invalid citation for question {qid}")
                continue
            if question.get("trust") in ("verified", "trusted"):
                verified += 1
                tags = [str(tag) for tag in (question.get("tags") or []) if str(tag)]
                inferred = _concept_at(source_text, source_rel, question.get("citation"))
                verified_tags.setdefault(source_rel, set()).update(tags + ([inferred] if inferred else []))

    curriculum_rows = []
    for curriculum in curricula:
        all_concepts, covered = [], set()
        for step in curriculum["steps"]:
            concepts = list(step.get("concepts") or [])
            if not concepts:
                try:
                    concepts = _concepts(_source(home, step["source_path"], error))
                except error:
                    concepts = []
            all_concepts.extend(c for c in concepts if c not in all_concepts)
            covered.update(verified_tags.get(step["source_path"], set()))
        missing = [concept for concept in all_concepts if concept not in covered]
        curriculum_rows.append({
            "id": curriculum["id"], "title": curriculum["title"], "concept_count": len(all_concepts),
            "verified_concepts": len(set(all_concepts) & covered), "missing_concepts": missing,
        })
    return {
        "status": "blocked" if problems else "ready", "ready_for_exam": not problems and verified > 0,
        "source_count": len(sources), "bank_count": len(banks),
        "question_count": sum(row["question_count"] for row in banks), "verified_questions": verified,
        "stale_banks": stale, "invalid_citations": invalid, "unsupported_answers": unsupported,
        "curricula": curriculum_rows, "problems": problems,
    }

def telegram_cards(home, error, guard, source_allowed):
    """Select a minimal typed-recall payload; never copy source paths, metadata or excerpts."""
    home = Path(home).resolve()
    root = home / "learning"
    banks = root / "question-banks"
    if not banks.is_dir() or banks.resolve() != banks:
        return []
    cards = {}
    for bank_path in sorted(banks.glob("*.json")):
        if bank_path.is_symlink():
            continue
        try:
            bank = json.loads(bank_path.read_text(encoding="utf-8"))
            if not isinstance(bank, dict) or bank.get("schema_version") != 1:
                continue
            source, questions = bank.get("source"), bank.get("questions")
            if not isinstance(source, dict) or not isinstance(questions, list):
                continue
            rel = source.get("path")
            if not isinstance(rel, str):
                continue
            text = _source(home, rel, error)
            path = home / rel
            if path.resolve() != path or not path.is_relative_to(root) or not source_allowed(path, root):
                continue
        except (OSError, UnicodeError, json.JSONDecodeError, error):
            continue
        header = text.split("\n---\n", 1)[0] if text.startswith("---\n") and "\n---\n" in text else ""
        topics = re.findall(r"^telegram_topic:[ \t]*([a-z0-9][a-z0-9-]{0,39})[ \t]*$", header, re.M | re.I)
        sha = _sha(text)
        if len(topics) != 1 or sha != source.get("sha256"):
            continue
        topic = topics[0].lower()
        for question in questions:
            if (not isinstance(question, dict) or question.get("trust") not in ("verified", "trusted")
                    or question.get("type") != "short_answer" or question.get("source_path") != rel
                    or question.get("source_sha256") != sha):
                continue
            qid, prompt, answer = (question.get(key) for key in ("id", "prompt", "answer"))
            if not (isinstance(qid, str) and re.fullmatch(re.escape(sha[:10]) + r"-[0-9]{3}", qid)
                    and isinstance(prompt, str) and 1 <= len(prompt) <= 500
                    and isinstance(answer, str) and 1 <= len(answer) <= 120):
                continue
            try:
                span = assert_question(home, question, error)
                if not re.match(r"^\s*(?:Q|Question)\s*:", span, re.I):
                    continue
                guard(f"{topic}\n{prompt}\n{answer}")
            except (OSError, error):
                continue
            cards.setdefault(qid, {"qid": "study:" + qid, "topic": topic, "question": prompt,
                                   "answers": [" ".join(answer.lower().split())], "shown": [answer],
                                   "why": "Review this concept in your Study notes.", "wrong": []})
    return list(cards.values())
