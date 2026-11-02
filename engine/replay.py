"""Deterministic replay for the synthetic fixture only.

Replay compares the recorded outcome and event trace with a fresh execution.
It applies to this synthetic fixture only; no claim is made about LLM or
external-service replay fidelity.
"""
from .runner import execute

_EVENT_KEYS = ("seq", "actor", "action", "input_digest", "output_digest", "outcome",
               "permission_state", "error_class")


def _view(rec):
    return {
        "status": rec["status"], "flags": rec["flags"], "verification": rec["verification"],
        "tool_outcomes": rec["tool_outcomes"],
        "agent_claim": rec["agent_claim"].get("claimed_success"),
        "events": [{k: e[k] for k in _EVENT_KEYS} for e in rec["events"]],
    }


def _normalize_outcomes(outcomes, legacy):
    """Legacy 0.1 records predate the 'sham' marker; treat a missing marker as False."""
    if not legacy:
        return outcomes
    out = []
    for o in outcomes:
        d = dict(o)
        d.setdefault("sham", False)
        out.append(d)
    return out


def replay(manifest, recorded):
    """Re-execute a recorded run and report every mismatch (timestamps ignored)."""
    mismatches = []
    if recorded.get("manifest_sha256") != manifest.sha256:
        return {"reproduced": False, "event_level_fidelity": False,
                "mismatches": ["manifest_sha256 differs from recorded run"],
                "scope": "synthetic fixture only"}
    new = execute(manifest, recorded["condition_id"], recorded["repetition"])
    a, b = _view(recorded), _view(new)
    legacy = bool(recorded.get("_legacy"))
    a["tool_outcomes"] = _normalize_outcomes(a["tool_outcomes"], legacy)
    b["tool_outcomes"] = _normalize_outcomes(b["tool_outcomes"], legacy)
    for key in a:
        if key != "events" and a[key] != b[key]:
            mismatches.append(f"{key}: recorded={a[key]!r} replayed={b[key]!r}")
    outcome_ok = not mismatches
    if a["events"] != b["events"]:
        mismatches.append("events differ (count or content)")
    return {"reproduced": outcome_ok, "event_level_fidelity": not mismatches,
            "mismatches": mismatches, "scope": "synthetic fixture only",
            "legacy_record": legacy}
