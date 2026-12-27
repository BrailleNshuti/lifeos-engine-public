# Life Beyond Work — local synthetic MVP

One opt-in weekly space in the existing **Life** tab. Choose a small solo, friend or optional shared activity; choose time, capacity and a maximum EUR budget. Micro is free and at most 30 minutes. Draft, plan, done and skip/rest are choices, not scores. No streak, backlog, automated booking or outreach. Structured reflection stays private. One week starts Monday in Europe/Berlin; offset-aware times required. No stored history analytics.

Event cards are manually curated from public HTTPS listings, up to three. Record the actual time you checked the source, explicit date/price/availability, and venue. The code **does not independently verify sources or scrape them**. Stale after 24 hours, cancelled/sold out/expired/unknown price/availability or minimum price is not recommended as an exact affordable booking. Linking a planned reviewed event requires same start timestamp and exact/free price within your budget; a stale/missing link is a warning, not automatic replacement. Low-energy walk, free activity and rest are ideas, not scheduled listings.

## Private boundary and local only

A live Cockpit `/api/beyond` guarded endpoint and the optional `/beyond` Telegram command use the same domain functions in a *single authoritative standalone private home*. The chamber does not embed plan/reflection/card data in static HTML export or shared `/api/state`. Storage is `.lifeos-private/beyond-work.json` under that home; use a trusted owner-controlled filesystem and backups. Never track, publish, share or send that file to any model. The chamber refuses writes when the home is inside a Git checkout to avoid cross-branch last-write-wins or accidentally tracking private plans. **Current Git-backed data home/Telegram workflow is not migrated or deployed.** There is no cross-device convergence guarantee. Its explicit sync boundary must be resolved separately before live use.

Opt-in defaults off. Commands are user initiated; no scheduled reminders or snooze scheduler, event fetching, private relationship messaging, invite, booking, analysis of another person's behavior, or outgoing model calls. Telegram responses and buttons carry only generic status, week/revision/action tokens, and no title/location/reflection. Existing owner-chat trust and deduplication are retained in Worker/poll adapters. Do not send live bot messages during local verification.

## Synthetic local verification

Run `python -m pytest -q tests/test_beyond_work.py tests/test_life_tab.py tests/test_cockpit_secure_1.py tests/test_telegram_bridge.py tests/test_applications.py tests/test_study_telegram_cards.py tests/test_study_telegram_flow.py` and `node integrations/telegram-worker.test.mjs` in the engine checkout. All data is invented and HTTP tests are loopback-only. A saved static export shows only the generic panel and live-mode requirement. No live data, bot token, dependency deployment or real event sourcing is required.

Release review should validate a deliberate private-home configuration, true owner access, backup/recovery, safe synchronization if required, and separate opt-in notification cadence. Code-only synthetic tests are not proof of those deployment properties.
