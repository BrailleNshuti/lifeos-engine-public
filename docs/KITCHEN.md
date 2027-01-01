# Optional private kitchen

The Life view uses the existing Markdown files unless the owner supplies
`life/kitchen.json` in the private data home. Do not copy real grocery data
or household notes into the public engine repository.

The version 1 document has `checked_on` (ISO date), `items` (up to 50),
`meals` and `steps` (short text lists), and `sources` (label and HTTPS URL).
Each item has an ASCII stable ID, group, name, pack label, and inclusive
`min_cents` / `max_cents` integer price range. The page sums the full-restock
estimate; this is a reference, not a budget ceiling or required purchase.
Invalid or unsupported configuration shows an unavailable notice rather
than displaying a partly accepted plan or stale meals.

The Saturday refill check is device-local, resets on Saturday, and stores
only item ID and one of three states. Tap a selected state to undo. The
Check at home filter is the set of items not yet reviewed this week.
This does not update inventory automatically, buy food, infer consumption
or sync state across devices. The Sunday prep card is a reference checklist.

## Weekly reminders

The existing private queue publisher recognizes an optional untracked
`weekly-reminders.json` in the home root. Example with fictional text:

```json
{
  "version": 1,
  "weekly": [
    {
      "date": "2030-01-05",
      "text": "Check the demo supplies",
      "not_before": "08:00",
      "repeat_weekly": true
    }
  ]
}
```

The date anchors the recurrence weekday and earliest occurrence. The
local publisher syncs only the message, anchor and time into the existing
private reminder branch. The bot uses its configured local timezone;
delivery is at the first successful tick at or after the stated time,
within normal daytime hours (06:00 through 21:59), not an exact-minute
guarantee. A missed weekly occurrence does not become an overdue message
the following day. The existing claim-before-send and four-a-day limit
apply. A dated reminder of exactly the same text on the same day shares
the delivery ID, avoiding duplicates.

Use only the existing private queue and bot. Upgrade the cloud delivery
code and local publisher before installing or synchronizing the weekly
schedule: older delivery code does not understand the time gate.
Verify the exact queue after sync. Remove the relevant schedule row and
sync again to stop a weekly reminder; `reminders-off` remains the global
off switch. No live token or bot test send is required to exercise the
mocked delivery tests.

Private files should have owner/system access and be excluded from Git
before creation. Do not enable or publish a schedule without the owner's
specific authorization.
