# Integrated Life overview

When two or more private Life chambers are enabled, a compact overview replaces
the long stack. The existing single-chamber and legacy view is preserved.
The calendar shows a selected actual date, with day buttons, previous/next,
Today and optional arrow-key navigation. Only actual-day panels expose
checkboxes, choices and existing local actions. Other dates display reference
plans without modifying or advancing today's state.

Open Fitness for the day guide and optional equipment recognition, Kitchen
for meal prep and shopping (separate views), Home for reversible household
checklists, and Schedule for routine/class information and existing learning
logging tools. The global Today page adds a concise Life summary; it does not
replace the work/study priorities.

The optional private file `life/fitness-equipment.json` accepts version 1 and
seven arrays (Monday through Sunday), each containing zero to ten objects
with four bounded text fields: `name`, `german`, `cue`, `alternative`. An optional
zero-based `step` index (0–9, unique per day) links machine details back to
the same exercise row.
This is an informational guide to common equipment types, not a confirmed
gym inventory or a requirement to train. Existing private plan files are
unchanged. No network writes, new reminders, scoring or training progression.

Keep any actual equipment reference file owner/system-only and excluded from
Git. Do not copy real routines or other private data into the public repo.
