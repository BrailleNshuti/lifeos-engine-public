import json

from lifeos import study


def _bank(home, name, topic=None, path="sources"):
    rel = f"learning/{path}/{name}.md"
    source = home / rel
    source.parent.mkdir(parents=True, exist_ok=True)
    metadata = f"---\ntelegram_topic: {topic}\n---\n" if topic else ""
    source.write_text(metadata + "# Synthetic note\n\nQ: Which clause groups matching rows?\nA: GROUP BY\n",
                      encoding="utf-8")
    bank = study.write_question_bank(home, rel)
    qid = json.loads(bank.read_text(encoding="utf-8"))["questions"][0]["id"]
    return source, bank, qid


def test_only_current_verified_and_opted_in_short_questions_are_exported(tmp_path):
    source, bank, qid = _bank(tmp_path, "allowed", "sql")
    _, private_bank, private_id = _bank(tmp_path, "local-only")
    study.set_question_trust(tmp_path, private_bank.relative_to(tmp_path).as_posix(), private_id, "trusted")
    assert study.telegram_cards(tmp_path) == []
    study.set_question_trust(tmp_path, bank.relative_to(tmp_path).as_posix(), qid, "verified")
    card, = study.telegram_cards(tmp_path)
    assert card == {"qid": "study:" + qid, "topic": "sql", "question": "Which clause groups matching rows?",
                    "answers": ["group by"], "shown": ["GROUP BY"],
                    "why": "Review this concept in your Study notes.", "wrong": []}
    source.write_text(source.read_text(encoding="utf-8") + "\nChanged source\n", encoding="utf-8")
    assert study.telegram_cards(tmp_path) == []


def test_citation_and_excluded_keys_cannot_be_exported(tmp_path):
    _, bank, qid = _bank(tmp_path, "allowed", "sql")
    study.set_question_trust(tmp_path, bank.relative_to(tmp_path).as_posix(), qid, "verified")
    data = json.loads(bank.read_text(encoding="utf-8"))
    data["questions"][0]["prompt"] = "An unrelated changed prompt"
    bank.write_text(json.dumps(data), encoding="utf-8")
    _, restricted, restricted_id = _bank(tmp_path, "synthetic-only", "sql", "exam-keys")
    study.set_question_trust(tmp_path, restricted.relative_to(tmp_path).as_posix(), restricted_id, "verified")
    assert study.telegram_cards(tmp_path) == []
