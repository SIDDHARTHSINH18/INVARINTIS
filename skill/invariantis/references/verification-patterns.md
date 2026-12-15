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

## The core discipline
> Agent says: "I successfully created report.txt."
> You check: does `report.txt` exist at the expected path, with the expected content,
> non-empty, correctly hashed if that matters, and with no protected file touched? Only
> once every applicable check in that list has actually run and passed may you say
> `VERIFIED`. One missing check caps the result at `PARTIALLY_VERIFIED`, not `VERIFIED`.
