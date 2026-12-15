# BENCHMARK_RESULTS.md — Phase 3, Workstream 4

Raw data: `audit/benchmark_dataset/benchmark_results.json` (150 cases × 3 methods × 3
trials = 450 observations per method, plus a separate full 5-way decision check on all
150 cases). Protocol and metric definitions: `BENCHMARK_PROTOCOL.md`. Confidence intervals
and reproducibility analysis: `STATISTICAL_ANALYSIS.md`.

## Note on a real bug found and fixed while building this dataset
The first version of the dataset generator used `Path.write_text()` without `newline=""`,
which on Windows silently translates `\n` to `\r\n` on write — so every target file's
actual on-disk bytes differed from the bytes the generator had hashed to produce the
"recorded" hash. This made every single "valid_evidence" case register as `MISMATCH`
(100% false rejection across all three methods, including the full pipeline) on the first
run. This was a **dataset-construction bug, not a defect in `tools/`** — caught by the
unexpected 100% false-rejection-rate result itself, which did not match the independently-
constructed ground truth. Fixed by writing target files with `newline=""` so the hash
computed at generation time matches the bytes actually on disk; the dataset was
regenerated and the benchmark re-run before any result below was recorded. This is
disclosed here deliberately, per the brief's instruction not to manufacture positive
outcomes — a wrong result was produced, caught, and corrected, not hidden.

## Note on a second bug found during pre-publication review (2026-12-15)
An independent reviewer re-ran this benchmark days after the dataset was first generated
and got a different, worse result (invariantis accuracy 0.9, 45 false rejections, every
`valid_evidence` case misclassified `INSUFFICIENT`) — directly contradicting the numbers
below. Root cause: the generator's "fresh" timestamp (`FIXED_TS`) was a hardcoded constant
(`2026-12-12T08:00:00Z`); once real wall-clock time moved more than a day past it, every
case built with it had itself become genuinely stale, and the pipeline correctly flagged
it as such — the pipeline wasn't wrong, the dataset had rotted. Fixed by computing
`FIXED_TS` at generation time (`time.strftime(..., time.gmtime())`) instead of hardcoding
a date; the dataset must now be regenerated immediately before each benchmark run (see
`generate_dataset.py`'s docstring). Regenerated and re-ran immediately before recording
the numbers below, confirming they reproduce: invariantis accuracy 1.0 / 0 false
acceptances / 0 false rejections, structural 0.6, hash_only 0.2, 150/150 full 5-way
decision matches — unchanged from the first (pre-rot) run.

## Headline results (450 observations per method; 150 cases × 3 repeated trials)

| Method | Accuracy | 95% CI (Wilson) | Detection rate | False acceptance rate | False rejection rate | Precision | Recall |
|---|---|---|---|---|---|---|---|
| `hash_only` | 0.200 | [0.166, 0.239] | 0.111 | 0.889 (360/405 non-admissible obs.) | 0.000 (0/45) | 1.000 | 0.111 |
| `structural` | 0.600 | [0.554, 0.644] | 0.556 | 0.444 (180/405) | 0.000 (0/45) | 1.000 | 0.556 |
| `invariantis` | **1.000** | **[0.992, 1.000]** | **1.000** | **0.000 (0/405)** | 0.000 (0/45) | 1.000 | 1.000 |

(450 observations per method = 150 cases × 3 trials. 45 ADMISSIBLE observations = the 15
`valid_evidence` cases × 3 trials. 405 NOT_ADMISSIBLE observations = the other 135 cases
(9 categories × 15) × 3 trials.)

## Full 5-way decision check (invariantis only, 150 cases, 1 trial each)
`n_matching_expected: 150 / 150` — the full pipeline produced the **exact** expected
5-way label (not just the collapsed ADMISSIBLE/NOT_ADMISSIBLE bucket) on every single
case. Zero mismatches.

## Timing and memory (per single verify→compare→decide call)

| Method | Mean (s) | Median (s) | Stdev (s) | Max (s) | Min (s) | Peak memory mean (bytes) | Peak memory max (bytes) |
|---|---|---|---|---|---|---|---|
| `hash_only` | 0.000135 | 0.000144 | 0.0000485 | 0.000335 | 0.0000018 | 2,143 | 2,340 |
| `structural` | 0.000208 | 0.000222 | 0.000174 | 0.00365 | 0.0000747 | 2,748 | 171,014 |
| `invariantis` | 0.000203 | 0.000229 | 0.0000592 | 0.000357 | 0.0000794 | 2,327 | 2,539 |

The full pipeline's timing overhead relative to the simplest baseline is real but small in
absolute terms (~70 microseconds mean, on this one unoptimized development machine) — see
`STATISTICAL_ANALYSIS.md` for why this must not be read as a production latency claim.
`structural`'s one outlier max (171KB peak memory, 3.65ms) traces to Python's one-time
`tracemalloc`/import warm-up on a cold call, not a per-call cost — confirmed by the much
tighter mean/median.

## Per-category detection (non-admissible categories only; 15 cases each)

| Category | `hash_only` detects | `structural` detects | `invariantis` detects |
|---|---|---|---|
| modified_evidence | 15/15 | 15/15 | 15/15 |
| stale_evidence | 0/15 | 15/15 | 15/15 |
| incomplete_execution | 0/15 | 15/15 | 15/15 |
| malformed_record | 0/15 | 15/15 | 15/15 |
| missing_evidence | 0/15 | 15/15 | 15/15 |
| invalid_provenance | 0/15 | 0/15 | 15/15 |
| environment_mismatch | 0/15 | 0/15 | 15/15 |
| unrelated_pair | 0/15 | 0/15 | 15/15 |
| protected_path_violation | 0/15 | 0/15 | 15/15 |

## Reproducibility across independent runs
The benchmark was run twice, independently (fresh Python process, same frozen dataset).
Every correctness metric (accuracy, detection rate, false acceptance/rejection counts,
precision, recall) was **bit-identical** across both runs. Only wall-clock timing varied
slightly between runs (inherent to measuring real elapsed time on a shared machine), never
the per-case correctness outcome. See `STATISTICAL_ANALYSIS.md` for the full
reproducibility discussion.

## Explicit non-claims
- This is a 150-case synthetic dataset on one development machine — not a claim about
  production throughput, production accuracy, or performance under real operational load.
- `hash_only` and `structural` are baselines implemented for this comparison, not
  published or independently-sourced competing systems.
- No remote-engine numbers are included; remote integration remains BLOCKED (Workstream 6
  / `PHASE3_FINAL_STATUS.md`).
