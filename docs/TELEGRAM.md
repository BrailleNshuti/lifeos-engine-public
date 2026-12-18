# Telegram check-in: setup

One bot, only you. About ten minutes. The bot token is a password: enter it only in the secret store of your scheduler, never in a file or a chat.

1. **Create the bot.** In Telegram open `@BotFather`, send `/newbot`, pick a name and a username ending in `bot`. BotFather replies with a token. Keep it private.
2. **Find your chat id.** Open your new bot, press Start, send "hi". Then open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser; the number in `"chat":{"id":...}` is your chat id. Only that id is ever answered.
3. **Store two secrets** in the place that runs the hourly job (for example GitHub: repository, Settings, Secrets and variables, Actions): `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
4. **Run it hourly.** The job runs `lifeos telegram tick` once an hour (any scheduler works; a GitHub Actions workflow is free for a private repo within the student quota). Hours are in your time zone (`--tz`, default Europe/Berlin). Scheduled jobs can start a few minutes late, so replies are graded when the next tick runs.
5. **Answer in a few words.** A right answer gets one line. A wrong answer gets the correct answer and a short why, and that question returns later. Anything private-looking is refused, not saved.

Hours: 06:00 plan, 09:00 top three, 22:00 graded summary. A line `- low-priority | 2030-01-01 | Label | what to do` in `life/study-plan.md` adds a lowest-priority block: it is the last block of the 06:00 plan ("lowest priority, skipped first"), the 22:00 summary reports its minutes from `logs/hours.csv` (area = label in lower case) with a four-week average for information only (missed time expires, no catch-up), and the hourly lesson serves a track of that name last. A later line for the same label replaces it from its date; the text `off` pauses it: no plan or summary line, no lesson of the track of that name, no question of that topic in rounds or reviews, and the Saturday plan does not name it, until a later line for the label restarts it. A line `- restart | 2030-01-10 | elective` (scope `elective` or `all`) restarts from that day: lessons of the scope served before it are served again from lesson 1, and older answers, mocks and misses of the scope no longer count anywhere; the files keep them. The 06:00 plan and the 22:00 summary of the restart day say "Day 1 of the restart" in one line. From 07:00 to 21:00, the bot opens a practice round or an eligible written/SQL task; see Rounds below.
Your own questions: `life/hourly.md`, one per line: `topic | question | answer; other answer | explanation`. Add a fifth part with three wrong options (`| wrong; wrong; wrong`) and the question comes with A to D buttons; you can still type. In lesson files the same is `- Q: ... | A: answer | W: wrong; wrong; wrong`. Update the engine before you commit data that uses the fifth part: an older engine skips such lines.
Records: `logs/hourly.jsonl` (append-only). Data goes through Telegram's servers; keep questions and plans free of personal data.

## Read a lesson again: /lesson

The hourly lesson card arrives once. If you could not read it (in class, on the train), ask for it again:

- `/lesson`: every lesson served today, oldest first, as the same card (title and body, never the quiz or its answers).
- `/lesson <code>`: one lesson. Codes are forgiving about case and spaces: `/lesson 101-db-01`, `/lesson 101`, `/lesson db 1`,
  `/lesson de 3` (course letters of the elective track), or a track and number for the others, such as `/lesson german 1`.
  An unknown or ambiguous code answers with up to five close codes.
- `/lesson list [track]`: the codes of a track (elective by default), ✅ for served and ▫️ for not yet. Long lists come in parts.

These commands only read. They do not log a lesson as served, change today's quota, move the 1, 3, 7 and 21 day reviews, or
change what the next hour serves. Like every command, they answer only your own chat id.

## Study plan pacing, one course at a time, and the weekly mock prep: /prep

`life/study-plan.md` paces the elective lessons: `- elective | 2030-03-01 | db, de, ita, itp | 2 a day`. A comma means one course
after the other (a later course starts when the earlier one has served its last lesson); `+` runs courses hand in hand. The optional
`| 2 a day` caps the daily number, so a missed day moves the end date (the 06:00 plan says to when) instead of doubling a later day.

A line `- prep | 2030-01-01 | saturday` (the latest line on or before a day applies; `off` ends it) makes that weekday a mock-prep day:
no new lessons, and it does not count as a lesson day in the pacing. On that day:

- 06:00 plan: says it is mock prep; the last line says rounds run 07:00 to 12:00 and the bot is quiet from 13:00.
- From the first hourly run (07:00): one message with what tomorrow's mock covers per course, the week's missed questions and the
  concepts missing in written answers (`logs/misses.jsonl`), a digest of the week's lessons (title and the `**Earns marks:**` line
  or the first point, each with its `/lesson <code>`) and a checklist. Then a round (10 questions by default) every hour until 12:00, drawn
  only from the lessons served in the last seven days, last answered wrong first, then the least asked.
- From 13:00: nothing on its own (no rounds, no lesson, no 22:00 summary). Reminders you scheduled yourself still arrive, and a
  command you send is still answered.

`/prep` sends the same message and starts a prep round on any day (midweek it shows the coming Sunday's coverage as of now).

Booked exam days. A written exam in `life/exams.md` with an exact date and a booking status
(`- 2030-01-12 | database | exam | 3 | booked`; also `confirmed` or `scheduled-on-demand`) changes two days; a date without a
status (a placeholder) changes nothing:

- The day before: no new lesson of any track (light recall only); rounds still run. The 06:00 plan says so, and the 22:00 summary
  the day before that says tomorrow has no new lessons.
- The exam day: never a prep day, even on the prep weekday. No lesson, no prep message, no round and no 22:00 summary; the 06:00
  plan names the exam ("Nearest exams: ... today") and ends with "No rounds today", and the 09:00 top three starts with the exam.
- Neither day counts as a lesson day, so the pacing spreads the remaining lessons over the other days.
- After its last booked exam a course leaves the Sunday mocks ("exam taken, no more mocks"), the Saturday prep coverage and
  `lifeos forge forecast`.

Sunday mocks test only what was taught. A course whose lessons are all served before the day gets the complete paper. A course still
being taught gets a partial mock: multiple choice only, from pool lines (`learning/mocks/<topic>-pool.md`) whose `| L: db-03` tag
names a lesson served before the day (SQL and written tasks are not tied to lessons, so they wait for the complete paper). A course
not started is not tested. The sheet, the 06:00 plan and the prep message say the coverage ("lessons 1-7 of 14"). Partial results
are logged with that coverage and never count toward readiness or the whole-course forecast; `lifeos forge forecast` shows them on
their own line ("covers lessons 1-7 of 14").

## Live replies and a reliable hourly timer (about 15 minutes, once)

GitHub's own hourly schedule is unreliable (it can skip runs for hours). The same free Cloudflare Worker fixes both problems: it answers each message you send within about a minute, and a Cron Trigger starts the hourly check-in on time. You need: a free Cloudflare account, your bot token, your chat id, and a GitHub token made in step 1.

1. **GitHub token for the Worker.** github.com, your profile picture, Settings, Developer settings, Personal access tokens, Fine-grained tokens, Generate new token. Name `lifeos-telegram`, expiration 1 year, Repository access: Only select repositories, choose your data repo (`lifeos`). Repository permissions: Contents, Read and write (Metadata read is added automatically). Generate, copy the token once (starts with `github_pat_`). Keep it for step 4.
2. **Cloudflare account.** dash.cloudflare.com, sign up with your email, confirm the email. No card is needed for the free plan.
3. **Create the Worker.** Left menu, Workers & Pages, Create, Start with Hello World, name it `lifeos-telegram`, Deploy. Click Edit code, select all, delete, paste the whole of `integrations/telegram-worker.js`, click Deploy. Copy the Worker address shown (like `https://lifeos-telegram.yourname.workers.dev`).
4. **Four secrets.** Worker, Settings, Variables and Secrets, Add, Type: Secret, then Deploy:
   - `TELEGRAM_SECRET`: make up 30 or more random letters and digits (no spaces). Write it down; step 6 needs it.
   - `TELEGRAM_CHAT_ID`: your chat id (numbers only).
   - `GH_REPO`: `<owner>/<your-data-repo>` (owner/name of your data repo).
   - `GH_TOKEN`: the token from step 1.
5. **Hourly timer.** Worker, Settings, Triggers, Cron Triggers, Add, enter `7 * * * *`, Add. (Times are UTC; every hour is every hour.)
6. **Point Telegram at the Worker.** Open this once in your browser, filled in with no spaces: `https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=<WORKER_ADDRESS>&secret_token=<TELEGRAM_SECRET>`. You should see `"ok":true`. To go back to hourly-only, open `.../deleteWebhook`.
7. **Test.** Send `/start` to your bot: it answers within a minute. In Cloudflare, Worker, Triggers, Cron Triggers also has a Test button for the timer; in GitHub, Actions, `telegram-hourly` shows a run for each.

Buttons: the Worker forwards A–D taps with the question-bound callback reference (only from your chat id). Secret `TELEGRAM_BOT_TOKEN` (add it to the Worker too: Settings, Variables and Secrets) makes the tapped button stop spinning and switches on the outside alarm: if no question was logged for 3 hours between 10:00 and 21:59 Berlin time and you have not paused, the Worker sends you one Telegram message (again at 9 and 21 hours). Grading never needs it. Paste the new `integrations/telegram-worker.js` into the Worker and deploy again; no new webhook is needed (Telegram sends taps to the same address).

The data repo workflow must accept both event types (`telegram-update` for your messages, `telegram-tick` for the timer) and run `reply` only for the first; the shipped `telegram-hourly.yml` does.

Limits: GitHub keeps one waiting run per workflow, so a burst of three or more messages inside the same 30 seconds can lose one. Every message uses about a minute of free Actions time. The Worker rejects anything without the secret header and anything not from your chat id.

Custom questions from the hourly bank are labelled **Course evidence unverified**. The local Study audit checks the separate source-backed question banks.

With covered-unit recall enabled, report completion only after you finish: `db 1`, `db2`, `de 2` and `/covered db 1`
use the same course/unit history. Codes ignore case; known official module IDs work with a space before the unit. Use `/codes`
to check what is mapped. `ITM 1` logs a slide session, but cannot unlock mixed-session questions. Cockpit displays synced
completion and can copy a code for Telegram without writing its own separate record.
Use `/coverage` for confirmed mapped units or slide sessions per course. A course without a verified denominator has no
percentage. Coverage is not exam readiness.
An optional verified `textbook_units` count in a course's private catalogue row enables recording and coverage only.
It cannot unlock recall questions; those require a separate question source mapping.

The optional `checkpoint_db_unit1: true` pilot separates studying Database Unit 2 from unlocking its recall.
Mark Database Unit 1 studied, then request `/checkpoint`. Allow about 25 minutes for its 100-point, closed-book practice paper.
Submit once using `/checkpoint-submit PAPER-ID` followed by all 12 A–D answers. A score of at least 90 unlocks Unit 2
recall after Unit 2 is marked studied. An unsuccessful attempt records a repair list; the next requested paper is a fresh form.
If the reviewed forms run out, Unit 2 stays locked and the bot reports that a fresh form is needed. It never cycles the old papers
or issues papers hourly. The ordinary quiz history is preserved. While Unit 2 is marked studied but its gate is pending, the
Database pilot sends eligible due reviews only, without repeating the same item that day. A quiet checkpoint notice can appear
at most once a day when no review can be sent. Normal covered recall applies before that Unit 2 mark and after a pass.
This is a practice checkpoint, not an official exam mark. Existing forms and their fingerprints are immutable; add reviewed forms
with independent keys to the bank instead of editing ones already issued.

## Cockpit reminders while the browser is closed

The hourly job sends due and overdue reminders from the private queue between 06:00 and 22:00 in the configured time zone, up to four per day. The next successful tick catches up after a missed run. A synced reminder can reach you while the laptop is asleep. New reminders and edits saved offline reach the queue after the laptop reconnects and syncs.

1. In the **private** data repository, create a branch named `telegram-reminders` containing a root `reminders.json` file with `[]`. The existing `telegram-hourly` job needs write access to `telegram-logs` to save a delivery claim before sending.
2. From the engine checkout, run `python -m lifeos.remindcloud --home PATH --repo OWNER/PRIVATE-REPO` using GitHub CLI credentials for the private repository. Schedule this command every few minutes independently of the Cockpit. It uploads only dates and text for open reminders and leaves the queue alone when it already matches.
3. Use **Done** in Today to remove an item from the next sync. The `reminders-off` file in the local home publishes an empty queue on the next sync. Removing the file resumes delivery. `LIFEOS_REMIND_DRY=1` on the sending job records would-send events without consuming the reminders.

Keep the data repository private. GitHub retains queue revisions containing reminder text. The delivery log on `telegram-logs` contains only hashed identifiers, dates and status. A confirmed Telegram rejection can be retried on a later tick. A lost acknowledgement leaves an unconfirmed claim for inspection, because sending again could produce a second message. Inspect `logs/telegram-reminder-deliveries.json` on that branch if a reminder may have been affected.

## Rounds, Hint and Skip
Each hour from 07:00 to 21:00 starts a round of multiple-choice questions, 10 by default; a line `- round | 2030-01-07 | 10 | electives` (or `| all`) in `life/study-plan.md` sets the size from its date. With `electives` a round draws only items of elective lessons already taught (their quiz lines and the mock-pool lines tagged with a served lesson): every other question a review (a miss, an item not yet mastered, or one due 1, 3, 7 or 21 days after its lesson), the questions between them new items, newest lesson first; nothing from a lesson not yet served. `/coverage` without a topic shows per course what has passed your eyes (seen, right, mastered = right on two different days), the weakest items and some not yet seen; the 22:00 summary has one such line per course. A track other than the electives whose lessons are all served is not served again, and a `low-priority` line with the text `on` ends a pause and puts the track back at its normal priority. Mock papers: every Sunday three different papers per course in play (taught that week, or finished with its exam next; partial papers only from lessons served before the day), and on each day of the last week before an exam day (Sunday to Thursday) one full paper per course of that day plus one 90-point weakest-topics paper (`weakest` in Cockpit) from the lessons answered wrong most; the 06:00 plan names the number of papers and the total time. Successive sheets of one course in a week take new questions until its pool runs out. tap an answer and the next question arrives in the same message with the feedback, a progress bar and your streak. The 07:00 round is one SQL task and the 21:00 round one written task when `plan/rubrics/*.md` exists; otherwise they are normal rounds. Buttons: A to D, Hint (rules out one wrong option) and Skip. Commands: /round (start now), /streak, /hint, /skip. Redeploy `integrations/telegram-worker.js` once so the Hint and Skip buttons are forwarded (a plain redeploy, no new webhook).

A round uses up to five distinct questions and starts with the current focus topic when eligible questions exist. `next` can resume the open question. Skips are shown separately; they are not graded wrong. Weekly Review reports attempted Telegram answers separately from completed commitments. The Cockpit can read a locally fetched continuation of the log without merging it; if the histories diverge, it keeps the local log instead of guessing.

For exam-eve mode, use an explicit written-sitting entry in the private calendar: `- YYYY-MM-DD | topic | written-exam | 2 | booked`. `confirmed` also works; use `scheduled-on-demand` only for an eligible written sitting you chose and verified. An unconfirmed target or date-only entry remains visible but cannot take over the quiz, and the exam topic must have eligible questions.

## Calculations, papers and the days around an exam

- `/calc` sends one exam calculation with fresh numbers (never the same twice), only from lessons already taught and never for a course
  whose exam is behind: `/calc db`, `/calc de`, `/calc itp` pick a course, `/calc stats` lists each calculation's state. Reply with the
  number; units, `120,000` and `0,83` are read; within one unit of the last decimal asked for (or 0.5 %) is right. The worked solution
  follows either way. Not-yet-mastered calculations come first (mastered = right on two different days, last answer right).
- `/papers` lists today's mock papers, as in the 06:00 plan. A full paper of a course with practice-paper files
  (`learning/mocks/papers/<course>-paper-NN.md` with `-key.md`, open parts marked by rubric lines with `src: <course>-paper-NN#<n>`) is
  served whole, each file once since the restart; then pool papers. No paper repeats a question or written task within seven days.
- After a mock every multiple-choice miss comes back as a fix line (right answer and lesson), leads the next rounds until answered right,
  and weighs in the weakest-topics paper together with round misses.
- The 07:00 detailed task is one SQL task until three days before a booked Database exam, then a written task.
- The day before an exam: rounds of 5 from your misses and due reviews only, no new material, no mock and no detailed task; the 06:00 plan
  says bed by 22:00. On the Sunday that starts the last week before an exam the last-week rule applies (three papers), not the Sunday rule.
- `- exam-check | 7 | check the exam time and allowed aids; ID card ready` in `life/study-plan.md` adds that line to the 06:00 plan seven
  days before each booked exam (any number of days, several lines allowed). Keep numbers such as IDs out of it.

## Optional reviewed Study notes

Only notes you have permission to share with Telegram should opt in. Put
`telegram_topic: sql` in the note's frontmatter (choose the exact topic key
you use in the bot). Build the Study question bank again after adding or
changing this header, then explicitly verify the individual Q:/A: cards you
want to use. Long explanations, answer keys, stale banks, and unverified
questions remain local. The private adapter returns short, typed recall only;
it does not invent distractors, send messages, or include source paths.

Request one of those cards on demand with `/studycard` or `/studycard sql`. This opens a typed item only when no other practice is open. It doesn't schedule opted-in cards or put them in multiple-choice rounds. Use the specific short answer: letter case and extra spaces do not matter, but words and punctuation do. If the note changes or the card loses verification after sending the prompt, an old reply is not scored and the answer isn't revealed.

## Roll out quiz receipts without losing proof

“Recorded by bot” means the runner wrote the score; it does not mean the branch push or Cockpit sync finished. In Cockpit, the receipt is visible only once its log is available locally.

1. Run `pytest -q tests/test_telegram_bridge.py` (requires Node.js 18+). It exercises a synthetic Worker request, captured GitHub dispatch, the real reply CLI and Bot API encoder, and the Cockpit receipt read. The simulated transports test retry, late taps, deduplication and acknowledgments; they don't verify live GitHub scheduling, branch push, or phone delivery. Do not exercise deduplication or late buttons against a live chat.
2. Keep the private data checkout and its workflow private. In its public-engine checkout step pin the tested full commit SHA (rather than a moving branch/tag); verify that an update ID reaches the reply command on both paths. Record the previously deployed SHA for rollback. Keep the Worker and its secrets untouched unless the existing bridge cannot pass that ID.
3. On an authorized disposable round, answer one question, then send `/receipt`. Check that the exact opaque `tg-…` reference appears once on a scored `answered` row in `logs/hourly.jsonl`, and that any `answer_ack` carries the same reference. A saved answer survives a failed feedback send. Acknowledgment means the send API accepted feedback or a replacement receipt, not that a phone displayed it or that a user read it. If the CLI reports a nonzero status, inspect the receipt before rerunning the same delivery; GitHub workflow acceptance does not retry failed steps by itself. On interruption, send `/next` rather than tapping an old button.
4. Fetch (don't merge) the private log branch where the Cockpit reads it. Verify the same scored reference in the actual Cockpit. If the private log and fetched log diverge, diagnose the mismatch rather than concatenating or overwriting histories.
5. For a held rollout, restore the previous pinned revision; keep the answer log and its extra fields. Local persistence and retries share a single log lock, which does not coordinate two independent checkouts. Preserve the private workflow's existing single-writer control.

Receipts cover scored interactive quiz answers. Free-typed replies are matched to the currently open quiz question; buttons bind to a specific ask. A quiz receipt is not a written or SQL drill grade, and it does not certify exam readiness. Confidence taps describe what you believed at the time, not an extra point.

A changed fetched Telegram log revision is included in Cockpit’s live data stamp. A reload is not required, and this does not automatically fetch or merge the log branch.

### Pick up where you stopped

Send `/resume` to see the same open quiz item, SQL fixture, or written task without opening anything new or revealing an answer. Choice buttons keep their original binding and order. If the task expired, changed, or is no longer allowed, the bot won’t silently replace it. Older items without a saved version check may need to be skipped or completed from the original message before starting something new.

Use `/keep` during an open quiz to retain that round across its next normal hourly slot, once per round. The lesson cadence can still run; nothing is queued. Use `/resume` to continue or `/round` to switch now. A pause, booked written-exam focus or a scheduled opening/closing drill takes priority.


### Covered textbook units
Set an opt-in private `life/covered-recall.json` with `starts` (ISO date), optional `record_from` (earliest date to confirm a unit),
and `units` (course code → unit string → verified source lesson tags). For example:
`{"starts":"2030-01-05","record_from":"2030-01-04","units":{"db":{"1":["db-01","db-02"]}}}`.
Send `/covered db 1` after finishing the whole unit, then `/round` to review. A delivered lesson does not count as completion.
Cockpit Recall reads the same explicit confirmations from the fetched Telegram log and offers source-backed self-checks.
Automatic rounds and old pending prompts are gated by this queue. Existing logs and non-recall tools are retained.
