# Cockpit design

Today and Weekly Review use Field Desk. A spruce panel contains the action or decision to make now. A light ledger gives the context and evidence. Use the existing system typography and two columns on wide screens. On a narrow screen, put the action before the ledger in both visual and keyboard order.

Today asks how much time is available and offers an open commitment that fits, a small first step, or a time-sensitive deadline. Weekly Review presents the outcome, proof and next decision together. Record evidence to prove an outcome, and carry open work forward while preserving its historical record.

Give each control and empty state a specific job. Put the schedule and diagnostics after the primary work. Check changed routes on desktop, at phone width, with keyboard focus, and using a failed request and long user text.

Learn uses a neutral writing surface with a narrow accent rule. Keep the question, reference answer, exact citation and retry date together. The side ledger separates questions due now from later retries. The timer, verification and exam tools remain accessible through their own controls.

Direction leads with the next portfolio deliverable and places career evidence beside it. The master’s pathway labels target intakes separately from the application deadline register and programme research. Turning a goal or evidence requirement into a task opens a draft for review.

## Exam date confidence

The existing date rows in `life/exams.md` still inform normal topic ranking. A full date by itself is not a booked sitting. To opt in to last-three-days exam focus, record an explicitly dated written exam and its status:

```text
- 2030-03-12 | algorithms | written-exam | 2 | booked
- 2030-05-30 | database | exam | 1 | target
```

A verified written on-demand exam you have deliberately scheduled can use `scheduled-on-demand`; an institution-confirmed written sitting can use `confirmed`. Use `target`, `planned`, or `window` for dates that are not sittings. Case and project rows never switch on exam focus. Older rows without a status remain visible and weighted but do not switch on exam mode. Month-only rows remain approximate whatever the status. The Cockpit and Telegram require available questions under the exact topic key before highlighting an exam-eve sprint.
