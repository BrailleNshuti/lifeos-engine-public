# Home care and exercise guide

Two optional version-1 JSON files in the private home extend the Life tab:
- `life/home-care.json`: daily and weekly arrays of stable ASCII ID and
  short name, plus optional short-text ideas. Daily max 8, weekly max 12.
  IDs are unique across both lists. The browser stores only the most
  recently opened local period (daily or Monday-based week), never a
  completed diary. Tap a checked box to undo, or pause and restore the
  whole guide. Optional tasks have no tracking.
- `life/fitness-exercises.json`: seven day objects (Mon through Sun),
  each with a short title and zero to ten short text steps. This guide
  only appears when the main fitness plan is enabled. No exercise is
  prescribed by the public engine. A chosen rest day or early finish
  hides the guide; easy displays a gentle optional alternative; the
  planned choice permits reversible checkboxes in tab memory only.

The existing Kitchen and Fitness files are not changed. Neither extension
creates schedules, appointments, purchases, performance targets,
medical records or Telegram reminders. Config must stay local, private,
owner/system-only, and Git-excluded. Invalid documents fail closed.
