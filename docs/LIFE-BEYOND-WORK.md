# Life Beyond Work — local synthetic MVP

One opt-in weekly space in the existing **Life** tab. Choose a small solo, friend or optional shared activity; choose time, capacity and a maximum EUR budget. Micro is free and at most 30 minutes. Draft, plan, done and skip/rest are choices, not scores. No streak, backlog, automated booking or outreach. Structured reflection stays private. One week starts Monday in Europe/Berlin; offset-aware times required. No stored history analytics.

Event cards are manually curated from public HTTPS listings, up to three. Record the actual time you checked the source, explicit date/price/availability, and venue. The code **does not independently verify sources or scrape them**. Stale after 24 hours, cancelled/sold out/expired/unknown price/availability or minimum price is not recommended as an exact affordable booking. Linking a planned reviewed event requires same start timestamp and exact/free price within your budget; a stale/missing link is a warning, not automatic replacement. Low-energy walk, free activity and rest are ideas, not scheduled listings.

## Private boundary and local only

A live Cockpit `/api/beyond` guarded endpoint and the optional `/beyond` Telegram command use the same domain functions in a *single authoritative standalone private home*. The chamber does not embed plan/reflection/card data in static HTML export or shared `/api/state`. Storage is `.lifeos-private/beyond-work.json` under that home; use a trusted owner-controlled filesystem and backups. Never track, publish, share or send that file to any model. The chamber refuses writes when the home is inside a Git checkout to avoid cross-branch last-write-wins or accidentally tracking private plans. **Current Git-backed data home/Telegram workflow is not migrated or deployed.** There is no cross-device convergence guarantee. Its explicit sync boundary must be resolved separately before live use.

Opt-in defaults off. Commands are user initiated; no scheduled reminders or snooze scheduler, event fetching, private relationship messaging, invite, booking, analysis of another person's behavior, or outgoing model calls. Telegram responses and buttons carry only generic status, week/revision/action tokens, and no title/location/reflection. Existing owner-chat trust and deduplication are retained in Worker/poll adapters. Do not send live bot messages during local verification.

## Synthetic local verification

Run `python -m pytest -q tests/test_beyond_work.py tests/test_life_tab.py tests/test_cockpit_secure_1.py tests/test_telegram_bridge.py tests/test_applications.py tests/test_study_telegram_cards.py tests/test_study_telegram_flow.py` and `node integrations/telegram-worker.test.mjs` in the engine checkout. All data is invented and HTTP tests are loopback-only. A saved static export shows only the generic panel and live-mode requirement. No live data, bot token, dependency deployment or real event sourcing is required.

Release review should validate a deliberate private-home configuration, true owner access, backup/recovery, safe synchronization if required, and separate opt-in notification cadence. Code-only synthetic tests are not proof of those deployment properties.

## Hardened local authority and sync protocol (candidate, not deployed)

Manual plan text now uses generic activity/place categories only. Linked event titles/venues are copied from bounded manually entered public listing fields; those fields are owner-controlled and could still contain sensitive text if mis-entered. Do not enter other people's names or details. Public listing URL must be a canonical HTTPS path on the narrow trusted hostname allowlist, without query, fragment, credentials, numeric aliases, port, or encoding ambiguity; no URL is fetched. Exact occurrence identity is deterministic from normalized title, venue, instant, and source URL. Previous week records are retained on the private disk until an explicit new-week save or Delete; the UI warns. No retention guarantee for backups. Tailnet Beyond access requires configured verified owner; local localhost is trusted-only, not a second-user sandbox.

For an existing Git-backed local Cockpit, the operator may later configure `LIFEOS_BEYOND_HOME` to an existing absolute, owner-controlled non-Git directory with an explicit `.lifeos-beyond-authority` marker. No directory is silently created or fallback to Git used. Do not set that variable in the cloud workflow. Git-backed Telegram commands presently return generic no-action prompt, until separately approved and tested synchronization transport is installed. No real deployment/configuration occurred.

`lifeos/beyondsync.py` is a synthetic-tested protocol core only. It requires a verified-private transport, exact generic projection fields (week/revision/generation/allowed choices/opaque binding), CAS projection+journal append, stable op IDs, owner-positive private ingress, append-prefix continuity, local revision CAS, separately locked cursor and acknowledgment, no last-write-wins. Any real transport must provide atomic projection version + journal CAS and durable acknowledgement contract, private branch permissions, fetch-only local read, protected local authority, and explicit generation reset. The current GitHub workflow/Worker do not invoke this module. The separate private Git transport candidate is described below; no credentials, scheduler, branch publication, or source migration supplied. Generic projection/intent history can remain in private Git history after an eventual implementation, so retention and reset must be explicitly approved. If no end-to-end live transport is verified, keep remote actions disabled.
## Private transport candidate — explicit deployment still required

`lifeos/beyondtransport.py` implements one exact dedicated `telegram-beyond` branch with a *single* generic `beyond-sync.json` document containing projection, immutable intents, acknowledgment prefix and acknowledgments. It checks private repository ID/full name/owner before operations, reads exact HEAD commit/tree/blob, validates the one-file tree, and creates a new commit with exact parent and neutral AI-assisted metadata before non-force explicit ref update. It verifies remote HEAD and exact document after the update before claiming durability. Concurrent normal writes fail rather than rebase stale payloads. **Branch protection must forbid force rewrites**; GitHub fast-forward ref updates are not an atomic expected-old CAS against a concurrent authorized force-rewind. No branch bootstrap/configuration performed. The explicit local CLI needs `--home`, exact `--repo`, `--repo-id`, `--action publish|reconcile`, and `--confirm-private-transport`; do not invoke against any real repository without separate owner approval. It uses existing gh authorization only, no new token.

Protocol hardening: compare exact locally authorized projection (including generation/revision/allowed actions/binding) under same local store lock; only conclusive `SyncConflict` consumes a rejected row. Storage/unexpected errors leave cursor untouched. Applied acknowledgments require durable generic local receipt, exact journal row order, generation and monotonic authority revision, and fail closed on rollback/cursor alteration; receipt survives a week rollover. Generic receipts are bounded and retained locally separately from deleted private plan details, and private Git history may retain old generic metadata. Explicit retention/reset and single-authority backups are deployment requirements.

`lifeos/tgbeyond.handle_remote` is an explicit callable which takes already verified private owner authorization and the transport. It offers opaque binding/status-only buttons and never says 'saved' before local acknowledgment. The current Worker/dispatch still does not wire trusted sender provenance into this function, and its Git-backed cloud path remains generic no-action. **Do not just enable callbacks from arbitrary workflow dispatch text.** A separate owner-approved private workflow/branch setup, trusted ingress wiring, local fetch/reconcile schedule, actual cross-device failure/rollback tests, monitoring and rollback are required. No live cloud or local service restarted during this candidate.

Test `tests/test_beyondtransport.py` uses a real temporary bare Git object store behind an injected fake API; no actual GitHub network or credentials. `tests/test_beyondsync.py` adds independent rollback/unavailable/forged-ack/self-consistent-unpublished-binding counterexamples. No personal data in synthetic fixtures.
## Attested Worker wiring candidate

With explicit `BEYOND_SYNC_ENABLED=true` and exact numeric `BEYOND_SYNC_REPO_ID`, Worker validates positive private owner sender and verified exact private repo metadata before emitting dedicated `telegram-beyond` event carrying only version/audience/generic command/update_id/issued_at/HMAC proof; no raw sender IDs or private fields. HMAC uses a separate dedicated signing secret (minimum 32 bytes), domain separated and audience-bound; never reuse Telegram inbound webhook secret. Configure securely in Worker and approved private workflow only. `lifeos.beyondbridge` verifies event/repo environment and signature+TTL before constructing any real clients; no arbitrary dispatch text can opt in. Current private workflow does not invoke it. No actual token/secret value, branch, workflow, Worker deployment or service config touched. Explicit owner-approved private workflow/branch protection/local authority and real synthetic roundtrip required. Disabled default retains generic no-action prompt, no automatic reminders or invites.
When enabling this opt-in route, explicitly configure a distinct inbound Telegram webhook token, 32-256 ASCII letters/digits/underscore/hyphen, and separate random signing secret of at least 32 bytes. Missing or malformed inbound configuration fails closed; absent/short or reused signing secret cannot dispatch Beyond commands. Keep opt-in disabled until both are securely provisioned and verified. This is not a request to expose secret values. Existing disabled routes are unchanged.


## Berlin timezone prerequisite

The chamber requires real Europe/Berlin IANA timezone rules. Windows installation declares the CPython-maintained `tzdata` data package; system IANA timezone data is normally used elsewhere. Do not substitute machine-local time or a fixed UTC offset. Missing timezone data makes the chamber read-only/unavailable and prevents mutation. Offline Windows operators need the official wheel available locally.

## Adventures calendar (single private home)

Life has three distinct views: Overview, Discover, and Adventures. Adventures
opens with weekend buttons, activity cards and optional category filters.
One click picks a plan; another card replaces an uncommitted pick. Hide/Undo,
Remove and Done are available without completing a form. Existing confirmed
and historical choices are retained. The €50 monthly ticket target is
advisory; known planned admission cannot exceed €60. Unknown admission is
not free and must be checked before purchasing; the owner can edit the
ticket amount. Travel, meals and other purchases are outside this ticket-only
view. Actual admission is recorded honestly, including past amounts.
A pick is personal intent, not a reservation, invitation or purchase.

The separately provisioned private authority may contain
`.lifeos-private/adventures-guide.json` with curated weekends, listing
source URLs and explicit cost estimates. The guide is read only by this
feature; it is not embedded in static exports or persisted in the browser.
The separate `adventures-state.json` is created only on an explicit
successful action. Existing Beyond quests are not migrated or rewritten.
The guide and private state must live in the approved non-Git authority
with existing owner-only protection. If unavailable, the UI shows an
unavailable state instead of inventing activities or claiming a save.

Reads and typed writes use the existing private Cockpit authorization and
guarded API. Each successful write compares the exact guide-and-state
version, uses the single-home store lock, writes atomically, and returns
the authoritative saved view. A conflicting or interrupted write requires
refresh and review rather than silently merging. Draft cost edits only
live in page memory; leaving the chamber clears unsaved edits. Source
checks and listing availability are never assumed. The calendar is separate
from the future birthday-trip budget and from the existing weekly quest.
