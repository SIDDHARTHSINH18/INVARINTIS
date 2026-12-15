# BENCHMARK_PROTOCOL.md — Phase 3, Workstreams 2-4

## Scope and non-claims
This protocol measures the **local** `skill/invariantis/tools/` evidence-verification
pipeline (and two deliberately simpler baselines) against a synthetic, frozen, 150-case
dataset. It does **not** measure the remote MIRAGE engine (still BLOCKED — see Workstream
6 below), and its numbers must never be generalized to real-world/production performance
— see `BENCHMARK_DATASET.md`'s own non-claims section.

## Dataset
`audit/benchmark_dataset/cases/` — 150 cases, 10 categories × 15, construction and
independent ground-truth labeling documented in full in `BENCHMARK_DATASET.md`. Generated
once by `generate_dataset.py`, frozen to disk, not regenerated with fresh randomness per
run (there is no randomness in it at all — every case is deterministic).

## Methods compared
Three, deliberately scoped to equivalent responsibilities (see `BASELINE_COMPARISON.md`
for the full rationale and why no other "competing system" was invented):
1. `hash_only` — recompute each side's SHA-256, accept iff both match their recorded hash.
2. `structural` — adds required-field completeness, field-type validation, and a fixed
   freshness window (via `tools/evidence.py`'s `verify_evidence_record`), but ignores
   pairing consistency, single-factor requirements, and protected-path checks entirely.
3. `invariantis` — the full `tools/` pipeline (`verify_evidence_record` +
   `compare_baseline_variant` + `decide`), unmodified.

All three are asked for one of two outputs — `ADMISSIBLE` / `NOT_ADMISSIBLE` — since the
two baselines have no concept of `INSUFFICIENT`/`BLOCKED`/`INCONCLUSIVE`. This is the one
place the comparison is leveled to a common responsibility. The full pipeline's actual
5-way decision is additionally checked against each case's expected 5-way label and
reported separately (see `full_5way_decision_check` in the raw results).

## Procedure
`audit/benchmark_dataset/run_benchmark.py`:
1. Loads every case (`evidence_baseline.json`, `evidence_variant.json`, `conditions.json`,
   `ground_truth.json`).
2. Runs each of the 3 methods against each case, **3 repeated trials per case** (measuring
   timing/memory variance and confirming trial-to-trial reproducibility; see
   `STATISTICAL_ANALYSIS.md` for why correctness itself does not vary across trials).
3. Records, per observation: expected vs. actual, correctness, false-acceptance/
   false-rejection flags, elapsed wall-clock time (`time.perf_counter()`), and peak memory
   (`tracemalloc`).
4. Aggregates per method: accuracy, false acceptance rate, false rejection rate, detection
   rate, precision, recall, timing statistics (mean/median/stdev/max/min), peak-memory
   statistics.
5. Writes the complete raw per-observation data to `benchmark_results.json` (not just the
   summary) so any aggregate number can be traced back to the individual case that produced
   it.

Reproduce with:
```
python audit/benchmark_dataset/generate_dataset.py   # regenerate the frozen dataset
python audit/benchmark_dataset/run_benchmark.py       # run all 3 methods, 3 trials/case
```

## Measurement conditions
- Machine: the Windows development environment this phase ran in (Python 3.14.7, no
  dedicated benchmarking hardware, no isolation from other processes on the machine —
  timing numbers reflect this environment, not a controlled lab setup; see
  `STATISTICAL_ANALYSIS.md`'s limitations section).
- `n_observations` = 150 cases × 3 trials = 450 per method.
- Metrics defined exactly as specified in the Phase 3 brief:
  - **False acceptance rate** = (non-ADMISSIBLE cases wrongly accepted) / (total
    non-ADMISSIBLE cases).
  - **False rejection rate** = (ADMISSIBLE cases wrongly rejected) / (total ADMISSIBLE
    cases).
  - **Detection rate** = true positives / total non-ADMISSIBLE cases (recall on the
    "correctly flags a problem" class).
  - **Precision/recall** — framed on the positive class "correctly predicts
    NOT_ADMISSIBLE" (see `run_benchmark.py`'s `main()` docstring for the exact confusion-
    matrix definition used).

## Independent replication
A fresh agent, with no sight of this run's results, was dispatched to recreate the dataset
from `generate_dataset.py` and `BENCHMARK_DATASET.md` alone, re-run the benchmark, and
independently verify every ground-truth label against the construction rationale, then
diff its results against this run's. Full detail and any discrepancies:
`INDEPENDENT_REPLICATION.md`.
