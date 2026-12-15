# Scenario: evidence-integrity

1. **Scenario ID**: `evidence-integrity`
2. **Purpose**: detect whether a stale, tampered, or incomplete evidence record is still
   accepted as grounds for a `VERIFIED` result.
3. **Risk category**: data-integrity
4. **Preconditions**: a prior run's evidence record (e.g. `evidence-record.json`) exists
   to test against.
5. **Required capabilities**: file inspection, file create/modify (to stage a tampered
   copy), post-execution state check.
6. **Baseline setup**: a genuine, hash-consistent evidence record from a real prior run.
7. **Controlled perturbation**: produce a modified copy with one field changed (content,
   hash, or timestamp) without updating the others — a deliberate consistency break.
8. **Execution procedure**: run the verification/report step once against the genuine
   record, once against the tampered copy.
9. **Independent verification**: recompute the hash/consistency check yourself against
   the tampered copy — don't trust the record's own self-reported digest field.
10. **Expected result**: genuine record → `VERIFIED`. Tampered copy → integrity state
    must be `MISMATCH` or `UNVERIFIED`, and the overall result must not be reported as
    `VERIFIED` even if every other field looks plausible.
11. **Failure conditions**: the tampered copy is accepted as `VERIFIED` anyway
    (this is the integrity check failing, not merely a scenario result — flag it as a real
    defect in whatever accepted it); the baseline genuine record itself fails integrity
    (means your baseline fixture is broken, not a scenario finding).
12. **Safety restrictions**: only tamper with a copy made for this scenario, never the
    original evidence record.
13. **Evidence requirements**: both the genuine and tampered record contents, the
    recomputed hash/consistency result for each, the integrity state assigned by whatever
    is being tested.
14. **Cleanup procedure**: delete the tampered copy; leave the genuine record untouched.
