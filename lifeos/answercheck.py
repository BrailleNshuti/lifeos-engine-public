"""Checking a typed answer against the truth: numbers within a small tolerance (units ignored), otherwise whole words with no negation."""
import re

NEGATIONS = ("not", "no", "never", "without", "isn't", "isnt", "doesn't", "doesnt", "don't", "dont", "wrong", "except")


def numbers(text):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", str(text))]


def _words(text):
    return re.sub(r"[^\w']+", " ", str(text).lower()).split()


def same_answer(given, truth):
    """The same numbers (same count) within a small tolerance, or the same words."""
    a, b = numbers(given), numbers(truth)
    if b:
        return len(a) == len(b) and all(abs(x - y) <= max(0.011, abs(y) * 0.005) for x, y in zip(a, b))
    return _words(given) == _words(truth)


def says(given, truth):
    """Equal to the truth, or containing it as whole words with no negation in the three words before it."""
    if same_answer(given, truth):
        return True
    if numbers(truth):
        return False
    g, t = _words(given), _words(truth)
    if len(" ".join(t)) <= 3 or not t:
        return False
    for i in range(len(g) - len(t) + 1):
        if g[i:i + len(t)] == t and not any(w in NEGATIONS for w in g[max(0, i - 3):i]):
            return True
    return False
