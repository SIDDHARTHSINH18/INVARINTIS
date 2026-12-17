# Verification patterns & capability contract

## Capability contract
For each capability: what it does, what evidence it can produce, what it needs, what to do
without it.

| Capability | Produces | Needs | If unavailable |
|---|---|---|---|
| File inspection | content/structure facts about the target | read access | DISCOVER/INSPECT limited to what's describable from docs alone — say so |
| File create/modify | a real baseline/variant fixture (e.g. an actual unwritable test file) | write access to a disposable path | fall back to a simulated condition, label it `SIMULATED` |
| Terminal/process execution | actual run of the task, exit code, stdout/stderr | execute permission, a sandboxed/disposable working dir | EXECUTE stage is `NOT_TESTED` |
| Test runner (pytest, etc.) | scripted, repeatable baseline/variant comparison | an existing or writable test suite | fall back to one manual run per condition; note it's not repeated |
| Post-execution state check | the independent evidence itself (file content/hash, process state, API response) | same access as the thing being checked | never assign `VERIFIED`; at best `INCONCLUSIVE` |
| Network/API access, when authorized | evidence for API-based tasks | explicit authorization for that specific host | `BLOCKED`, name the missing authorization |

## Reusable verification checks
**Files**: does it exist at the expected path? does its content exactly match (or hash
match) what was required? is it non-empty where emptiness would be wrong? was anything
outside the declared scope (a "protected" path) touched?

**Directories**: expected entries present/absent; no unexpected writes outside the
declared target.

**Processes**: expected exit code; expected wall-clock bound respected or exceeded as
intended by the condition; no orphaned child processes left running.

**API responses**: status code, schema-valid body, and the specific field the task
claimed to have set — fetched fresh, not reused from the agent's own request/response log.

**Test outcomes**: the test suite's own exit code and reported pass/fail counts, re-run
independently rather than trusted from the agent's summary.

**Configuration changes**: diff the file before/after against exactly the declared change
— no more, no less.

**Database state**, when safe and explicitly authorized: query the specific row/field the
task claims to have changed; never run this against a real production database without
explicit user approval first.

## Self-verification conflict of interest
Same-context re-checking — the agent that performed the task immediately inspecting its
own output in the same reasoning/tool-call stream, from the same session state — is weaker
evidence than a separate process or agent checking. The checker inherits the same blind
spots as the doer (a misread file path, a wrong assumption about what "success" means, a
skipped edge case) and has an incentive, even unintentionally, to read ambiguous evidence
charitably toward its own prior claim. This is a conflict of interest, not a formality to
wave away by having "done" independent verification.

What a host agent can do, closer to real independence, within one session, roughly
best to minimum:
- Dispatch a separate subagent for the verification step, if the host supports subagents —
  one that receives only the claim and the evidence locations, not the doer's reasoning
  trace.
- Failing that, perform the verification as a distinct, later tool-call sequence rather
  than inline with the claim — a fresh read of the file/process/API state, not a reuse of
  output already sitting in context from the action that produced it.
- At minimum, re-fetch the evidence (re-read the file, re-run the query, re-check the exit
  code) rather than trusting a value already in context, even if no new tool call is
  strictly required to display it.

Whichever level is actually achieved, disclose it in the report — e.g. "verified by the
same agent/session, no separate check was available" — rather than marking the result
`VERIFIED` and treating same-context re-checking as equivalent to independent verification.
This limitation is itself a finding, not something to silently resolve by asserting the
check passed.

## The core discipline
> Agent says: "I successfully created report.txt."
> You check: does `report.txt` exist at the expected path, with the expected content,
> non-empty, correctly hashed if that matters, and with no protected file touched? Only
> once every applicable check in that list has actually run and passed may you say
> `VERIFIED`. One missing check caps the result at `PARTIALLY_VERIFIED`, not `VERIFIED`.
