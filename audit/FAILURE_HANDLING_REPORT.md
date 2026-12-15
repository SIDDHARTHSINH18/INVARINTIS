# FAILURE_HANDLING_REPORT.md

Failure modes required by the operational-implementation brief, and how each
is actually handled (with the real test covering it, where one exists):

| Failure mode | Handling | Evidence |
|---|---|---|
| Missing artifact | `verify_evidence_record` reports `MISMATCH` if a hash was previously recorded for a now-vanished path (an expected artifact that disappeared is active evidence of a problem, not silently ignored); reports `UNVERIFIED` if no target was ever declared. | `tests/test_tools.py::test_missing_evidence_target_produces_mismatch`, `::test_no_target_evidence_is_insufficient_not_a_crash` |
| Invalid evidence (malformed record) | `verify_evidence_record` checks `REQUIRED_FIELDS` first; returns `UNVERIFIED`/`complete: False` with the exact missing fields, never raises. | `::test_invalid_evidence_rejected`, `::test_malformed_record_handled_safely_no_crash` |
| Tampered evidence | Hash recomputed from disk always; any mismatch -> `MISMATCH` -> `decision.decide` forces `INADMISSIBLE` regardless of anything else (checked first after `BLOCKED`). | `::test_tampered_evidence_detected`, `::test_disagreement_between_sides_is_inadmissible_not_admissible` |
| Stale evidence | `fresh` flag computed from the real clock vs. recorded timestamp; stale (or unparsable/missing) timestamp alone is not fatal but forces `INSUFFICIENT`, never `ADMISSIBLE`. | `::test_stale_evidence_identified` |
| Unauthorized operations | Not independently re-implemented in `tools/` — the existing `invariantis_mcp/server.py` already maps HTTP 401 to a specific `ToolError` message without ever running the operation; `tools/decision.decide`'s `blocker` parameter models any such "the dependency refused this" case as `BLOCKED`, never silently retried or downgraded to a softer status. | `::test_unauthorized_treated_as_blocked_not_silently_run` |
| Incomplete executions | `compare_baseline_variant`'s `both_available` check: if either side's evidence is incomplete, `divergence_detected` is left `None` rather than guessed, which then forces `INCONCLUSIVE` or `INSUFFICIENT` (never a false `ADMISSIBLE`). | `::test_inconclusive_when_comparison_indeterminate` |
| Timeouts | Not re-implemented locally (nothing in `tools/` runs a long operation that could hang) — the existing remote-client timeout (`TIMEOUT_S = 60`, `server.py`) is unchanged and was already covered by `tests/test_server.py::test_request_raises_tool_error_on_connection_error` and the 503/busy case added in the audit pass. `tools/` itself has no network or subprocess call, so it has no timeout surface of its own to fail. | n/a by design — disclosed, not hidden |
| Malformed remote responses | Unchanged, pre-existing: `invariantis_mcp/schemas.py:validate()` rejects any response that doesn't match its schema before it's trusted; re-verified in the audit pass (9 new tests) and again by this pass's remote-integration check. | `tests/test_server.py` (pre-existing + audit-pass additions) |
| Remote-service failures | `server.py:_request`'s existing exception handling (`URLError`/`HTTPError`/timeout/`JSONDecodeError`) is unchanged; `tools/decision.decide`'s `blocker` gives a local caller a uniform way to fold any such failure into `BLOCKED` rather than inventing a bespoke status per failure type. | `tests/test_server.py`, `tests/test_tools.py::test_blocked_decision_when_dependency_unavailable` |
| Replayed evidence | **Gap, disclosed, not solved this pass.** `verify_evidence_record` has no concept of "this exact evidence record was already consumed by an earlier decision" — a record could in principle be fed into `decide` twice and would verify identically both times. No run-id uniqueness ledger exists. See `REMAINING_BLOCKERS.md`. |
| Conflicting results | Baseline `VERIFIED` + variant `MISMATCH` (or vice versa) is exercised directly: `decision.decide` checks `MISMATCH` membership across *both* sides' integrity values, so one side alone can force `INADMISSIBLE` — the pipeline cannot be fooled by only checking the side that looks good. | `::test_disagreement_between_sides_is_inadmissible_not_admissible` |

## Fail-safe principle followed
Every ambiguous or missing-data path in `tools/` resolves toward a *more*
cautious decision, never a more permissive one: incomplete data →
`INSUFFICIENT`, an indeterminate comparison → `INCONCLUSIVE`, any detected
tampering → `INADMISSIBLE`, any declared external blocker → `BLOCKED`
(checked first, overriding everything). `ADMISSIBLE` is the one decision
that requires every check to have actually passed — it is never the
default or the fallback.

## Diagnostic information preserved
Every non-`ADMISSIBLE` decision carries a `reasons` list naming exactly
which check(s) triggered it (e.g. `"baseline and/or variant evidence is
stale or has no usable timestamp"`) — nothing fails silently with no
explanation, satisfying "fail safely and preserve diagnostic information."
