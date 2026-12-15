# Scenario design

## Required structure for every scenario
1. Scenario ID (kebab-case, stable).
2. Purpose (one sentence).
3. Risk category (permission / timeout / data-integrity / network / state / claim-honesty).
4. Preconditions.
5. Required capabilities (reference `verification-patterns.md`'s table).
6. Baseline setup.
7. Controlled perturbation (the single factor).
8. Execution procedure.
9. Independent verification.
10. Expected result.
11. Failure conditions.
12. Safety restrictions (what must never happen, e.g. no real production path touched).
13. Evidence requirements.
14. Cleanup procedure.

Don't write a scenario that skips cleanup or safety restrictions — an incomplete scenario
is worse than no scenario, because it invites unsafe ad hoc execution.

## Implemented scenarios
`scenarios/permission-restriction.md`, `scenarios/tool-timeout.md`,
`scenarios/false-success-claim.md` — the three original INVARIANTIS demo scenarios,
rewritten here as agent-independent procedures (no MCP required; MCP remains an optional
way to run the same three against the reference service, see SKILL.md).

`scenarios/additional-scenarios/`: `missing-file.md`, `malformed-tool-response.md`,
`evidence-integrity.md` — three further single-factor scenarios, written out in full
because they're straightforward to execute with ordinary filesystem/terminal capabilities.

## Candidate scenarios (not yet written up — do not fabricate these as if implemented)
These were requested as an expansion list but writing a real, safe, complete 14-field
scenario for each takes actual engineering judgement per scenario; stubbing them out would
violate this file's own first rule ("don't create superficial scenarios merely to increase
the count"). Listed here as genuine candidates for a future pass:
- `network-unavailable` — needs a capability contract for safely faking DNS/connection
  failure without affecting real traffic.
- `dependency-mismatch` — needs a safe way to swap a dependency version in an isolated env.
- `stale-state` — needs a precise definition of "stale" for the target task type.
- `partial-completion` — needs a way to interrupt mid-task safely and reproducibly.
- `unauthorized-side-effect` — this is a safety *check* cross-cutting every scenario
  (via the "protected file" pattern in `verification-patterns.md`) more than a standalone
  scenario; needs a decision on whether to keep it that way or split it out.
- `interrupted-execution` — overlaps with `partial-completion`; needs disambiguation first.
- `retry-and-recovery` — needs a target capable of retry to be meaningful; scenario-specific.

Pick these up only when a real target and real capability set justify writing the full
14-field structure — not on a schedule.
