# Optional private fitness
The Life tab keeps its legacy training display when no private fitness
configuration exists. An optional `life/fitness.json` in the private home
replaces that display with the flexible routine card. No tracked private
training file is rewritten.

Version 1 accepts a `week` list of seven short strings (Monday through
Sunday), a `routine` list of one to twelve time/description pairs ordered
by local HH:MM, and an optional `event_date` (ISO date). The event is
informational; there is no countdown, distance selection, or automatic
training progression. Invalid files show a notice.

Easy, As planned and Rest have equal prominence with no selection by
default. Enough for today and Undo are available. Choices are temporary
tab memory and reset on a new local day or a page reload. No scores,
history, calorie or weight metrics, automatic makeup, or network writes.
There are no new reminder rules or prompt registrations in this release.

Keep actual config private, owner/system access only, and Git-excluded.
Remove the optional file with owner authorization to restore legacy view.
