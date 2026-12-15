# PHASE2_IMPLEMENTATION_REPORT.md

## Method
Six `general-purpose` subagents were dispatched in parallel, each read-only against the
already-implemented `skill/invariantis/tools/` module and writing findings to exactly one
distinct output file under `audit/` (no two agents edited the same source file):

- Agent 1 — Core Engineering (`audit/phase2_findings_core_engineering.md`)
- Agent 2 — Evidence Integrity adversarial testing (`audit/phase2_findings_evidence_integrity.md`)
- Agent 3 — Experimental Execution (`audit/phase2_findings_experimental_execution.md`)
- Agent 4 — Agent Workflow/CLI (`audit/phase2_findings_agent_workflow_cli.md`)
- Agent 5 — Security/Adversarial (`audit/phase2_findings_security_adversarial.md`)
- Agent 6 — Installation/Portability (`audit/phase2_findings_installation_portability.md`)

A seventh, Agent 7, was then dispatched as a fully independent end-to-end tester with no
sight of the other six agents' reasoning or of the fixes below, to re-verify the finished
result from scratch (see `INDEPENDENT_TEST_REPORT.md`).

All confirmed defects below were fixed by the orchestrator (this session) directly, serially,
to avoid conflicting parallel edits — the same pattern used in the earlier audit and Phase B
passes of this project. Each fix got a regression test in `tests/test_tools.py` before the
suite was re-run.

## Defects found and fixed, by severity

### HIGH — unrelated runs could be compared as a valid pair (Agent 3)
`compare_baseline_variant`/`decide` had no `run_id`/`scenario_id` consistency check;
two completely unrelated evidence records reached `ADMISSIBLE`. **Fixed**: pairing
consistency check added to `experiment.py`, carried through from `evidence.py`'s
`verify_evidence_record`, enforced in `decision.py`. Full detail:
`EXPERIMENTAL_EXECUTION_REPORT.md`.

### MEDIUM — `protected_path_touched` string value was truthy (Agent 1, D-1)
A record with `protected_path_touched: "false"` (a string) was truthy in Python, so
`decide()` could wrongly return INADMISSIBLE for a record that never actually touched a
protected path — a silent wrong answer, reproduced with real code. **Fixed**: `decision.py`
now checks `is True` (strict identity) rather than truthiness; `evidence.py`'s new
type-validation pass rejects a non-bool `protected_path_touched` value outright as a
malformed record (`complete: False`) rather than letting it reach the decision layer at all.

### LOW-MEDIUM — bare `AttributeError` on malformed decide() input (Agent 1, E-1)
`decision.decide()` raised an unclear `'NoneType' object has no attribute 'get'` instead of
a typed error when `baseline_verified`/`variant_verified`/`comparison` wasn't dict-like.
**Fixed**: an explicit type guard at the top of `decide()` raises a clear `TypeError` naming
which argument and its actual type.

### LOW — unclear TypeErrors on bad evidence-record field types (Agent 1, D-2)
`verify_evidence_record` crashed with unclear `TypeError`s on e.g. `timestamp=int`,
`target_path=list`. **Fixed**: a new `_FIELD_TYPES` type-validation pass runs right after
the existing missing-fields check, returning a clean `complete: False` result naming the
bad field(s) instead of crashing deeper in the function.

### LOW — `stale_after_seconds` not exposed on the CLI (Agent 1, C-1)
The function-level parameter existed but had no CLI flag on `verify-evidence`/`compare`/
`decide`. **Fixed**: `--stale-after-seconds` added to all three subcommands, defaulting to
`evidence.STALE_AFTER_SECONDS_DEFAULT`, with `help=` text showing the default.

### LOW — unhandled traceback on directory target / wrong-shaped JSON (Agent 5)
`cli.py`'s `main()` only caught `ValueError`; a directory `--target-path` or a
non-object `--*-conditions` JSON value leaked a raw Python traceback instead of the
documented clean exit-2 error. **Fixed** at two layers: `evidence.py`'s hash calls now catch
`OSError` broadly (library-level fix, protects direct importers too, not just the CLI); and
`cli.py` validates conditions shape via a new `_load_conditions()` helper and broadens
`main()`'s except clause to `(ValueError, TypeError, OSError)`. Full detail:
`SECURITY_TEST_REPORT.md`.

### LOW (usability) — missing CLI help text, silent success on a missing target, unnamed
flag in a JSON error (Agent 4)
Three workflow-polish gaps, all fixed: every `argparse` argument now has a `help=` string;
`build-evidence` on a nonexistent `--target-path` now prints a clarifying stderr warning
(still exits 0 — a legitimately missing artifact is still a valid thing to record);
`--*-conditions` parse errors now name which flag was malformed. Full detail:
`AGENT_WORKFLOW_REPORT.md`.

### Documentation gaps (Agent 6)
`scripts/validate_skill.py` requiring the full repo checkout (not a code defect, now
documented in `docs/INSTALLATION.md`), and the actual minimum Python version (3.7+, now
stated directly in `SKILL.md`'s tools section rather than only in the stricter external
`docs/INSTALLATION.md`). Full detail: `INSTALLATION_VALIDATION_REPORT.md`.

### COSMETIC — duplicate reason string in decide() output (Agent 7, independent tester)
When both `paired_run_consistent` and `single_factor_respected` were `False` for the same
underlying cause (an unrelated-pair test case), `decide()`'s `reasons` list contained the
identical string twice. The decision value itself (`INADMISSIBLE`) was always correct —
purely cosmetic. **Fixed**: `decision.py` now checks `paired_run_consistent` first and only
falls through to the `single_factor_respected` check with `elif`, since
`experiment.py`'s pairing-failure return already sets `single_factor_respected: False` with
the same reason text. Regression test:
`test_unrelated_runs_decision_has_no_duplicate_reasons`.

## Not changed (explicit design decisions, not bugs)
- Evidence integrity verification logic itself (Agent 2): all 11 adversarial checks passed
  with no manipulation path found — nothing to fix.
- Zero-factors-changed in `compare_baseline_variant` is treated as `single_factor_respected:
  True` (nothing was perturbed, so nothing violates "at most one factor changed").
- "Missing target_path" (never declared) vs. "hashed-then-vanished target" remain
  deliberately distinct outcomes (`UNVERIFIED` vs. `MISMATCH`) — carried over unchanged from
  Phase B, re-confirmed still correct this phase.
- Benchmark harness statistical/memory reporting (user-requested improvement, not a defect):
  added `stdev` to `timing_seconds` and an aggregate `peak_memory_bytes` block
  (mean/max/min, via stdlib `tracemalloc`) to `run_harness`'s returned dict. See
  `BENCHMARK_HARNESS_VALIDATION.md`.

## Verification
- `python -m pytest tests/ -q` → **88 passed** (was 78 before this phase's fixes; +10 new
  regression tests, one per confirmed defect — 9 from the 6 specialist agents' findings,
  plus 1 more from Agent 7's independent end-to-end re-test — plus the pairing-consistency
  happy-path test).
- `python scripts/validate_skill.py` → OK.
- `MANIFEST.sha256.json` regenerated after the one `SKILL.md` edit this phase (minimum
  Python version note); all 10 other tracked files' hashes unchanged.
- The pre-existing real `audit/demo_project/` baseline/variant cycle was re-run against the
  new pairing-consistency check and still correctly reaches `ADMISSIBLE` for a genuine
  single-factor change (confirmed with a fresh temp-dir run, since the demo's original
  `run1_clean` artifacts had since been overwritten by the Phase B tampering demonstration
  that reused the same directory).

## Remote integration status
Unchanged from Phase B: still **BLOCKED**. `INVARIANTIS_URL` is not set; `server._config()`
raises `ToolError("INVARIANTIS_URL is not set. See the setup guide.")`, re-confirmed this
phase via the same check. No remote credentials were requested or fabricated.
