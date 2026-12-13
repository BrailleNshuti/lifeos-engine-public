"""Multiple choice for questions: one right answer plus three written wrong ones, in an order that never changes.

A question carries `answers` (accepted answers; the first is shown) and optionally `wrong` (wrong options you wrote).
`options` returns the four texts in a fixed shuffled order. With a `salt` (the time a question was asked) the order changes from ask to ask, so you
learn the answer, not its letter; a tap on letter B always means the option shown in that ask. Without three distinct wrong options it returns [] and the
question stays a typed one."""
import hashlib

LETTERS = "ABCD"


def _key(text):
    return " ".join(str(text).lower().strip(" .!?").split())


def options(question, salt=""):
    answers = question.get("answers") or []
    if not answers:
        return []
    right, seen, wrong = str((question.get("shown") or answers)[0]).strip(), {_key(answers[0])}, []
    for item in question.get("wrong") or []:
        text = str(item).strip()
        if text and _key(text) not in seen and not any(_key(text) == _key(a) for a in answers):
            seen.add(_key(text))
            wrong.append(text)
    if len(wrong) < 3:
        return []
    qid = str(question.get("qid", ""))
    return sorted([right] + wrong[:3], key=lambda o: hashlib.sha256(f"{qid}|{o}|{salt}".encode()).hexdigest())


def split_wrong(text):
    """`a; b; c` -> ['a', 'b', 'c'] (empty parts dropped)."""
    return [p.strip() for p in str(text).split(";") if p.strip()]
