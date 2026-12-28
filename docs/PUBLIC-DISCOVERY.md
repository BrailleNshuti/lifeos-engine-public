# Local public discovery guide

The guide is an optional **public-only, read-only** extension under Life → Discover.
Life opens on Overview by default; the original routines, meals, groceries and evidence controls remain there.
Discover form drafts stay in the open form only, not shared browser draft storage. Leaving Discover clears its
view state and abandons an unfinished pre-save recheck (already dispatched explicit saves may still complete). It does not search the web itself.
A separately authorized curator (human or scheduled assistant) may verify public organizer listings and update a local feed.
The browser's Refresh ideas button reloads the feed. No appointments, reservations, outreach, personal data or automatic purchase.

## Configuration (off by default)
After owner approval, create a dedicated local directory outside any Git checkout, private authority or shared export. Restrict its
write access to the owner/authorized scheduled curator. Write the exact marker file ".lifeos-public-discovery" with ASCII bytes
"public-discovery-v1" followed by one LF. Set LIFEOS_DISCOVERY_FEED_DIR to that directory's absolute canonical path in the
Cockpit launcher environment. Do not put keys, logs, plans, contact information or other private files there.
The runtime reads only "public-discovery.json". Missing/invalid content displays a graceful empty/unavailable guide, without
changing your saved picks. Unset the variable and restart the Cockpit to turn the guide off. No need to delete the feed.

## Writer schema (version 1)
The JSON must be UTF-8, max 64,000 bytes, no duplicate JSON keys, exact top-level keys:

```json
{
  "schema": 1,
  "generated_at": "2027-01-04T10:00:00+00:00",
  "items": [
    {
      "title": "Fictional ceramics workshop",
      "venue": "Imaginary art studio",
      "hook": "Try a little colour",
      "timing": "fixed",
      "windows": [{
        "starts_at": "2027-01-09T14:00:00+01:00",
        "ends_at": "2027-01-09T15:00:00+01:00"
      }],
      "price_kind": "fixed",
      "price_minor": 1200,
      "availability": "listed",
      "checked_at": "2027-01-04T09:30:00+00:00",
      "source_url": "https://www.bonn.de/demo",
      "caveat": "Fictional demonstration only. Check availability."
    }
  ]
}
```

All examples above are fictional. At most 12 rows, max 14 sorted nonoverlapping windows per row (one for a fixed event,
1 day maximum per window), aware ISO timestamps, actual verified check time no later than generated_at and current time.
Use timing "opening_window" for flexible visits and enumerate only independently verified dates/times. Do not conflate an
opening time with a bookable event. Use EUR cents: free=0, fixed/from positive, unknown=null. Availability one of listed,
unknown, cancelled, sold_out. Listed means organizer published the listing, not verified seat availability.
Plain text title/venue up to100, hook160, caveat320 characters; no markup, private data, tracking parameters or free-text user
records. URL must be canonical HTTPS without parameters, fragment or credentials on an exact reviewed public origin (Bonn,
Cologne city, Kunstmuseum Bonn, board-game venue). Additional domains require source validation and code review.
Generated revision is SHA256 of exact file bytes; check freshness max24h and do not invent missing price/date/access.
Unverified contradictory time windows must not be presented as confirmed; use caveat or omit until rechecked. Past fixed
events disappear when started; expired opening windows disappear after closing. Stale/unknown/cancelled/sold-out rows remain
explore-only, no automatic booking. Current week, fresh fixed known-price city-host events only may be explicitly saved
to the existing three-pick authority; planning is a separate owner action, never an automatic replacement.

## Explicit local refresh
1. Recheck organizer sources, select fresh public-only suggestions across date windows, prices and activity types. Save
the exact version-1 JSON as a separate review payload, not in the live directory or public repository.
2. Run from the reviewed engine checkout (so the validator is the exact current version), with its Python executable:

```text
python -m scripts.update_public_discovery --directory <approved-local-dir> --payload <reviewed-json> --expect <old-SHA256-or-absent>
```

The writer revalidates the directory marker, whole file, UTF-8/size, exact schema, freshness, trusted origin, strict revision,
and monotonic curation timestamp; cooperative exclusive lock, same-directory temporary file, fsync, atomic replace, and
readback revision. It never writes the private authority or talks to the network. All curators must use this lock; external
manual writers are out of scope. Preserve the previous file separately if needed for recovery, only public facts. If
revision conflict or lock held, stop and inspect before a fresh retry; do not force-delete another writer's lock.
3. Read back the exact resulting digest and verify the live guide loaded the same revision through its existing owner
authorized UI. Note missing/invalid feed or laptop unavailable without claiming refreshed. Update at least daily while
wanted, where fresh public sources exist. If nothing is verified, use an empty items array with actual curation time.
Any status change should replace the old facts; no stale item becomes eligible simply because the guide was republished.

## Conflicting listings and recovery

A newer matching public listing can show changed price, time or availability. The live guide overlays a recheck-only
warning on the saved pick and linked tentative plan. It never silently edits a plan or saved pick. A different same-day
time for the same listing is uncertain (possibly another session); recheck the organizer before choosing a current card.
Current-week planning through the live Cockpit rejects a matching saved pick with a newer conflicting listing.
Curators should retain known corrections or cancellations in the public feed through the relevant occurrence date,
so a refresh does not erase the warning prematurely. If feed evidence is removed or unavailable, automatic conflict
detection cannot establish the latest source; recheck manually.
If no matching feed exists, keep existing manual verification behavior: always check source, registration and availability.
Fixed duration is shown only when supported by a matching checked listing; otherwise the quick plan is a proposed
one-hour allocation, not an event duration. For a known longer event, choose duration manually or browse the source.

If the current file is malformed, the writer safely refuses rather than overwriting unknown bytes. For owner-approved
recovery only: stop all feed writers, record the exact existing file SHA256, move that single public feed file to a
separate owner-approved quarantine copy, verify the preserved bytes and that the feed filename is absent, revalidate the
fresh reviewed payload, then use --expect absent. Never automatically delete a stale lock, overwrite a malformed
predecessor, or touch the private authority. The guide stays unavailable while recovery is pending.
