# LifeOS Engine: instructions for coding agents
- Python 3.10+, standard library only. No new dependency without a written reason in the pull request.
- Tests first for every behaviour change. Before you finish: `pytest -q` and `lifeos guard $(git ls-files)`.
- This repo is public: no personal data, ever. Everything in examples/ is made up.
- One module per command; keep functions short; update README.md when a command changes.
- Work on a branch; the owner merges. Short answers; diffs, not whole files.
- Reviews: bugs, missing tests, privacy leaks and security problems first. Summarise changes in five lines.
- Preserve accurate provenance: this is an owner-maintained project developed with coding-assistant support. Use the actual authorized commit identity, retain genuine credit, and describe substantive assistance accurately in pull requests. Never impersonate the owner or publish private identifiers or secrets in metadata.
- Taking over from another model: read `docs/HANDOFF.md` first. It holds the workflow, the traps, the backlog and the log rules.
