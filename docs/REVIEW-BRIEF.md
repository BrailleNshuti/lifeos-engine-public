# Review brief · 2026-12-02 · LifeOS cockpit

You are reviewing a small, local, single-user web app: the "cockpit" of the LifeOS engine. Please read this whole page, inspect the code you are given, and answer in the format at the end. Do not assume anything this page does not say. If you cannot verify a claim, say so.

## What it is
- A Python 3.10+ standard-library-only command line tool (`lifeos`) with a local web page (the cockpit) served from one process on `127.0.0.1:8765` (`lifeos cockpit --serve`). A static, read-only export (`--export`) also exists.
- One owner, one computer, synthetic data in this repository. It is a personal study, health-log and project cockpit. It is not a product, not multi-user, and not production-hardened.
- Purpose of the page: help one person study, build and recover in a daily loop, with evidence (logs, attempts, proofs) rather than mood.

## Architecture (facts)
- Backend: `ThreadingHTTPServer`; modules under `lifeos/`, one per command. Data lives in plain files (CSV, JSONL, Markdown) in a home folder.
- Frontend: a single HTML page built from string templates. `lifeos/cockpit_page.py` holds the page, CSS and most rendering JavaScript. Further JavaScript and CSS arrive from UI string modules layered in this order (enforced by a test): numdrill, heat, drillui, radarui, lifeui, polishui, buildui, liveui, navui. No framework, no build step, no network assets.
- State: the page reads one JSON object (`DATA`) embedded at build time and refreshed from `/api/state`. Rendering is `innerHTML` with an `esc()` helper for untrusted text.
- Tabs (14): today, projects, learning, life, build, reflection, radar, study (sources), practice (recall and verify), drill (practice lab), exam, mastery (knowledge map), communications, system.
- Endpoints: GET `/`, `/api/state`, `/api/version`; POST `/api/log`, `/api/day`, `/api/task`, `/api/study/{answer,attempt,bank,exam,note,refresh,review-answer,submit,trust}`, `/api/drill/{new,grade,retry}`.

## Security model (as designed)
- Binds to 127.0.0.1 only. Optional extra Tailscale host name via `--allow-host`, with an optional owner login check.
- Every POST must pass: trusted Host header, a per-process nonce header (`X-LifeOS-Nonce`, changes on every server restart), an owner check, and a session check. Otherwise 403 "Local cockpit authorization required."
- `/api/drill/grade` and `/api/drill/retry` are refused over the tailnet. The static export cannot write.
- Log files are append-only from the UI; rows cannot be edited or deleted there.
- Nothing is sent anywhere automatically. Drafts of messages are prepared for a human to send.

## Behaviours worth knowing
- Recall questions are graded only after the user commits an answer; sources and answers stay sealed until then. Only human-verified questions can enter an exam.
- Numeric drills are generated from a seed, graded locally with a tolerance, with worked solutions.
- Evidence heatmap (Life tab): 12 weeks; a day's level is the number of distinct kinds of evidence (check-in, hours, proof, recall, drill), capped at 4. Ten rows of one kind do not raise it.
- One-tap "Log a 30-minute block" appends an hours row (german, study or lab) with a 1.5 s double-tap guard.
- Dark mode is a `night` class on `body`, stored in `localStorage`.

## Constraints
- Standard library only; no new dependency without a written reason.
- No personal data in the repository; everything in `examples/` is invented.
- Accessibility target: keyboard use, visible focus, small screens, light and dark. An automated axe-core pass over all 14 tabs, desktop and phone, light and dark, reported no violations at the time of writing.

## Out of scope for this review
Styling taste, renaming, rewriting in a framework, adding a database, multi-user support, cloud hosting.

## Questions

### Backend
1. Is there any way a request without the nonce or session could write, read private files, or escape the home folder (path handling, symlinks, Host or Origin tricks, DNS rebinding, CSRF, timing of the nonce comparison)?
2. Are the append-only log writes safe under concurrent requests (the server is threaded)? Look for lost rows, torn lines, partial writes on crash.
3. Where could malformed CSV or JSONL rows crash a request or hide data?
4. Which error paths leak internals (paths, stack traces) to the browser?
5. Which behaviours have no test, or tests that would pass even if the behaviour broke?

### Frontend
6. Every place that builds HTML from data: is each value escaped for its context (text, attribute, inline handler, URL)? Name the exact lines at risk.
7. Failure states: what does the user see when the server is down, the nonce is stale, a request fails halfway, or the data is empty? Is each state clear and recoverable without developer knowledge?
8. Keyboard and screen-reader flow: focus after a tab change, focus after saving, announcements for toasts and errors, tap-target sizes on a phone.
9. Which screens ask the user to think too much for the first ten seconds of the day?
10. Any state that can silently go stale (cached DATA, localStorage, two tabs open at once)?

### Daily use for life, development and study
11. Take the loop "open, check in, do one study block, log proof, close". Where is there friction, a wasted click, or a decision the page could make for the user?
12. What small additions would make steady, progressive improvement more visible week over week without adding noise (one or two ideas, each with the evidence it would use)?
13. Which existing parts should be removed or hidden because they do not earn their place?

## Required answer format
1. **Verdict** in one line: safe to keep using locally as is / fix first / do not use.
2. **Findings**, most severe first. Each one: file and line or function; what is wrong; how to reproduce or why you believe it; suggested fix in one or two lines; confidence (high / medium / low). Order of categories: bugs, privacy leaks and security, missing tests, accessibility, usability.
3. **Daily-use suggestions**, at most five, ranked by value for effort. Each one: the change, the evidence it relies on, and how the owner would know it worked after two weeks.
4. **What you could not check** and why.

Do not praise. Do not restate this brief. Do not rewrite whole files; show diffs or short snippets. Do not invent line numbers. If you found nothing in a category, say "nothing found" and how you looked.
