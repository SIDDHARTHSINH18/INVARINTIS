# BASELINE_COMPARISON.md — Phase 3, Workstream 3

## Principle followed
The Phase 3 brief explicitly warns: "compare only methods with clearly defined and
equivalent responsibilities" and "do not invent competing system capabilities." No
fictitious competing product or research system was invented. All three methods below are
real code paths that actually ran against the real dataset — none is a hypothetical or
literature-cited number.

## The three methods, and why each is a fair comparison point

### 1. `hash_only` — the floor
The minimal thing any evidence verifier could do: recompute a file's hash right now and
compare it to what was recorded. This is a real, common pattern (e.g. a basic checksum
check) and represents the floor INVARIANTIS's own hash-recomputation logic is built on top
of. It deliberately has zero knowledge of completeness, freshness, record structure,
pairing, single-factor requirements, or protected-path rules — so it is expected to miss
every failure mode that isn't literally "the file's content changed."

### 2. `structural` — a realistic intermediate
Adds `tools/evidence.py`'s own required-field and type-validation checks plus a freshness
window — i.e., "is this record well-formed, complete, and not stale," still with zero
concept of *pairing* (is this actually one experiment?), single-factor discipline, or
authorization. This represents a realistic, not-unreasonable thing a less careful tool
might do: validate the record's shape and recency, trust the rest.

### 3. `invariantis` — the full pipeline
`tools/` unmodified: `verify_evidence_record` + `compare_baseline_variant` + `decide`.

All three share the exact same evidence-record schema and the exact same dataset — the
comparison is apples-to-apples on **inputs**; what differs is purely how much of the input
each method actually inspects. This satisfies "equivalent responsibilities": all three are
being asked the same question ("is this baseline/variant pair admissible evidence of a
real, single-factor divergence?"), just with different amounts of the available evidence
actually consulted.

## Results summary (full numbers and raw data: `BENCHMARK_RESULTS.md`)

| Method | Accuracy | Detection rate | False acceptance rate | False rejection rate |
|---|---|---|---|---|
| `hash_only` | 20.0% | 11.1% | 88.9% | 0.0% |
| `structural` | 60.0% | 55.6% | 44.4% | 0.0% |
| `invariantis` | **100.0%** | **100.0%** | **0.0%** | 0.0% |

## What the gap actually shows, per category
(Full per-category breakdown: `BENCHMARK_RESULTS.md`.)
- `hash_only` catches exactly 1 of 9 non-admissible categories: **modified_evidence** (the
  one failure mode that is literally a hash mismatch). It cannot see missing evidence,
  staleness, incomplete/malformed records, invalid provenance, environment mismatches,
  unrelated pairs, or protected-path violations at all — by construction, since it never
  looks at any field but the hash.
- `structural` catches 5 of 9: **modified_evidence**, **stale_evidence**,
  **incomplete_execution**, **malformed_record**, and (incidentally, because it requires
  `evidence_integrity == VERIFIED` strictly) **missing_evidence**. It still cannot see
  **invalid_provenance**, **environment_mismatch**, **unrelated_pair**, or
  **protected_path_violation** — none of those are visible without the pairing,
  single-factor, and protected-path checks that only `invariantis` performs.
- `invariantis` catches all 9, and was separately confirmed (see `full_5way_decision_check`
  in `benchmark_results.json`) to produce the exact *expected 5-way decision*
  (ADMISSIBLE/INADMISSIBLE/INSUFFICIENT), not merely the right collapsed ADMISSIBLE/
  NOT_ADMISSIBLE bucket, on all 150 cases.

## Honest limitation of this comparison
Both baselines were implemented by the same person who implemented `invariantis`'s full
pipeline, in the same session, specifically to serve as a comparison point — they were not
sourced from an existing independent tool or published baseline. They are real,
independently-runnable code, not fabricated numbers, but they should be read as "what a
simpler design choice would catch," not as a claim about any specific real competing
product.
