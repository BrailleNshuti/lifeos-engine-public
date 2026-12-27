# Release checklist

Run top to bottom. Do not skip a step; tick it with a date.

## Before tagging
- [ ] `git status` clean, on `main`, up to date with origin.
- [ ] `pytest -q` passes; `lifeos guard $(git ls-files)` passes.
- [ ] Version equal in `pyproject.toml` and `lifeos/__init__.py`; top `CHANGELOG.md` entry matches.
- [ ] README commands table and roadmap match the code.
- [ ] Review author/committer identities and public contact addresses; keep private identifiers and secrets out of new metadata without removing genuine credit.

## First public release only
- [ ] Record the dated first-public-release history verification (tip tree unchanged); author metadata is not proof of sole implementation. Preserve that historical record.
- [ ] Pushed to a NEW repository; the old repository stays private.
- [ ] Settings: private vulnerability reporting on; Dependabot alerts on; secret scanning on.
- [ ] Repository is made public only after the steps above.

## Tag
- [ ] `git tag -a vX.Y.Z -m "vX.Y.Z"` on the merged `main` commit and push the tag.
- [ ] Create the GitHub release from the tag; paste the CHANGELOG entry.
