# BENCHMARK_HARNESS_VALIDATION.md — Phase 2

## What this is, and isn't
`skill/invariantis/tools/benchmark.py` is a **local correctness self-test** of the
evidence→compare→decide pipeline across 5 synthetic fixture types (genuine, tampered,
mismatched, missing, stale). It is explicitly NOT a published benchmark, NOT a measurement
of the remote MIRAGE engine (which is out of scope and inaccessible in this environment),
and NOT a claim about real-world performance — it only exercises the local `tools/` code
against fixtures with a known expected decision, and reports whether the pipeline actually
produced that decision.

## What changed this phase
The Phase 2 brief asked for benchmark-harness improvements including "statistical reporting"
and "memory usage where measurable." Two additions, both via Python stdlib only:

1. **`stdev`** added to the existing `timing_seconds` aggregate (alongside the pre-existing
   mean/median/max/min), guarded for the single-sample case (`0.0` if `len(timings) <= 1`).
2. **`peak_memory_bytes`** — a new aggregate block (mean/max/min), built from
   `tracemalloc.get_traced_memory()` measured per-trial inside `_run_one_trial` (started
   right before the timer, stopped right after). Per-trial values are also preserved in
   `raw_results` for anyone wanting the full distribution rather than the summary.

No change to the fixture types, expected-decision ground truth, or the false
acceptance/rejection counting logic — those were already correct per Phase B's validation.

## Self-test run after the change
`python -m tools.cli benchmark-harness-selftest --trials-per-fixture 3` (15 trials, 5
fixture types × 3):

```json
{
  "false_acceptances": 0,
  "false_rejections": 0,
  "mismatches_vs_expected": 0,
  "total_trials": 15,
  "timing_seconds": {
    "mean": 0.00072118,
    "median": 0.00051630,
    "stdev": 0.00080390,
    "max": 0.00361380,
    "min": 0.00042500
  },
  "peak_memory_bytes": {
    "mean": 40571.13,
    "max": 171578,
    "min": 3202
  }
}
```

0 false acceptances, 0 false rejections, 0 mismatches — consistent with the larger
(trials-per-fixture 20, 100 trials) run the Core Engineering audit (Agent 1) independently
performed this same phase.

## Verification
- `python -m pytest tests/ -q` → 87 passed, including the pre-existing
  `test_benchmark_harness_selftest_has_zero_false_accept_reject` (unaffected by the new
  fields — it only asserts on the pre-existing counters).
- No regression test was added asserting on the new `stdev`/`peak_memory_bytes` fields
  specifically; the fields are mechanically derived (`statistics.stdev`,
  `tracemalloc.get_traced_memory()`) from data already covered by the existing self-test
  assertions on `false_acceptances`/`false_rejections`/`mismatches_vs_expected`, and were
  manually verified present and sane (`peak_memory_bytes.mean > 0`, `stdev >= 0`) in the run
  above.

## Verdict
Harness now reports basic statistical spread and peak memory alongside timing, with no
change to its correctness-checking behavior. Still local-only; still not a substitute for
real remote-engine benchmarking, which remains BLOCKED/out of scope.
