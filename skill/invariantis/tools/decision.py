"""Evidence-admissibility decision for a local baseline/variant run.

This is a deliberately different, narrower vocabulary from:
- the core 7-value execution_status table in references/methodology.md — that
  classifies one run's outcome, not a decision about the evidence itself;
- the remote service's own `release_assurance_decision` enum
  (READY_FOR_VERIFIED_PROFILES / CONDITIONAL_RELEASE / BLOCKED /
  INSUFFICIENT_EVIDENCE, in invariantis_mcp/schemas.py) — that is the private
  MIRAGE engine's own decision about its own simulated scenario runs, never
  produced by this local module.

ADMISSIBLE / INADMISSIBLE / INSUFFICIENT / BLOCKED / INCONCLUSIVE below apply
only to evidence this local tooling collected and verified itself. Never
write one of these into an execution_status or release_assurance_decision
field, and vice versa.
"""
from __future__ import annotations

from . import evidence

DECISIONS = ["ADMISSIBLE", "INADMISSIBLE", "INSUFFICIENT", "BLOCKED", "INCONCLUSIVE"]


def decide(*, baseline_verified: dict, variant_verified: dict, comparison: dict,
           blocker: str | None = None) -> dict:
    """Apply the priority-ordered rules below; first match wins. Returns
    {"decision": one of DECISIONS, "reasons": [str, ...], "timestamp": str}.
    `timestamp` (evidence.now_iso()) records when this decision was made, so a
    later revise_decision() call can require newer evidence before changing it.

    1. BLOCKED      - an external dependency (declared via `blocker`, e.g. "the
                      remote service is unreachable") prevented verification
                      from completing at all. Checked first: nothing below can
                      override a declared blocker.
    2. INADMISSIBLE - any evidence integrity check came back MISMATCH
                      (tampering, or a claimed artifact that no longer exists
                      as claimed), the single-factor requirement was
                      violated, the baseline/variant records aren't actually a
                      real paired run of the same experiment
                      (paired_run_consistent=False — added after the Phase 2
                      Experimental Execution audit showed two unrelated
                      records could otherwise reach ADMISSIBLE), or either
                      side's evidence shows protected_path_touched is exactly
                      True (an unauthorized operation actually happened — a
                      strict `is True` check, not a truthy check, after the
                      Phase 2 Core Engineering audit found a string value
                      like "false" was previously truthy and produced a
                      wrong decision). A defined requirement was actively
                      broken.
    3. INSUFFICIENT - evidence is incomplete, stale, or never reached
                      VERIFIED (and never reached MISMATCH either) — the
                      evidence doesn't support any conclusion, but nothing was
                      caught actively violating a requirement.
    4. INCONCLUSIVE - all evidence VERIFIED, complete, fresh, single-factor
                      respected, but the comparison itself didn't produce a
                      determinate divergence/no-divergence result.
    5. ADMISSIBLE   - all of the above cleared and the comparison produced a
                      determinate result.
    """
    for name, val in (("baseline_verified", baseline_verified), ("variant_verified", variant_verified),
                      ("comparison", comparison)):
        if not isinstance(val, dict):
            raise TypeError(f"{name} must be a dict (from verify_evidence_record/"
                             f"compare_baseline_variant), got {type(val).__name__}")

    if blocker:
        return {"decision": "BLOCKED", "reasons": [blocker], "timestamp": evidence.now_iso()}

    integrities = {baseline_verified.get("evidence_integrity"), variant_verified.get("evidence_integrity")}

    reasons = []
    if "MISMATCH" in integrities:
        reasons.append("at least one evidence record failed integrity verification (MISMATCH)")
    if comparison.get("paired_run_consistent") is False:
        # Checked before single_factor_respected: experiment.py's pairing-failure return
        # also sets single_factor_respected=False with this same reason, so checking both
        # would otherwise duplicate the identical string in `reasons` (found by the
        # independent Phase 2 end-to-end tester).
        reasons.append(comparison.get("reason") or "baseline/variant are not a consistent paired run")
    elif comparison.get("single_factor_respected") is False:
        reasons.append(comparison.get("reason") or "single-factor requirement violated")
    if baseline_verified.get("protected_path_touched") is True or variant_verified.get("protected_path_touched") is True:
        reasons.append("a protected path was touched during execution (POLICY_VIOLATION_DETECTED)")
    if reasons:
        return {"decision": "INADMISSIBLE", "reasons": reasons, "timestamp": evidence.now_iso()}

    incomplete = not (baseline_verified.get("complete") and variant_verified.get("complete"))
    stale = not (baseline_verified.get("fresh", False) and variant_verified.get("fresh", False))
    unverified = "UNVERIFIED" in integrities

    reasons = []
    if incomplete:
        reasons.append("baseline and/or variant evidence record is missing required fields")
    if stale:
        reasons.append("baseline and/or variant evidence is stale or has no usable timestamp")
    if unverified:
        reasons.append("baseline and/or variant evidence integrity could not be confirmed (UNVERIFIED)")
    if reasons:
        return {"decision": "INSUFFICIENT", "reasons": reasons, "timestamp": evidence.now_iso()}

    if comparison.get("divergence_detected") is None:
        return {"decision": "INCONCLUSIVE",
                "reasons": ["comparison did not produce a determinate divergence result"],
                "timestamp": evidence.now_iso()}

    return {"decision": "ADMISSIBLE",
            "reasons": [f"divergence_detected={comparison['divergence_detected']}; both evidence "
                        "sets VERIFIED, complete, fresh, single factor respected"],
            "timestamp": evidence.now_iso()}


def revise_decision(previous_decision: dict, new_comparison: dict, new_evidence_timestamp: str) -> dict:
    """Guard against silently revising a decision to a different verdict without
    new evidence. Raises ValueError if new_comparison['decision'] differs from
    previous_decision['decision'] and new_evidence_timestamp is not strictly
    newer than previous_decision['timestamp']. A same-verdict confirmation is
    always allowed.
    """
    new_value = new_comparison.get("decision")
    old_value = previous_decision.get("decision")
    if new_value == old_value:
        return new_comparison

    old_timestamp = previous_decision.get("timestamp")
    if not old_timestamp:
        raise ValueError(
            "cannot revise decision: previous_decision has no timestamp to compare "
            "against (it predates timestamped decisions); re-run decide() to get one")
    if not new_evidence_timestamp or new_evidence_timestamp <= old_timestamp:
        raise ValueError(
            f"refusing to revise decision from {old_value!r} to {new_value!r}: "
            f"new_evidence_timestamp={new_evidence_timestamp!r} is not strictly newer than "
            f"previous_decision's timestamp={old_timestamp!r}")
    return new_comparison
