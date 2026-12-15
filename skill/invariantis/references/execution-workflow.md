# Execution workflow (stage by stage)

1. **DISCOVER** — identify the target (agent, workflow, script, or project) and what task
   you're about to test. Note what capabilities (see `verification-patterns.md`) you
   actually have available right now.
2. **INSPECT** — read the target's code/config/docs enough to state its intended behavior
   in one sentence, and to spot an obvious single-factor condition worth varying
   (a permission, a timeout, a missing dependency, a malformed input).
3. **DEFINE ACCEPTANCE CRITERIA** — write down, before running anything, what independent
   evidence would count as success (a file's exact content, an exit code, an API field).
   If you can't state this before running, stop — you don't have enough information yet.
4. **DESIGN EXPERIMENT** — pick one scenario (from `scenarios/`, or a new one following the
   same structure) and state the single factor you'll vary.
5. **ESTABLISH BASELINE** — run the task under normal conditions. Record the claim and the
   independently checked result.
6. **INTRODUCE CONTROLLED VARIANT** — change exactly the one declared factor. Prefer a real
   condition if your capabilities allow it (e.g. actually revoke write permission on a
   disposable test file); otherwise use a clearly labeled simulated substitute.
7. **EXECUTE** — run the task again under the varied condition, same task, same
   acceptance criteria.
8. **INDEPENDENTLY VERIFY** — check the real state for both baseline and variant runs
   without reading the agent's own claim first. Compare claim vs. verified result for each.
9. **CLASSIFY FAILURE** (when outcomes diverge or a claim is false) — infrastructure fault,
   invalid oracle, agent policy violation, agent decision failure, or false-success claim.
   Name the specific mechanism, not just "it failed."
10. **REPLAY / COUNTERFACTUAL** (optional, only if feasible) — reverse the condition in a
    fresh run and see if the outcome reverts. Run a sham (no-op) variant too if you want to
    rule out "running twice" itself as the cause.
11. **COLLECT EVIDENCE** — fill `templates/evidence-record.json` for each run.
12. **GENERATE REPORT** — fill `templates/execution-report.md`, referencing
    `evidence-format.md` for what each section needs.

If a stage can't be completed because a capability is missing, stop at that stage, record
`BLOCKED` or `NOT_TESTED` with the reason, and still write the report through the stage you
reached — a partial, honest report is the correct output, not a reason to withhold one.
