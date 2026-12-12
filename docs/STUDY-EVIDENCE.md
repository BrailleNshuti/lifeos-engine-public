# Source-backed study workflow

LifeOS separates fast question generation from truth. Forge may draft useful candidates, and blind readers may expose disagreements, but neither model agreement nor word overlap proves an answer. The local Study pipeline is the authority.

## Private source boundary

Keep licensed slides, books and exports in the private LifeOS home or another private folder. Never add them to this public engine repository. The dependency-free engine reads UTF-8 Markdown and text; make your own notes from a binary source and include useful page or slide locators in those notes.

## Course setup

1. Import an author-written note with `lifeos study import FILE --subject SUBJECT`.
2. Put the source path in a versioned curriculum under `learning/curricula/`. Steps may name outcomes, prerequisites and explicit concept ids. Without explicit concepts, level 2-4 source headings become stable concept ids.
3. Run `lifeos study refresh --curriculum ID` to create grounded draft questions.
4. Compare every draft with its cited span and mark it verified only when both prompt and answer are correct.
5. Run `lifeos study audit`. Repair the reported items for the course you intend to practice. Printable mocks and the Cockpit queue exclude affected questions.

## What the audit proves

- The source still has the same SHA-256 hash used to create the bank.
- Each citation points to valid lines in that exact source.
- The stored answer occurs in the cited span.
- Curriculum concepts show how many have at least one verified question.

It does not prove that the original lecturer material is correct, that concept headings are complete, or that a learner can apply the idea. Human verification, closed-book attempts, case questions and timed mocks remain necessary.

## Durable trust ladder

`draft → grounded → verified → trusted`

- **Draft:** generated but not evidence checked.
- **Grounded:** exact source hash and citation exist.
- **Verified:** a human checked the prompt, answer and cited span.
- **Trusted:** verified material with clean practice history.

Changing a source invalidates the old bank. Refresh creates a bank for the current source version. Verify its questions before using them. The old bank remains available for audit history.

If a curriculum source is unavailable, the Cockpit shows the affected step as blocked. Refresh skips that step and reports it under `missing_sources`. Explicitly listed concepts remain in the coverage totals.
