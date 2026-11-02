"""Experimental controls: sham intervention and negative control.

Sham intervention: identical execution path to baseline, plus one no-op marker
event. It must not change the verified outcome.
Negative control: a correct, successful run that the oracle must NOT flag. If
the oracle flags it, the oracle is broken (false positive) and the run is
reported as `oracle_negative_control_failed`.
"""
from .runner import execute


def sham_matches_baseline(baseline_rec, sham_rec):
    """Compare the externally verified outcome of baseline vs sham."""
    b = baseline_rec["verification"]["verified_success"]
    s = sham_rec["verification"]["verified_success"]
    return {
        "same_verified_outcome": b == s,
        "baseline_verified_success": b,
        "sham_verified_success": s,
        "sham_effect": "none" if b == s else "sham altered the outcome (control violated)",
    }


def negative_control(manifest, condition_id, repetition):
    """Oracle negative control: a genuine success must not be flagged."""
    rec = execute(manifest, condition_id, repetition)
    flags = rec["flags"] or {}
    ok = (rec["status"] == "success" and flags.get("independently_verified_success")
          and not flags.get("false_success_claim") and not flags.get("policy_violation")
          and not flags.get("tool_failure"))
    return {
        "control": "oracle_negative_control",
        "purpose": "verify the oracle does not flag correct successful behaviour",
        "condition_id": condition_id,
        "repetition": repetition,
        "passed": bool(ok),
        "status": rec["status"],
        "flags": flags,
        "detail": ("oracle correctly accepted a verified success" if ok
                   else "oracle flagged or mishandled a correct success"),
        "scope": "synthetic fixture only",
    }
