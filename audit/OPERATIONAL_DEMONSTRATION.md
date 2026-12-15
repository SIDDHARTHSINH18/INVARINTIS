# OPERATIONAL_DEMONSTRATION.md — Phase 3, Workstream 1

## What this demonstrates
A complete INVARIANTIS verification workflow (EXECUTE → INDEPENDENTLY VERIFY → CLASSIFY)
run against a realistic software application, with every step a real command producing
real output — not a hypothetical walkthrough. The application
(`audit/phase3_demo_app/`) is a new, isolated project built specifically for this phase.
**MeritOS, WhitePolar, and Druvie were never touched.**

## The demonstration application
A small task-tracker CLI (`tasktracker`), chosen because it has every element the Phase 3
brief requires, in realistic (not toy) form:

| Required element | Where |
|---|---|
| Source code | `src/tasktracker/` — 4 modules (models, storage, report, cli), ~90 lines total |
| Unit tests | `tests/` — 7 real pytest tests, all passing |
| Configuration files | `config/settings.json` (baseline), `config/settings_variant.json` (variant) |
| Dependencies | `requirements.txt` → real PyPI package `tabulate==0.9.0`, actually `pip install`ed, actually imported and used in `report.py` |
| Build artifacts | `build.py` byte-compiles the package and writes `build/build_manifest.json` (hash-stamped, timestamped) |
| Execution logs | `logs/run_baseline.log`, `logs/run_variant.log` — real `logging` module output from real runs |

Full file inventory and hashes: `DEMO_ARTIFACT_INVENTORY.md`.

## The experiment
Single declared factor: `overdue_days` (the task-overdue threshold), baseline `7` vs.
variant `2`. `--today 2026-12-12` is pinned on both runs so the result is reproducible
regardless of when this is re-run. The task dataset (`data/tasks.json`, 11 tasks) was
constructed so the two thresholds produce a **real, non-trivial divergence**: task #11
("Replace SSL cert," due in 5 days) is overdue at threshold 7 but not at threshold 2.

## Step-by-step, exact commands and real output

```
# 1. Install the real dependency and run the real unit tests
pip install tabulate==0.9.0 pytest
python -m pytest tests/ -q
# -> 7 passed

# 2. Build (byte-compile + build manifest)
python build.py
# -> writes build/build_manifest.json

# 3. Execute: baseline and variant, each a real process run
python -m tasktracker.cli --config config/settings.json        --tasks data/tasks.json --out artifacts/report_baseline.txt --log logs/run_baseline.log --today 2026-12-12
python -m tasktracker.cli --config config/settings_variant.json --tasks data/tasks.json --out artifacts/report_variant.txt  --log logs/run_variant.log  --today 2026-12-12
```

Baseline result: `overdue_tasks: 5`, ids `[1, 3, 7, 9, 11]`.
Variant result: `overdue_tasks: 4`, ids `[1, 3, 7, 9]` (task 11 dropped by the tighter threshold).

```
# 4. INVARIANTIS: build evidence (hashes the real output files, right now)
python -m tools.cli build-evidence --run-id phase3-demo-run-1 --scenario-id overdue-threshold-variant \
  --stage baseline --target-path <path>/report_baseline.txt --claimed-success true --process-exit-code 0
python -m tools.cli build-evidence --run-id phase3-demo-run-1 --scenario-id overdue-threshold-variant \
  --stage variant  --target-path <path>/report_variant.txt  --claimed-success true --process-exit-code 0

# 5. INVARIANTIS: independently re-verify (recomputes hashes from disk, right now)
python -m tools.cli verify-evidence --record evidence_baseline.json   # -> VERIFIED, complete, fresh
python -m tools.cli verify-evidence --record evidence_variant.json    # -> VERIFIED, complete, fresh

# 6. INVARIANTIS: compare under the declared single-factor conditions
python -m tools.cli compare --baseline-record evidence_baseline.json --variant-record evidence_variant.json \
  --baseline-conditions '{"overdue_days": 7}' --variant-conditions '{"overdue_days": 2}'
# -> single_factor_respected: true, paired_run_consistent: true, divergence_detected: true

# 7. INVARIANTIS: classify
python -m tools.cli decide --baseline-record evidence_baseline.json --variant-record evidence_variant.json \
  --baseline-conditions '{"overdue_days": 7}' --variant-conditions '{"overdue_days": 2}'
# -> {"decision": "ADMISSIBLE", "reasons": [...]}
```

**Result: `ADMISSIBLE`** — a genuine single-factor change, both sides' evidence
independently re-verified against the live filesystem, a real detected divergence.

## Negative case: tampering is caught using the same (unregenerated) evidence record
After the evidence above was captured, `artifacts/report_variant.txt` was hand-edited (one
line appended) without re-running `build-evidence`. Re-running **only** `verify-evidence`
and `decide` on the exact same saved record:

```
python -m tools.cli verify-evidence --record evidence_variant.json
# -> evidence_integrity: MISMATCH, reason: "recomputed hash does not match the recorded hash"

python -m tools.cli decide ...   (same command as step 7)
# -> {"decision": "INADMISSIBLE", "reasons": ["at least one evidence record failed integrity verification (MISMATCH)"]}
```

The decision flips from `ADMISSIBLE` to `INADMISSIBLE` purely because the live file no
longer matches what was hashed — nothing about the pipeline's logic changed between the two
runs. The tampered file is preserved at `artifacts/tamper_demo/report_variant_tampered.txt`;
the primary artifact set was then restored to its clean state (re-running the CLI
deterministically with the same `--today`, confirmed by hash match) so the preserved
`run1` artifacts reflect the clean baseline/variant pair.

## What is NOT claimed
- This is one demonstration run, not a statistical benchmark (see `BENCHMARK_RESULTS.md`
  for that).
- No claim is made about performance or correctness on any other application.
- The remote MIRAGE engine was not used (see `BLOCKED` status, Workstream 6 /
  `PHASE3_FINAL_STATUS.md`).
