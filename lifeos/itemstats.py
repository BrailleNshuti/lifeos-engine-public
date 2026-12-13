"""Which questions deserve a second look? From the Telegram answers: how often each question is right, and which wrong answer
keeps coming back.

A wrong answer picked again and again (at least 3 times, and at least half of all tries) may mean the answer key is wrong, so the
question is listed as `check`. A question answered right 5 times out of 5 is listed as `easy` and can be retired. Counts and
question ids only; no question text. Read only."""
import json

from . import eventlog

MIN_TRIES = 4


def summary(home):
    stats = {}
    for raw in eventlog.lines(home):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("t") != "answered" or not e.get("qid"):
            continue
        s = stats.setdefault(str(e["qid"]), {"n": 0, "right": 0, "wrong": {}, "topic": e.get("topic", "")})
        s["n"] += 1
        if e.get("ok"):
            s["right"] += 1
        else:
            key = " ".join(str(e.get("answer", "")).lower().split())[:80]
            s["wrong"][key] = s["wrong"].get(key, 0) + 1
    check, easy = [], []
    for qid, s in sorted(stats.items()):
        top = max(s["wrong"].values(), default=0)
        if s["n"] >= MIN_TRIES and top >= 3 and top * 2 >= s["n"]:
            check.append({"qid": qid, "topic": s["topic"], "tries": s["n"], "same_wrong": top})
        elif s["n"] >= 5 and s["right"] == s["n"]:
            easy.append({"qid": qid, "topic": s["topic"], "tries": s["n"]})
    return {"check": check, "easy": easy}
