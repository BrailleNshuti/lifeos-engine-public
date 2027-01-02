# Cockpit design

Today presents at most one useful action and then factual dated commitments, followed by capture and optional tools. The same candidate selector chooses active work, recorded hard dates, confirmed assessment practice, a pinned work card, a fitting commitment, or due recall; there may be no suggestion. An open exam, mock, quiz, drill or study mission returns to the same work, rather than starting fresh practice. A booked written assessment on its date takes precedence over ordinary dated tasks and opens the recorded date, not a new test. Confirmed sittings are shown independently of the weighted practice radar. Switching or parking suggestions affects only the current tab and date, not underlying records. Undo is available. Gentle day is an explicit choice, never inferred from a health log. A different source and device date is labelled rather than used to recommend dated work. Weekly Review still presents outcomes, proof and the next decision together.

The main card and dates use their document order on phones and desktop. Other tools and practice calculations are optional, not default competing recommendations. Verify changed routes on desktop and phone width, with keyboard focus, a failed request and long user text. Retain the Find, Capture, study, project, career and Life routes without new records or scoring.

Learn uses a neutral writing surface with a narrow accent rule. Keep the question, reference answer, exact citation and retry date together. The side ledger separates questions due now from later retries. The timer, verification and exam tools remain accessible through their own controls.

Direction leads with the next portfolio deliverable and places career evidence beside it. The master’s pathway labels target intakes separately from the application deadline register and programme research. Turning a goal or evidence requirement into a task opens a draft for review.

## Exam date confidence

The existing date rows in `life/exams.md` still inform normal topic ranking. A full date by itself is not a booked sitting. To opt in to last-three-days exam focus, record an explicitly dated written exam and its status:

```text
- 2030-03-12 | algorithms | written-exam | 2 | booked
- 2030-05-30 | database | exam | 1 | target
```

A verified written on-demand exam you have deliberately scheduled can use `scheduled-on-demand`; an institution-confirmed written sitting can use `confirmed`. Use `target`, `planned`, or `window` for dates that are not sittings. Case and project rows never switch on exam focus. Older rows without a status remain visible and weighted but do not switch on exam mode. Month-only rows remain approximate whatever the status. The Cockpit and Telegram require available questions under the exact topic key before highlighting an exam-eve sprint.

Life overview and Today share one device-local day descriptor. In a normal day, the Saturday refill or optional Sunday prep
may lead after close recorded dates and before less urgent work; no new fitness target or completion record is inferred.
Saturday marks use the existing refill cycle. Settled means checked only on this device (temporary if browser storage is
unavailable); Sunday skip hides the lead for the existing session scope. A selected preview is an absolute date and remains
read-only across midnight until Today is explicitly selected, even if a guide becomes unavailable. Preview does not read
actual-day choices or write storage. Old rendered choice controls refuse after a day rollover, including detached controls.
A stale preview link also keeps its original preview intent when its target becomes the actual date.
A mismatched server date is labelled; no dated Life write starts from that stale view. The existing guides, price estimates
and equipment references remain intact. Missing or invalid plans do not count as integrated and are not called ready.
A partial modern configuration keeps usable equipment links and does not surface legacy nutrition totals just because another guide is unavailable.

## Save scope in the Cockpit

A browser draft is not a recorded task, grade, or sent reply. The draft stays in
the current tab's session storage when available; the explicit Reply save is on
this device. If storage is unavailable or full, keep the visible draft in memory
and say it is temporary; reload may lose it or reveal an older saved copy.
Kitchen, Home and legacy grocery marks are device-local (temporary on storage
failure), while Fitness and exercise choices are tab-only. No new synchronization
or new completion evidence is created.

Authoritative saves require a live nonce. Confirmed server rejection is not
saved; a timeout, invalid response or interrupted acknowledgment is unconfirmed,
so check the record before retrying. Only the exact submitted field/draft key
and unchanged value are cleared after its confirmed acknowledgment. Unrelated or
edited drafts remain. Study/job evidence and Telegram receipt meanings are
unchanged. A Study feedback response with no recorded attempt is labelled
feedback received, not recorded. A static saved page never posts authoritative
writes.

Repeated taps on the same pending form or attempt are suppressed in the tab;
this is not durable exactly-once delivery. Exam and drill drafts bind to their
specific session/generation and question. Ambiguous old unscoped drafts are not
restored as answers for a new question. A malformed receipt or a failed draft
cleanup is explicitly unconfirmed; older draft text may remain after reload.
