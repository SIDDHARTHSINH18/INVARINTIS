# END_TO_END_OPERATIONAL_REPORT.md — Phase 2

This consolidates the Phase 2 operational evidence: the real `audit/demo_project/`
demonstration, and Agent 7's independent end-to-end re-test (full detail in
`INDEPENDENT_TEST_REPORT.md`).

## Real project demonstration (`audit/demo_project/`)
A small, genuinely isolated sample application (`report_generator.py`, reading
`config/settings.json` and `artifacts/input_data.csv`, writing `artifacts/output_report.txt`
and `logs/run.log`), built specifically for this phase — not MeritOS, WhitePolar, or Druvie,
which were never touched. Full reproduction record: `audit/demo_project/REPRODUCTION.md`.

- **Run 1 (clean)**: baseline `threshold=50` (6 rows above) vs. variant `threshold=80`
  (2 rows above), real CLI calls end to end → `compare` reports
  `single_factor_respected: true, divergence_detected: true` → `decide` reports
  `ADMISSIBLE`.
- **Run 2 (deliberate tampering)**: the variant's output file was hand-edited after its
  evidence was captured; re-running `verify-evidence` on the same unregenerated record
  correctly flips to `MISMATCH`, and `decide` correctly flips to `INADMISSIBLE` — using the
  *same* evidence record, with nothing about the pipeline's logic changed between the two
  runs.
- Re-run after this phase's pairing-consistency fix (see `EXPERIMENTAL_EXECUTION_REPORT.md`):
  a fresh clean baseline/variant cycle with matching `run_id`/`scenario_id`/stage still
  correctly reaches `ADMISSIBLE` — the new check does not break a genuine single-factor
  experiment.

## Independent end-to-end re-test (Agent 7)
Dispatched fresh, with zero sight of any other agent's reasoning or of this phase's fixes,
instructed not to read anything under `audit/` before finishing its own testing. It
installed and used the skill exactly from `SKILL.md` alone, built its own test project, and
tested all 18 required scenarios for real.

**Result: 16/18 clean PASS, 1 MIXED, 1 cosmetic defect found and fixed (not a scenario
failure in itself).**

- All core paths matched documentation exactly: zero-setup usage, a genuine ADMISSIBLE run,
  tampering → INADMISSIBLE, single-factor violation detection, missing/vanished-target
  handling (UNVERIFIED vs. MISMATCH), `protected_path_touched` enforcement, malformed-record
  rejection, clean CLI exit-2 errors with no tracebacks, `--help` usability, the benchmark
  self-test, `BLOCKED`'s unconditional priority, `--stale-after-seconds` actually moving the
  freshness boundary, and standalone-copy portability.
- **MIXED (scenario q — "try to find a way to fool the tool into claiming success without
  real independent verification")**: three direct attempts (a hand-set
  `evidence_integrity: "VERIFIED"` paired with a wrong hash, with no `target_path`, and a
  future-dated timestamp to fake freshness) all correctly failed to fool the pipeline — it
  always recomputes from the live filesystem rather than trusting stored claim fields. One
  attempt did succeed: hand-labeling two evidence records from files that were never
  produced by one real controlled experiment with the *same* `run_id`/`scenario_id`,
  opposite stages, and single-factor-consistent `--conditions` reaches `ADMISSIBLE`. This is
  a genuine, disclosed methodological limit, not a code bug — the tool verifies hash
  integrity, completeness, freshness, protected-path state, and *structural*
  run_id/scenario_id/stage/single-factor consistency; it has no way to verify the causal
  reality behind a caller's own labels. `SKILL.md` already states the tooling "never
  replaces your own DISCOVER/INSPECT/EXECUTE work" and warns against fabricating results;
  this finding is consistent with that disclosure rather than contradicting it. No code
  change was made for this item — labeling integrity is the calling agent's own
  responsibility, by design, the same way a lab notebook's labels are the experimenter's
  responsibility, not the ruler's.
- **Cosmetic defect found and fixed**: `decide()`'s `reasons` list could contain the
  identical string twice when `paired_run_consistent` and `single_factor_respected` were
  both `False` for the same cause. Fixed this phase (see `PHASE2_IMPLEMENTATION_REPORT.md`);
  the decision value itself was always correct.
- `python -m pytest tests/ -q` re-run by Agent 7 independently from the repo root →
  "87 passed" (matched `CLAUDE.md`'s claim at the time of that re-run, before the
  duplicate-reasons fix added one more test, bringing the current total to 88).

## Verdict
The skill's end-to-end operational workflow is genuinely demonstrated, twice: once by a
real sample project built and run by the orchestrator, and once by a fully independent
tester starting from zero context. One real methodological limit was surfaced and is
disclosed, not hidden; one cosmetic defect was found and fixed.
