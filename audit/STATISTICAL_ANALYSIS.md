# STATISTICAL_ANALYSIS.md — Phase 3

## Sample size
150 cases (15 per category × 10 categories), 3 repeated trials each = 450 observations per
method. This is the full size of the frozen dataset documented in `BENCHMARK_DATASET.md` —
no subsampling.

## Confidence intervals (Wilson score, 95%, n=450 per method)
Computed directly from each method's observed accuracy (correct/total out of 450):

| Method | Accuracy | 95% CI |
|---|---|---|
| `hash_only` | 0.200 | [0.166, 0.239] |
| `structural` | 0.600 | [0.554, 0.644] |
| `invariantis` | 1.000 | [0.992, 1.000] |

Wilson intervals were used rather than the normal approximation because `invariantis`'s
accuracy sits at the boundary (1.000), where a normal-approximation interval would
collapse to a single point and misstate the actual uncertainty; Wilson remains well-behaved
there. Even at the upper end of uncertainty, the three methods' intervals do not overlap —
the ranking (`invariantis` > `structural` > `hash_only`) is not an artifact of sample noise
on this dataset.

## Why correctness does not vary across repeated trials (and why that's expected, not
suspicious)
`run_benchmark.py` runs 3 trials per case, and the **three trials produced identical
correctness results every time** for every method. This is expected: nothing in
`tools/evidence.py`, `experiment.py`, or `decision.py` reads the system clock, randomness,
or any other non-deterministic input when run against a fixed, frozen dataset with fixed
timestamps — there is no source of trial-to-trial variation for correctness to vary on. The
repeated trials instead served two purposes that *did* produce real variation:
1. **Reproducibility confirmation** — the pipeline genuinely gives the same answer every
   time on the same input, which is itself a property worth confirming, not assuming.
2. **Timing/memory measurement** — wall-clock time and peak memory do vary slightly trial
   to trial (OS scheduling, cache effects), which is why those are reported as
   mean/median/stdev/max/min rather than a single number.

## Reproducibility across independent process runs
The entire benchmark was additionally re-run as a second, fully independent process
invocation (fresh Python interpreter, same frozen dataset on disk). Every correctness
metric — accuracy, detection rate, false acceptance count, false rejection count,
precision, recall, and the full 5-way decision check — was **bit-identical** between the
two runs. Only timing numbers (inherently measuring real elapsed wall-clock time) differed,
by a small amount consistent with normal OS/process scheduling noise. This is the strongest
reproducibility evidence available short of running on a second physical machine, which
this environment does not have.

## Measurement conditions (honest disclosure, not a controlled lab)
- Single Windows development machine, Python 3.14.7, no dedicated benchmarking hardware, no
  process isolation from other work happening on the same machine during the run.
- Timing numbers are in the microsecond-to-low-millisecond range for all three methods —
  at this scale, OS scheduling jitter is a meaningful fraction of the signal, which is
  exactly why `stdev` is reported rather than only a mean.
- No warm-up/JIT effects apply (CPython has no JIT in this configuration), but Python
  import caching means the very first call to each method in a process is typically slower
  than subsequent calls; `structural`'s one 171KB/3.65ms outlier (see
  `BENCHMARK_RESULTS.md`) is consistent with this rather than a per-call cost.

## Explicit limitations
- **150 cases is enough to establish non-overlapping confidence intervals for this specific
  dataset, not a claim about real-world failure-mode frequency.** A production environment
  may encounter these 10 categories at completely different relative rates, or encounter
  failure modes this dataset does not model at all.
- **No statistical claim is made about the remote MIRAGE engine**, which was not
  benchmarked (BLOCKED; see `PHASE3_FINAL_STATUS.md`).
- **The two baseline methods were authored specifically for this comparison** by the same
  implementer, in the same session — see `BASELINE_COMPARISON.md`'s own limitation note.
- **Timing/memory numbers are from one unoptimized development machine** and must not be
  read as latency/throughput guidance for any deployment.
- This dataset was deliberately constructed so that each category has exactly one
  independently-known-correct answer (a designed experiment, not an observational sample)
  — it measures whether the pipeline correctly classifies each documented failure mode when
  it occurs, not the base rate at which these failure modes occur.
