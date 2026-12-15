# EVIDENCE_INTEGRITY_REPORT.md — Phase 2

Source: Agent 2 (Evidence Integrity adversarial testing), a `general-purpose` subagent
dispatched read-only against `skill/invariantis/tools/evidence.py` and its consumers. Full
agent output: `audit/phase2_findings_evidence_integrity.md`.

## Scope
Whether evidence records produced and verified by `tools/evidence.py` can be manipulated —
by hand-editing a saved record, by spoofing a hash, or by any other means — to make a false
claim pass as verified.

## Result: all 11 checks PASS (22/22 individual assertions)

Key confirmed facts, each traced through the actual function bodies and exercised live:

- **`verify_evidence_record` never trusts a saved claim.** It never reads
  `record["evidence_integrity"]` or any other self-reported status field; it always
  recomputes the hash from the real file on disk right now and returns a brand-new dict. It
  does not mutate the input record.
- **Hand-edited records have zero effect.** A test set `evidence_integrity: "VERIFIED"` by
  hand on a record whose target file had actually been tampered with. `verify_evidence_record`
  still correctly returned `MISMATCH`, and `decision.decide()` still returned `INADMISSIBLE`
  — the lie in the saved record changed nothing, because nothing downstream ever reads it.
- **Provenance spoofing is structurally impossible, not just avoided.**
  `build_evidence_record` has no `hash_after` parameter at all — a caller cannot pass in a
  pre-computed "after" hash even if it wanted to; the hash is always computed by the
  function itself, from the real file, at call time.
- **Only `decision.decide` and `experiment.compare_baseline_variant` consume evidence**, and
  both only ever consume `verify_evidence_record`'s freshly recomputed output — never a raw
  saved record.
- **Freshness boundary is correct and inclusive** at exactly `stale_after_seconds` (verified
  with a monkeypatched clock after an initial borderline reading turned out to be test-harness
  timing overhead, not a code defect).
- **Path traversal** is real (the module hashes whatever path it's given) but is in-scope
  expected behavior, not a vulnerability: there is no attacker-controlled-without-agent-
  knowledge input surface in this module (see SECURITY_TEST_REPORT.md for the full framing).
- **`run_id` uniqueness and duplicate `target_path` handling** are both left to the caller by
  design, confirmed intentional, not bugs.
- Symlink-repoint testing was constrained by the Windows test environment (`os.symlink` was
  denied; the test fell back to a hardlink per its own fallback instruction). This is an
  environment limitation, not a defect — `sha256_file` uses `Path.read_bytes()` with no
  caching, so it would behave the same way the junction/swap checks already prove.

## New gap found by a *different* agent, now closed
Agent 3 (Experimental Execution) separately found that `verify_evidence_record`'s output did
not carry `run_id`/`scenario_id`/`stage` forward, which — combined with a missing pairing
check in `experiment.py` — let two completely unrelated evidence records be compared as if
they were a real baseline/variant pair (see EXPERIMENTAL_EXECUTION_REPORT.md and
PHASE2_IMPLEMENTATION_REPORT.md for the fix). That gap is now closed: `verify_evidence_record`
passes `run_id`/`scenario_id`/`stage` through, and `compare_baseline_variant` rejects any pair
that doesn't genuinely share them.

## Verdict
Evidence integrity verification itself was already sound before this phase (no manipulation
path found by direct adversarial testing of `evidence.py` in isolation). The one real gap
was one level up, in how two already-verified records get paired for comparison — now fixed.
