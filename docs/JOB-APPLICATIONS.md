# Job applications ledger

A read-only job application history is available in Cockpit: Direction > Applications. The existing deadline register in
`life/applications.md` remains separate. Only a submitted event with verified evidence makes a position count as a verified submission (dispatch or receipt, not necessarily employer acknowledgment).
The engine does not submit applications, send follow-ups, email employers, or infer a receipt from an approved draft.

## Private canonical source

`logs/job-applications.jsonl` lives **only** on the private data repository's `telegram-logs` branch. Do not copy it to main,
the public engine, examples, or exported/public HTML. It contains one JSON object per event. The Telegram job checks out
this branch; the Cockpit reads an already-fetched `refs/remotes/origin/telegram-logs` revision locally, not the network.
A local log can be preferred only when it is an exact continuation. Divergent logs fail closed; missing, unavailable,
and empty are distinct. The fetched revision is shown in Cockpit; fetch the remote log using the existing private sync,
then refresh/reload the live Cockpit if necessary. Its data version already includes the fetched log revision.

## Event format (synthetic examples)

```jsonl
{"event_id":"event-01","application_id":"job-01","kind":"pending","at":"2027-01-04T06:10:00+01:00","company":"Example Studio","role":"Data intern"}
{"event_id":"event-02","application_id":"job-01","kind":"submitted","at":"2027-01-04T06:15:00+01:00","evidence":"receipt:example"}
{"event_id":"event-03","application_id":"job-01","kind":"feedback","at":"2027-01-05T07:00:00+01:00","evidence":"reply:example","stage":"screening","note":"Screening requested"}
{"event_id":"event-04","application_id":"job-01","kind":"interview","at":"2027-01-05T08:00:00+01:00","evidence":"calendar:example","when":"2027-01-08T11:00:00+01:00"}
{"event_id":"event-05","application_id":"job-01","kind":"followup","at":"2027-01-05T09:00:00+01:00","when":"2027-01-09T10:00:00+01:00"}
```

- `application_id` stays stable for the particular role/application. `event_id` is unique and stable across retries.
- `at` is the event's **recorded** Berlin time with its correct explicit offset (+01:00 winter, +02:00 summer); never
  backdate a newly recorded event into an already delivered window. `when` is the actual scheduled Berlin time.
- First event requires a company and role. Record `pending` until submission confirmation is independently observed.
- `submitted`, `feedback`, `interview`, `interview_cancelled`, `followup_sent`, `offer`, `rejected`, `withdrawn` require
  evidence. Evidence is an opaque reference to privately stored proof, or a scrubbed HTTPS URL without userinfo, query or
  fragment. For verified email dispatch use `gmail:opaque-reference` (or `gmail-sent:opaque-reference`) to distinguish a sent record from employer acknowledgment.
  Never include contact details, receipt bodies, IDs issued by authorities, credentials or sensitive links.
- On a submitted event only, optional `occurred_at` and `occurred_at_source` must be supplied together. The former is a verified Berlin timestamp no later than recorded `at`; the latter is one of `dispatch`, `portal`, or `receipt` (receipt time is not necessarily exact application time). The operator must verify the time against the cited evidence. These fields affect Cockpit calendar goals only; previously recorded events lacking them use recorded time as a labelled proxy. Recording order and Telegram digest windows/legacy goals still use `at`; do not backdate reconciliation into an already delivered window.
- Use optional `"stage":"screening"` on an evidenced `feedback` event only for an employer's substantive screening request, not routine acknowledgment. Cockpit marks screening and interviews green; rejection red; offers gold (not proof of a signed contract); ordinary receipts and waiting neutral. Legacy explicit screening notes still work.
- `interview` and `followup` require `when`; a newer interview schedule replaces the previous schedule, cancellation
  removes it, `followup_sent` clears its follow-up date. Offer, rejection and withdrawal are terminal and clear action dates.
- Repeated identical event IDs are idempotent. Conflicting IDs and invalid rows are excluded and flagged; review them
  rather than silently editing history. Never use a new event ID to represent the same receipt twice.
- The Cockpit counts unique evidenced submissions in the current Berlin day and Monday–Sunday week. Record a known
  failed delivery as `pending` with a stable `bounce-` event ID; it excludes earlier dispatch until a new submission.
  This display-only goal calculation leaves Telegram digests unchanged. The Cockpit uses the Berlin timezone; on
  Windows without system timezone data, the host must use Berlin time.

## Writing safely

In a **separate private** checkout of the canonical branch, call `lifeos.applications.append_job_event(home, event)` from
Python. It validates and writes atomically with the store's `job-applications` lock; a repeat returns `False`, a successful
append returns `True`. It refuses the wrong Git branch. Commit only the private ledger on `telegram-logs` and push
normally, never force; refetch and replay the identical event ID if a simultaneous bot write wins the push race.
A private standalone home is supported for tests. Do not use the public engine checkout as the data home.

## Optional campaign goals

A private data home may contain `life/job-application-goals.json` with exactly
`{"start":"2027-02-03","end":"2027-02-14","daily_target":50}` (synthetic example).
Dates are inclusive Berlin calendar dates. Today counts verified submissions;
the campaign-week target is the daily target multiplied by campaign days in
that Monday-Sunday week, and excludes submissions before the campaign.
Before/after the campaign, or for invalid settings, counts show without a quota.
Absent settings retain the legacy display. Keep the same owner-approved
settings in both the Cockpit and Telegram data homes; never commit personal
settings to the public engine or modify the ledger to adjust a target.
Configured goal summaries use observed occurrence dates (legacy recorded
proxy); the Telegram event windows/actual delivery history remain recorded time.

## Summaries and delivery

The existing hourly Telegram run sends a separate job brief at 06:00 and 22:00 Berlin time, even on quiet study days,
when the private ledger is present. Fixed half-open windows: previous 22:00 through (excluding) 06:00 and 06:00 through
(excluding) 22:00. Delayed runs in the target hour keep the same cutoff. Counts distinguish confirmation from other records;
the first verified submission per application is counted in its window and all fitting company/role rows are listed first.
Later submission evidence is an update, not a second application. Other events and scheduled actions follow. The digest
keeps complete rows within a conservative Telegram length limit and states precisely how many new submissions, other
events and next actions are omitted, with a pointer to the full Cockpit history. Empty ledger reports zero, unavailable ledger never claims zero verified results. Same-hour repeats are
suppressed using the bot's durable brief event; an ambiguous network failure before recording its receipt can still repeat
an alert. There is no separate job submission or employer communication command.
