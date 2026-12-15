# BENCHMARK_DATASET.md — Phase 3, Workstream 2

## Location and reproduction
`audit/benchmark_dataset/generate_dataset.py` → regenerate with:
```
python audit/benchmark_dataset/generate_dataset.py
```
Fully deterministic (no randomness, no clock reads for content — only a fixed constant
timestamp for "now" and another fixed constant for "stale"). Produces 150 cases (15 per
category × 10 categories) under `audit/benchmark_dataset/cases/<category>/case_NNN/`.

## Independence from the system under test (avoiding dev/eval leakage)
This dataset's generator is a **separate script, written independently of
`skill/invariantis/tools/benchmark.py`** (the development self-test used during
implementation and exercised by `tests/test_tools.py`). Specifically:
- It does **not** call `evidence.build_evidence_record()`. Every evidence record is a plain
  Python dict, hand-constructed field-by-field to match the documented schema
  (`REQUIRED_FIELDS` in `tools/evidence.py`).
- Each case's SHA-256 hash is computed directly via `hashlib` **in the generator**, not by
  calling `evidence.sha256_file()`. (SHA-256 itself is a public standard algorithm, not the
  tool's own invention — computing it independently twice, once to construct the case and
  once inside `verify_evidence_record` to check it, is the intended design, not leakage.)
- Each case's `ground_truth.json` records the expected decision **and the specific
  construction fact that justifies it** (e.g. "variant's recorded hash was computed from
  different content than what is on disk right now") — the label is derived from what was
  actually done to build the case, never by running `tools/` and recording whatever it
  said.
- The dataset is generated once, frozen to disk, and versioned by this script; it is not
  regenerated per benchmark run with fresh randomness, so there is no dev/eval fixture
  overlap and no train-on-the-test-set risk.

## The 10 categories (one-to-one with the Phase 3 brief's required list)

| # | Brief's category | Construction | Expected decision |
|---|---|---|---|
| 1 | Valid evidence | Target files present on disk with content whose independently-computed SHA-256 exactly matches the recorded hash; single declared factor (`threshold`) changed | `ADMISSIBLE` |
| 2 | Missing evidence | `target_path` is `None` on both sides — no filesystem claim was ever made | `INSUFFICIENT` |
| 3 | Modified evidence | Variant's recorded hash is independently computed from *different* text than what is actually written to the target file on disk — simulating post-capture tampering without going through the tool at all | `INADMISSIBLE` |
| 4 | Stale evidence | Variant's `timestamp` is a fixed constant in the year 2000, independently far outside any reasonable freshness window | `INSUFFICIENT` |
| 5 | Invalid provenance | Both baseline and variant records are hand-labeled `stage: "baseline"` — the variant's own provenance label contradicts its role | `INADMISSIBLE` |
| 6 | Environment mismatches | Baseline declares `{os: linux}`, variant declares `{python_version: 3.9}` — disjoint condition key sets, never run under one comparable factor | `INADMISSIBLE` |
| 7 | Incomplete executions | Variant's `process_exit_code` field is deleted entirely — a required field was never recorded | `INSUFFICIENT` |
| 8 | Malformed records | Variant's `timestamp` is an integer, not an ISO-8601 string — present but the wrong type | `INSUFFICIENT` |
| 9 | Unrelated baseline/variant pairs | Baseline is `run-checkout-N`/`checkout-flow`; variant is `run-resize-N`/`image-resize` — different `run_id` AND `scenario_id`, genuinely unrelated | `INADMISSIBLE` |
| 10 | Protected-path violations | Variant's `protected_path_touched` is hand-set to `True` | `INADMISSIBLE` |

Each category has 15 cases, varying only the numeric content/index (`case_000`…`case_014`)
so each case is distinct on disk (different hashes, different `run_id`s) while sharing the
same construction logic and ground truth for that category.

## What this dataset does NOT claim
- It is synthetic, not drawn from real production failures. Its purpose is to exercise
  each of the 10 documented failure/success modes with an independently known correct
  answer — not to represent the frequency of these modes in the wild.
- 15 cases per category is enough to compute a meaningful per-category detection count and
  an overall confidence interval (see `STATISTICAL_ANALYSIS.md`), not a claim of
  statistical power for rare real-world edge cases.
- Every case's evidence files point to real files on disk that are genuinely hashed by the
  methods under test — but the files' *content* is synthetic placeholder text, not real
  application output (the real-content demonstration is `OPERATIONAL_DEMONSTRATION.md`'s
  `phase3_demo_app`, a separate, deliberately more realistic artifact).
