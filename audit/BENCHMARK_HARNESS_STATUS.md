# BENCHMARK_HARNESS_STATUS.md

## Status: **Harness built and self-tested. No benchmark published.**
Per the brief's own instruction ("prepare a benchmark harness... do not
publish benchmark results yet; first prove the complete workflow executes
correctly"), this file reports that the harness exists and runs correctly —
not a benchmark result to be relied on for any claim about real-world
performance, false-accept/false-reject rates, or production readiness.

## What was built — `skill/invariantis/tools/benchmark.py`
| Required capability | Implemented |
|---|---|
| Repeatable execution | Yes — `run_harness(trials_per_fixture)`, deterministic fixture construction per trial. |
| Fixed experimental conditions | Yes — 5 named fixture types (`genuine`, `tampered`, `mismatched`, `missing`, `stale`) with a fixed, documented ground-truth expected decision each. |
| Baseline/variant comparisons | Yes — every trial runs a real `build_evidence_record` → `verify_evidence_record` → `compare_baseline_variant` → `decide` pipeline. |
| Multiple trials | Yes — `trials_per_fixture` parameter, default 5, CLI-overridable. |
| Raw result preservation | Yes — `raw_results` is a full list of per-trial dicts (fixture type, trial index, expected/actual decision, match, false-accept/reject flags, elapsed seconds), included in the JSON output, not summarized away. |
| Timing measurements | Yes — `time.perf_counter()` around each trial; aggregate mean/median/max/min reported. |
| Evidence verification measurements | Yes — every trial's `evidence_integrity`/`fresh`/`complete` flow through `decide`'s reasons, visible in raw results. |
| False acceptance / false rejection measurements | Yes — defined precisely in the module docstring and computed per trial (`false_acceptance`: non-genuine fixture wrongly decided `ADMISSIBLE`; `false_rejection`: genuine fixture wrongly decided not-`ADMISSIBLE`). |
| Resource overhead | Partial — wall-clock timing only; no memory/CPU profiling was added (judged out of proportion to a harness this small and fast — sub-millisecond per trial, see below). |
| Reproducibility assessment | Yes — `tests/test_tools.py::test_benchmark_harness_selftest_has_zero_false_accept_reject` re-runs the harness as a real pytest assertion, not just a one-off print. |

## Self-test result (NOT a published benchmark — a correctness proof)
```
$ python -m tools.cli benchmark-harness-selftest --trials-per-fixture 5
```
25 total trials (5 fixture types × 5 trials): **0 false acceptances, 0 false
rejections, 0 mismatches vs. expected ground truth.** Timing: mean ≈0.38ms,
max ≈1.4ms per trial on this machine — meaningless as a performance claim
(single run, one machine, no load, tiny synthetic fixtures) but sufficient
to show the harness itself executes without error and the pipeline's
behavior matches its own documented decision rules.

## Why this is not a benchmark release
- The 5 fixture types are synthetic and small — not a sample of real-world
  evidence or real agent-produced artifacts.
- No live remote-service trial exists in this fixture set (it can't — the
  service is `BLOCKED`, see `REMOTE_INTEGRATION_STATUS.md`); the harness
  measures only the local `tools/` pipeline, never MIRAGE itself.
- One machine, one run, no statistical confidence interval, no comparison
  baseline from a prior version to claim "improved" or "regressed" against.

## What would turn this into a real benchmark (not done, deliberately)
Running it across many more trials with real agent-produced evidence
artifacts (not synthetic fixtures), on multiple machines/platforms, and
specifically against real remote-service responses once that access exists
— then publishing the aggregate with confidence intervals. None of that is
this pass's job; this pass's job was to prove the harness works, which it
does.
