# Backup and restore recovery

## Local backup

Use `lifeos --home <home> backup --out <private-folder>`. The output must
be outside the LifeOS home. A successful command publishes a dated directory
only after the copied content matches the original hash inventory and the
copied run ledger passes its consistency check. It never replaces a completed
backup from a cooperating invocation. Check it with `lifeos backup --check <dated-directory>`.

The Python live-home API `verify.verify_chain(home)` always takes the store lock.
For a completed immutable backup, use `backup.check(folder, anchor=...)` instead;
it verifies the backup without creating or changing any lock files in it. The legacy
live verifier explicitly refuses a manifest-bearing path instead of modifying a
backup or guessing whether an ambiguous path is a live home.

Backups include regular files below `logs/`, not operational lock files, the
pending journal or recovery marker. Empty inventories and ambiguous paths are
refused. These hashes detect differences from the manifest, not authenticity.
Use storage that you control; a malicious owner of the backup can replace the
files and the manifest together. Links/junctions are refused on inspected
paths. This is not a defense against every adversarial filesystem race.

A backup is constructed in a unique sibling `.backup-incomplete-*` directory
(0700 from creation on POSIX). Independent invocations use a stable publication
lock outside the output directory. Failed ordinary copies clean only their
own staging directory. A killed process may leave incomplete private staging,
which is not a completed backup. On Windows the target directory's inherited
ACL controls privacy; choose a protected local parent and verify its ACL
before using personal data. POSIX permissions do not prove Windows ACL privacy.

## Restore (quiesce first)

Stop **all** LifeOS Cockpit/MCP servers, hourly jobs, delegates and other LifeOS
commands that are using the destination home. Ensure independently made
copies exist. Use the same version of the LifeOS engine for all clients; older
clients do not implement the activity lease and recovery-marker checks.

`lifeos --home <home> backup --restore <dated-directory>`

Restore holds the persistent live store lock and refuses active command and
provider leases. It also refuses a pending store journal; ordinary recovery
must finish that transaction first. It copies a checked backup into a unique
private directory inside the home and validates the staged bytes against the
same manifest. It copies the current data-file inventory to
`logs.before-restore-<timestamp>` and verifies those hashes before
publication. A retained manifest at `.restore-retained-manifest-<timestamp>.json`
records the old inventory; it does not assert that a previously damaged run
ledger was valid. The old ledger is not rewritten or merged into the new one.

Only after both copies are complete does restore atomically write and flush
`logs/.restore-pending.json`. Then it replaces/deletes managed files in place;
it never renames `logs/` or replaces store/run lock files. It checks the complete
live file inventory and the run-ledger head against the staged generation
before removing the marker. On Windows, ordinary read-only attributes on data files
being removed or replaced are cleared only after retained data and its manifest
have been verified and the recovery marker is durable. This does not bypass ACLs.
Saved external anchors can cease to match after
an intentional historical restore; this is expected, not a proof of
tamper-proof auditing.

## If interrupted

Do not delete the marker, lock files, retained generation, or staging directory.
A pending marker blocks the normal LifeOS CLI and store/verify entry points;
it cannot be interpreted as a valid empty ledger. A process may have failed
before or after replacing some files.

`lifeos --home <home> backup --recover`

This validates the marker schema and exact staged manifest and content, as well as
the retained generation file inventory and retained manifest if one was recorded,
then repeats publication and verifies the entire live generation. If recovery is
interrupted, repeat it; the marker and verified source are retained until
completion. If recovery reports missing or corrupt staging, preserve all
artifacts and seek help rather than guessing which files to move. A second
recovery after success reports that no recovery is pending and makes no
generation changes.

These guarantees concern cooperating modern CLI/service clients and store
APIs that take the store lock. They do not cover direct editing, non-cooperating
scripts/older versions, arbitrary raw file reads, cloud-sync interference,
filesystem corruption or hostile storage. Do not share the home via writable
sync while restoring. Process interruption tests are not proof of durability
under hardware or power loss, especially on Windows (directory flush is
unavailable there).

The retained generations, manifests, staging residue and operational lease
files are private; keep them out of source control and any synchronization or
public exports.
