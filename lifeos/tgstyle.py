"""The words and little pictures of the phone bot: progress bars, praise, round headers and recaps. Pure text, no I/O."""

DAILY_GOAL = 15
ROUND_SIZE = 5
RIGHT = ("Nailed it.", "Clean answer.", "That one is yours.", "Sharp.", "Exactly.", "Smooth.")
WRONG = ("It comes back, and then it sticks.", "One more look and it is yours.", "Wrong today, right next week.", "Good try: read the fix once.")
MEDAL = {5: "🏆 Perfect round!", 4: "💪 Strong round.", 3: "👍 Solid round."}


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
    medal = MEDAL.get(right, "🌱 Tough round: the misses come back, that is how it sticks.")
    goal = f"Today: {min(answered_today, DAILY_GOAL)}/{DAILY_GOAL}  {bar(min(answered_today, DAILY_GOAL) * 8 // DAILY_GOAL, 8)}"
    days = f"\n📅 {streak_days} day{'s' if streak_days != 1 else ''} in a row" if streak_days > 1 else ""
    return f"🏁 Round done: {right}/{size}  {bar(right, size)}\n{medal}\n{goal}{days}\nNext round in the next hour, or send /round now."


def challenge_title(first):
    return "🌅 Morning challenge: one detailed task to wake the brain up." if first else "🌙 Last call: one detailed task before you close the day."
