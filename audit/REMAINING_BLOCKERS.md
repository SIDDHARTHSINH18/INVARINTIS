# REMAINING_BLOCKERS.md — operational implementation pass

## Fixed this pass as a direct result of the independent integration tester
The independent tester (fresh context, no sight of implementation reasoning)
found 3 real discrepancies between documentation and actual behavior. Two
were genuine bugs and are now fixed and regression-tested; one was a design
ambiguity that's now documented rather than changed:

1. **CLI exit code mismatch (fixed)** — `cli.py`'s own docstring promised
   exit code 2 for usage/input errors; `_load()` used `SystemExit(str)`,
   which Python treats as exit code 1. Fixed: a `_usage_error()` helper now
   prints to stderr and raises `SystemExit(2)` explicitly, matching the
   documented contract. Regression test:
   `tests/test_tools.py::test_cli_usage_error_exits_2_not_1` (spawns the real
   CLI as a subprocess and checks the real exit code).
2. **`protected_path_touched` was recorded but never enforced (fixed)** —
   the field existed on evidence records but nothing in `decision.py` acted
   on it, so Workstream F's "unauthorized operations rejected" requirement
   was only partially met (scored PARTIAL by the tester). Fixed: `decide()`
   now treats `protected_path_touched=True` on either side as a policy
   violation, forcing `INADMISSIBLE`. Regression test:
   `tests/test_tools.py::test_protected_path_touched_forces_inadmissible`.
3. **"Missing evidence" has two meanings (clarified, not changed)** — a
   target that was never declared (`UNVERIFIED`) and a target that was
   hashed and later vanished (`MISMATCH`, same bucket as tampering) are
   deliberately classified differently. The brief's scenario 5 ("missing
   evidence produces INSUFFICIENT") is satisfied by the first case
   (`test_no_target_evidence_is_insufficient_not_a_crash`); the second case
   is intentionally stricter, not a bug — downgrading a vanished, previously
   hashed artifact to a soft `INSUFFICIENT` would weaken detection of
   exactly the kind of evidence tampering this methodology exists to catch,
   which the task's own execution rules forbid ("do not weaken security
   controls to pass tests"). Documented in `evidence.py`'s module docstring
   and `EVIDENCE_VERIFICATION_STATUS.md`.

Full suite after these fixes: **78 passed, 0 failed.** `validate_skill.py` →
`OK`. `MANIFEST.sha256.json` reconfirmed consistent (no skill-package file
tracked by the manifest changed this round).

## Open, not addressed this pass
1. **Remote MIRAGE/evidence/oracle service — BLOCKED.** No credentials, no
   URL, confirmed by the exact error `invariantis_mcp.server.ToolError:
   INVARIANTIS_URL is not set`. Nothing in this environment can resolve this;
   see `REMOTE_INTEGRATION_STATUS.md`.
2. **Replayed evidence — not detected.** `tools/` has no run-id uniqueness
   ledger; the same evidence record could be fed into `decide` twice and
   verify identically both times. Disclosed in `FAILURE_HANDLING_REPORT.md`.
   Not fixed this pass: doing so correctly needs a persistence decision
   (where does the "already consumed" ledger live, across what scope) this
   task didn't ask for and that risks becoming exactly the kind of stateful
   local orchestrator `OPERATIONAL_ARCHITECTURE.md` deliberately avoided.
3. **No cryptographic signing, only content hashing** — a sufficiently
   privileged local actor could edit both an evidence file and its record in
   sync. Pre-existing limitation (shared with `invariantis_mcp/schemas.py`'s
   unused `INTEGRITY` enum, `audit/KNOWN_ISSUES.md` item 3), not newly
   introduced, not resolved — would need a remote trusted signing authority
   this environment doesn't have.
4. **Cross-platform execution of `tools/` beyond this session** — not run on
   Codex (same blocker as the skill itself, see
   `AGENT_COMPATIBILITY_STATUS.md`), not run on Cline/Gemini CLI (not
   installed). Classified Theoretically compatible / Not tested, not
   claimed otherwise.
5. **Benchmark harness ran as a self-test only**, on synthetic fixtures, one
   machine, one run — not a statistically meaningful or publishable
   benchmark. See `BENCHMARK_HARNESS_STATUS.md` for exactly what would be
   needed to turn it into one.
6. **No resource-overhead (CPU/memory) profiling** in the benchmark harness
   — judged disproportionate to a sub-millisecond-per-trial local pipeline;
   timing alone was kept.

## Checkpoint
All of the above is captured in files under `audit/`; nothing is
half-applied. If interrupted here, the next step is simply: read this file
and `IMPLEMENTATION_STATUS.md`, confirm `python -m pytest tests/ -q` still
reports 78 passed, and continue from item 2 onward if further work on the
open items is wanted (none is required to consider this pass complete per
its own Definition of DONE — see below).

## Definition-of-DONE check (against the brief's own 10 criteria)
1. Discover/invoke the skill — unchanged, already verified in the earlier
   audit pass. ✅
2. Workflow executes without manual intervention at every stage — partially:
   EXECUTE/VERIFY/CLASSIFY now have real tooling; DISCOVER/INSPECT remain
   the agent's own job by design (no local engine). ✅ for the stages this
   pass targeted.
3. Real evidence can be collected — ✅ (`evidence.build_evidence_record`,
   real file hashing).
4. Evidence can be independently verified — ✅ (`verify_evidence_record`,
   always recomputes).
5. Baseline/variant execution performed — ✅ (`compare_baseline_variant`,
   single-factor enforced).
6. Environmental differences assessed — ✅ (condition-key mismatch
   detection).
7. Invalid evidence rejected appropriately — ✅ (`INADMISSIBLE`/
   `INSUFFICIENT` paths, tested).
8. Final decisions traceable to evidence — ✅ (`reasons` list on every
   non-`ADMISSIBLE` decision).
9. Failure cases handled correctly — ✅ for all but replay detection (open
   item 2 above, disclosed).
10. Complete workflow demonstrated with reproducible execution records — ✅
    for the local pipeline (`test_repeated_execution_is_reproducible`,
    benchmark harness); ❌ for the remote-service portion, which remains
    `BLOCKED` and is honestly reported as such, not papered over.
