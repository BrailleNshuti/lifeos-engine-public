# One deliverable, one review

Use the local MCP tool `lifeos_job_contract` to shape a handoff for an existing
LifeOS task. The first call sets one artifact path, explicit context references
and observable acceptance criteria:

```json
{
  "contract": {
    "task": "T-demo",
    "spec": "Show what a second load does with the same two orders.",
    "writer": "builder",
    "context": ["tests/fixtures/orders.csv"],
    "output": "tests/test_orders.py",
    "acceptance": ["Loading the same two orders twice leaves exactly two rows."]
  }
}
```

Give the reviewer the specification and redacted artifact, not the writer's
argument. Call the tool again with the same contract and a `review` object:
`contract_sha256` from the first response, a different `reviewer` label, and
`rows`. Each row includes the one-based `criterion`, `outcome` (pass, fail,
or untested), `kind` (test, counterexample, or limitation), and concrete
`evidence`. An untested criterion keeps the review incomplete. A reported
failure needs a test or counterexample. Editing the spec requires a new review.

The tool returns the packet without reading or writing files, running commands,
or calling providers. Paths are references, not grants; the owner still
controls what gets shared. Reviewer labels are not authenticated identities and
the tool does not verify claims or mark a task done. Record the owner's decision
after checking the evidence with the existing task result tool.
