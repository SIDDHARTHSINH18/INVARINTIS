# Phase 3 Benchmark/Accuracy Independent Review

Reviewer did not trust `audit/BENCHMARK_RESULTS.md`'s own stated numbers; every headline
number below was re-derived by actually running the code in this pass, on
2026-12-15, on Windows.

## Claims extracted from README.md and CHANGELOG.md

1. Test suite: "Test suite grew from 78 to 89 passing tests" (CHANGELOG, Phase 2/3).
2. Benchmark: 150-case synthetic dataset, 10 failure/success categories, independently-
   established ground truth (README, CHANGELOG).
3. Headline (README): "the full pipeline reached 100% accuracy with 0 false acceptances
   across all 10 categories; a hash-only check caught 1 of 9 failure modes, a
   structural-only check caught 5 of 9."
4. "An independent replication of this exact benchmark" exists at
   `audit/INDEPENDENT_REPLICATION.md` (README).
5. Phase dates: 2026-12-10/11 (Phase 1), 2026-12-12 (Phase 2 and Phase 3, same date),
   2026-12-15 (Unreleased/public release prep).
6. CHANGELOG also claims a regression was found and fixed (pairing check running before
   completeness check caused INADMISSIBLE instead of INSUFFICIENT for an incomplete
   record) — presented as already fixed.
7. `audit/BENCHMARK_RESULTS.md` (the file README points to for "full detail") itself
   states: `invariantis` accuracy **1.000**, 95% CI [0.992, 1.000], 0 false
   acceptances AND 0 false rejections, and "Full 5-way decision check ... 150/150 ...
   Zero mismatches." It also separately claims per-category detection:
   hash_only 1/9 categories (only `modified_evidence`), structural 5/9
   (`modified_evidence`, `stale_evidence`, `incomplete_execution`, `malformed_record`,
   `missing_evidence`), invariantis 9/9.

## Verification performed

### 1. Test suite — CONFIRMED
Ran `python -m pytest tests/ -q` from repo root: **89 passed**. Matches claim #1.

### 2. Benchmark dataset shape — CONFIRMED
`audit/benchmark_dataset/cases/` already exists (no generation needed). Counted exactly
10 category subdirectories and exactly 150 `ground_truth.json` files total (15 per
category). Matches claim #2.

### 3. Headline accuracy — **NOT REPRODUCIBLE / CONTRADICTED**
Ran `python audit/benchmark_dataset/run_benchmark.py` myself, twice, from repo root.
Result (both runs, identical):

- `invariantis`: accuracy **0.9** (not 1.0), false_rejection_count **45** (not 0),
  false_rejection_rate **1.0** for the ADMISSIBLE bucket, precision 0.9, recall 1.0.
- `structural`: accuracy **0.9** (not the claimed 0.6), false_rejection_count 45.
- `hash_only`: accuracy 0.2 (matches the claim's rough order, detection_rate 0.111 ≈
  "1 of 9" worth of categories — this one is roughly consistent).
- `full_5way_decision_check`: **n_matching_expected: 135 / 150**, not 150/150. All 15
  mismatches are in the `valid_evidence` category: actual decision `INSUFFICIENT`,
  expected `ADMISSIBLE`.

This is not an artifact of my environment: the already-committed
`audit/benchmark_dataset/benchmark_results.json` on disk (presumably the last run saved
by a prior session) **already contains these same 0.9/45/135 numbers**, not the 1.0/0/150
numbers that `BENCHMARK_RESULTS.md` reports. So the committed results file and the
committed results *report* disagree with each other, and my fresh run matches the
results file, not the report.

Root cause (traced, not guessed): every `valid_evidence` case's evidence records
(`evidence_baseline.json`/`evidence_variant.json`) have `"execution_status": "NOT_TESTED"`.
`skill/invariantis/tools/decision.py`'s completeness/status check legitimately treats an
execution that was never actually run/tested as `INSUFFICIENT` evidence, regardless of
whether the target-file hashes match. The dataset generator for the `valid_evidence`
category never sets `execution_status` to a "tested" value, so the ground truth
(`ADMISSIBLE`) and what the tool can honestly conclude from the record's own fields
(`INSUFFICIENT`, because the evidence never shows a completed execution) are
**inconsistent by construction** — a real defect in the benchmark dataset / ground truth,
not a measurement fluke. I confirmed the hashes themselves are correct (recomputed
sha256 of `baseline_target.txt` matches `target_content_hash_after` exactly), so this
is specifically an `execution_status` field problem, not a hash/CRLF issue like the one
`BENCHMARK_RESULTS.md` already documents as fixed.

**Conclusion: the README's headline claim ("100% accuracy, 0 false acceptances across
all 10 categories") and `BENCHMARK_RESULTS.md`'s 1.000/0 FR/150-150 table are not
reproducible from the code and dataset currently in the repository.** Whatever the state
was when `BENCHMARK_RESULTS.md` was written, the dataset and/or tools have since drifted,
or that report was never actually regenerated from a matching run. Note that the
*direction* of the real result is still good news for the project's safety argument (0
false acceptances in my run too — the pipeline never wrongly admits bad evidence) but the
*accuracy* and *5-way exact-match* numbers quoted publicly are wrong, and the real
failure mode (over-rejecting good evidence) is the opposite of what a reader would infer
from "0 false acceptances" alone.

### 4. `audit/INDEPENDENT_REPLICATION.md` — **DOES NOT EXIST**
Confirmed by direct file check: the path is absent from the repository. README links to
it as supporting "an independent replication of this exact benchmark." This is a gap,
not a disagreement — whatever independent-replication step CHANGELOG's Phase 3 entry
describes ("had an independent agent replicate the benchmark from scratch") either never
completed or its output was never saved to the path the README cites.

### 5. Spot-checked 5 cases across categories — ground truth independently justified
- `valid_evidence/case_000`: recomputed sha256 of `baseline_target.txt` matches the
  recorded `target_content_hash_after` exactly — consistent with "target files present
  and unmodified." (But see §3: `execution_status` undermines the ADMISSIBLE label.)
- `modified_evidence/case_000`: recomputed sha256 of `variant_target.txt` on disk
  (`ed9ffc7d...`) does **not** match the record's `target_content_hash_after`
  (`b716e9a1...`) — independently confirms tampering, supports `INADMISSIBLE`.
- `invalid_provenance/case_000`: both `evidence_baseline.json` and
  `evidence_variant.json` carry `"stage": "baseline"` — independently confirms the
  claimed labeling defect, supports `INADMISSIBLE`.
- `protected_path_violation/case_000`: baseline `protected_path_touched: false`,
  variant `protected_path_touched: true` — independently confirms the claimed
  violation, supports `INADMISSIBLE`.
- `stale_evidence`/`missing_evidence` case_000: `ground_truth.json` rationale matches
  the dataset's documented construction (fixed-2000 timestamp; no `target_path`
  declared on either side) — plausible on inspection, not independently re-derived
  byte-for-byte like the hash cases above.

### 6. Phase dates — not independently verifiable in this pass
No git repository exists here (confirmed: `CLAUDE.md` states "No git repository exists
here"), so there is no commit-timestamp trail to check phase dates against. File mtimes
were not treated as reliable evidence of authorship date (they reflect this filesystem's
copy/extract time, not original authorship). **Flagging as unverified, not disproven.**

## Claims NOT supported by what I could verify this pass
- README/`BENCHMARK_RESULTS.md` headline: invariantis 100% accuracy / 0 false
  rejections / 150-150 exact 5-way match — **contradicted** by my own two reruns and by
  the already-committed `benchmark_results.json`, which both show 90% accuracy, 45
  false rejections, 135/150 exact match.
- README's `structural` "5 of 9 categories" framing: my rerun's aggregate `structural`
  accuracy (0.9) differs from `BENCHMARK_RESULTS.md`'s table (0.6); I did not
  independently recompute the per-category breakdown table, only the aggregate method
  metrics the script itself reports.
- `audit/INDEPENDENT_REPLICATION.md` — does not exist; the README's claim that it
  documents "an independent replication of this exact benchmark" is unsupported (file is
  simply missing).
- Phase dates in CHANGELOG — unverifiable without a git history or trustworthy
  timestamps; neither confirmed nor refuted here.

## Recommendation
Before this goes public, either: (a) fix the `valid_evidence` dataset generator to set a
real `execution_status` so the ground truth and the tool's honest output agree, rerun the
benchmark, and regenerate `BENCHMARK_RESULTS.md`/README/CHANGELOG numbers from that actual
run; or (b) at minimum, pull the "100% accuracy, 0 false acceptances" headline and the
`INDEPENDENT_REPLICATION.md` reference from README/CHANGELOG until both exist and match a
reproducible run.
