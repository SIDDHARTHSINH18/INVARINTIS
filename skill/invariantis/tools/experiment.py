"""Baseline/variant comparison: enforce the single-factor-perturbation rule
(methodology.md) AND that the two sides are actually a real paired run of the
same experiment, not two unrelated evidence records that happen to be passed
in together. The latter check was added after the Phase 2 Experimental
Execution audit confirmed, with a live test, that two genuinely unrelated
evidence records (different run_id, different scenario_id, unrelated
content) could previously be compared and reach ADMISSIBLE — a real gap,
not a theoretical one.
"""
from __future__ import annotations

from typing import Any


def compare_baseline_variant(
    baseline_conditions: dict[str, Any], variant_conditions: dict[str, Any],
    baseline_verified: dict, variant_verified: dict,
    declared_changes: list[str] | None = None,
) -> dict:
    """baseline_conditions/variant_conditions: flat dicts of declared
    experimental conditions (e.g. {"timeout_seconds": 30}). Their key sets
    must match; at most one value may differ, or this is reported as a
    single-factor violation instead of silently comparing anyway.

    baseline_verified/variant_verified: the dicts verify_evidence_record
    returned for each side. Must share the same run_id and scenario_id, and
    have stage == "baseline"/"variant" respectively — otherwise this is NOT
    a valid paired experiment and is reported as such (`paired_run_consistent:
    False`) rather than silently compared as if it were one. A record with
    no run_id/scenario_id at all (e.g. because it was incomplete or
    malformed — see evidence.verify_evidence_record) can never be reported
    as consistent, since there's nothing to confirm it against.

    declared_changes: optional precommitment — field names the caller
    declared, BEFORE execution, that the variant is expected to change
    relative to baseline. When given, the actual observed differences must
    match this set exactly; any extra observed difference is reported as an
    undeclared (multi-factor) change and single_factor_respected is False,
    even if the diff alone has at most one changed key. When omitted, falls
    back to the diff-only inference below (unchanged, for backward
    compatibility).

    The pairing check only runs once BOTH sides are `complete` (passed
    evidence.verify_evidence_record's own required-fields/type checks).
    Found necessary while building the Phase 3 benchmark dataset: an
    incomplete record (e.g. a missing field) also has no run_id to check,
    which previously made the pairing check fire INADMISSIBLE even for a
    plain incompleteness case that decision.py's own priority rules intend
    to classify as INSUFFICIENT instead. An incomplete record is reported
    as `paired_run_consistent: None` (not evaluated, not "consistent") so
    decision.decide's incompleteness check — not this one — classifies it.
    """
    both_complete = bool(baseline_verified.get("complete")) and bool(variant_verified.get("complete"))
    if not both_complete:
        return {
            "paired_run_consistent": None,
            "single_factor_respected": None,
            "changed_factors": None,
            "reason": "baseline and/or variant evidence is incomplete; pairing not evaluated",
            "divergence_detected": None,
        }

    pairing_reasons = []
    if baseline_verified.get("run_id") != variant_verified.get("run_id") or not baseline_verified.get("run_id"):
        pairing_reasons.append(
            f"run_id mismatch or missing: baseline={baseline_verified.get('run_id')!r}, "
            f"variant={variant_verified.get('run_id')!r}")
    if (baseline_verified.get("scenario_id") != variant_verified.get("scenario_id")
            or not baseline_verified.get("scenario_id")):
        pairing_reasons.append(
            f"scenario_id mismatch or missing: baseline={baseline_verified.get('scenario_id')!r}, "
            f"variant={variant_verified.get('scenario_id')!r}")
    if baseline_verified.get("stage") != "baseline" or variant_verified.get("stage") != "variant":
        pairing_reasons.append(
            f"stage mismatch: baseline record's stage={baseline_verified.get('stage')!r} "
            f"(expected 'baseline'), variant record's stage={variant_verified.get('stage')!r} "
            "(expected 'variant')")
    paired_run_consistent = not pairing_reasons
    if not paired_run_consistent:
        return {
            "paired_run_consistent": False,
            "single_factor_respected": False,
            "changed_factors": None,
            "reason": "; ".join(pairing_reasons),
            "divergence_detected": None,
        }

    if set(baseline_conditions) != set(variant_conditions):
        mismatched = sorted(set(baseline_conditions) ^ set(variant_conditions))
        return {
            "paired_run_consistent": True,
            "single_factor_respected": False,
            "changed_factors": None,
            "reason": f"baseline and variant declared different condition keys: {mismatched}",
            "divergence_detected": None,
        }

    changed = sorted(k for k in baseline_conditions if baseline_conditions[k] != variant_conditions[k])

    if declared_changes is not None:
        undeclared = sorted(set(changed) - set(declared_changes))
        if undeclared:
            return {
                "paired_run_consistent": True,
                "single_factor_respected": False,
                "changed_factors": changed,
                "reason": f"undeclared factor(s) changed beyond the precommitted "
                          f"declared_changes={sorted(declared_changes)}: {undeclared}",
                "divergence_detected": None,
            }
        single_factor_respected = True
    else:
        single_factor_respected = len(changed) <= 1

    # both_complete is already guaranteed True at this point (checked above).
    divergence_detected = (
        baseline_verified.get("recomputed_hash") != variant_verified.get("recomputed_hash")
        or baseline_verified.get("evidence_integrity") != variant_verified.get("evidence_integrity")
    )

    return {
        "paired_run_consistent": True,
        "single_factor_respected": single_factor_respected,
        "changed_factors": changed,
        "reason": None if single_factor_respected else f"more than one factor changed: {changed}",
        "divergence_detected": divergence_detected,
    }
