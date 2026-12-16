"""The words and little pictures of the phone bot: progress bars, praise, round headers and recaps. Pure text, no I/O."""

DAILY_GOAL = 15
ROUND_SIZE = 10  # the default; life/study-plan.md `- round` lines set it per day (lessonplan.round_size)
RIGHT = ("Nailed it.", "Clean answer.", "That one is yours.", "Sharp.", "Exactly.", "Smooth.")
WRONG = ("It comes back, and then it sticks.", "One more look and it is yours.", "Wrong today, right next week.", "Good try: read the fix once.")
MEDAL = ((1.0, "🏆 Perfect round!"), (0.8, "💪 Strong round."), (0.6, "👍 Solid round."))


def bar(done, total):
    return "▰" * max(0, min(done, total)) + "▱" * max(0, total - done)


def pick(options, n):
    return options[n % len(options)]


def header(topic, i=None, n=None):
    return f"🎯 Question ({topic})" + (f" · {i} of {n}  {bar(i - 1, n)}" if i and n else "")


def right_line(count, streak):
    fire = f" 🔥 {streak} in a row" if streak >= 2 else ""
    return f"✅ Right! {pick(RIGHT, count)}{fire}"


def wrong_line(answer, why, count):
    return f"❌ Not quite. Correct answer: {answer}. {why}\n{pick(WRONG, count)}"


def recap(right, size, answered_today, streak_days=0):
    medal = next((m for share, m in MEDAL if size and right / size >= share), "🌱 Tough round: the misses come back, that is how it sticks.")
    goal = f"Today: {min(answered_today, DAILY_GOAL)}/{DAILY_GOAL}  {bar(min(answered_today, DAILY_GOAL) * 8 // DAILY_GOAL, 8)}"
    days = f"\n📅 {streak_days} day{'s' if streak_days != 1 else ''} in a row" if streak_days > 1 else ""
    return f"🏁 Round done: {right}/{size}  {bar(right, size)}\n{medal}\n{goal}{days}\nNext round in the next hour, or send /round now."


def challenge_title(first):
    return "🌅 Morning challenge: one detailed task to wake the brain up." if first else "🌙 Last call: one detailed task before you close the day."


def split_message(text, limit=3500):
    """Split a long message at line breaks into parts of at most `limit` characters, labelled (1/n) when there is more than one."""
    parts, cur = [], ""
    for line in str(text).split("\n"):
        while len(line) > limit:
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:limit])
            line = line[limit:]
        if cur and len(cur) + 1 + len(line) > limit:
            parts.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    parts.append(cur)
    if len(parts) > 1:
        parts = [f"{p} ({i}/{len(parts)})" if len(p) + 8 <= limit else p for i, p in enumerate(parts, 1)]
    return parts
