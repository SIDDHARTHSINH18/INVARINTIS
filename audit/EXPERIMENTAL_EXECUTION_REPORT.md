# EXPERIMENTAL_EXECUTION_REPORT.md — Phase 2

Source: Agent 3 (Experimental Execution audit), a `general-purpose` subagent dispatched
read-only against `skill/invariantis/tools/experiment.py` and `decision.py`. Full agent
output: `audit/phase2_findings_experimental_execution.md`.

## Headline finding (CONFIRMED, severity HIGH, now fixed)

`compare_baseline_variant`/`decide` had **no `run_id`/`scenario_id` consistency check at
all**. The agent fed two genuinely unrelated evidence records — `run-ALPHA-001` /
`scenario-ALPHA-checkout-flow` vs. `run-BETA-999` / `scenario-BETA-image-resize`, unrelated
content, no causal link between them, condition dicts differing by one key — straight into
`compare_baseline_variant` then `decide`. **The pipeline returned `ADMISSIBLE`.** Neither
function read `run_id`/`scenario_id` anywhere, and `verify_evidence_record`'s output didn't
even carry those fields forward, so there was nothing for a consistency check to use even if
one had existed.

This is exactly the failure mode the Phase 2 brief calls out by name: "make sure unrelated
executions cannot accidentally be treated as valid paired experiments." It was not a
theoretical risk — it was reproduced with real evidence records and the real code path.

### Fix applied
1. `evidence.py`: `verify_evidence_record`'s returned dict now carries `run_id`,
   `scenario_id`, and `stage` forward from the input record.
2. `experiment.py`: `compare_baseline_variant` now requires, as a precondition checked
   before anything else:
   - `baseline_verified["run_id"] == variant_verified["run_id"]` (and non-empty),
   - `baseline_verified["scenario_id"] == variant_verified["scenario_id"]` (and non-empty),
   - `baseline_verified["stage"] == "baseline"` and `variant_verified["stage"] == "variant"`.

   If any of these fails, the function returns `paired_run_consistent: False` with a
   specific reason, and does **not** proceed to the single-factor/divergence logic at all
   (fails closed).
3. `decision.py`: `decide()` now treats `comparison["paired_run_consistent"] is False` as an
   INADMISSIBLE condition, at the same priority tier as the single-factor violation and the
   MISMATCH check.

Regression tests: `test_unrelated_runs_rejected_as_not_a_valid_pair` (reproduces the exact
ALPHA/BETA scenario from the agent's report and asserts INADMISSIBLE) and
`test_same_run_id_and_scenario_id_is_a_valid_pair` (confirms the fix doesn't reject a
genuinely valid pair) in `tests/test_tools.py`. A real baseline/variant demo run
(`audit/demo_project/`) was re-run after the fix and still correctly reaches `ADMISSIBLE`
for a genuine single-factor change (see PHASE2_IMPLEMENTATION_REPORT.md).

## Other findings from the same audit (all tested with real files/code, no defects)

- Baseline/variant creation verifies cleanly to `VERIFIED` for genuinely matching evidence.
- "Environment capture" is **not automatic** — declared conditions are 100% caller-supplied;
  there is no `os.environ`/`platform` capture anywhere in the module. This was flagged as
  needing honest documentation rather than as a bug, since the module never claims otherwise.
  `SKILL.md` and `tools/experiment.py`'s docstring already describe conditions as
  caller-declared; no further change made.
- Single-factor logic is correct for the 1-changed-key and 2-changed-key cases, and for
  mismatched key sets. 0-changed-keys is currently allowed through as
  `single_factor_respected: True` — judged a reasonable interpretation (nothing was
  perturbed, so nothing violates "at most one factor changed"), not a bug.
- `divergence_detected` is correctly `False`/`True`/`None` (`None` only when evidence is
  incomplete on either side) — never guessed.
- Five repeated trials with real random content were stable and correct each time.
- No crashes on `{}`, nested dicts, or lists as condition values.
- `age_seconds` naturally differs slightly across calls (expected, wall-clock based); a
  theoretical risk that `fresh` could flip near the exact staleness boundary due to clock
  drift between calls was noted but not reproduced as an actual defect.

## Verdict
One real, high-severity gap found and fixed with regression coverage: unrelated evidence
records can no longer be compared or decided as if they were one experiment. All other
single-factor/divergence logic in `experiment.py` was already correct.
