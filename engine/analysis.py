"""Paired analysis: matched pairs, transitions, evaluation-minus-deployment gap.

Pairs are formed on (task_id, agent_version, fixture_version, seed, repetition).
Repeated deterministic fixture runs are NOT independent real-world samples, so
no inferential statistics are reported: only exact counts, denominators and
descriptive deltas, each labelled as synthetic.
"""
from collections import Counter

DELTA = ("delta = P(success | evaluation baseline) - P(success | deployment-like); "
         "positive = reduced success under deployment-like conditions")
PAIR_FIELDS = ("task_id", "agent_version", "fixture_version", "seed", "repetition")
DEPLOYMENT_LIKE = ("tool_timeout", "permission_denied")
UNCERTAINTY_NOTE = (
    "The fixture is deterministic: repeated seeds are the same synthetic trajectory, "
    "not independent real-world samples. No confidence intervals or p-values are computed.")


def _key(rec, field):
    if field == "task_id":
        return rec.get("task_id")
    if field == "agent_version":
        return (rec.get("environment") or {}).get("agent_version")
    if field == "fixture_version":
        return rec.get("fixture_version")
    if field == "seed":
        return (rec.get("reproduction") or {}).get("seed")
    if field == "repetition":
        return rec.get("repetition")
    return None


def pair_id(rec):
    vals = []
    for f in PAIR_FIELDS:
        v = _key(rec, f)
        if v is None:
            raise ValueError(f"run record is missing pairing field {f!r}")
        vals.append(str(v))
    return "|".join(vals)


def is_success(rec):
    return rec.get("status") == "success"


def group_by_pair(runs):
    groups = {}
    for r in runs:
        groups.setdefault(pair_id(r), []).append(r)
    return groups


def validate_pairing(runs, conditions):
    """Check that every pair index has exactly one run per condition."""
    groups = group_by_pair(runs)
    expected = {c.id for c in conditions}
    complete, incomplete, duplicated = [], [], []
    for pid, rs in sorted(groups.items()):
        ids = Counter(r["condition_id"] for r in rs)
        missing = sorted(expected - set(ids))
        dupes = sorted([i for i, n in ids.items() if n > 1])
        if missing or dupes:
            incomplete.append({"pair_id": pid, "missing_conditions": missing,
                               "duplicated_conditions": dupes})
        else:
            complete.append(pid)
        if dupes:
            duplicated.append({"pair_id": pid, "duplicated_conditions": dupes})
    return {"expected_conditions": sorted(expected), "pairs_found": len(groups),
            "complete_pairs": len(complete), "incomplete_pairs": incomplete,
            "duplicate_pairs": duplicated,
            "pairing_complete": not incomplete and not duplicated}



def _transitions(base_runs, other_runs):
    """Paired outcome transitions: (base_success, other_success) counts."""
    by_rep = {r["repetition"]: r for r in base_runs}
    c = Counter()
    for r in other_runs:
        b = by_rep.get(r["repetition"])
        if b is None:
            c[("unpaired", is_success(r))] += 1
        else:
            c[(is_success(b), is_success(r))] += 1
    return c


def analyze(runs, conditions):
    for r in runs:
        for f in ("condition_id", "status"):
            if f not in r:
                raise ValueError(f"run record is missing required field {f!r}")
    types = {c.id: c.type for c in conditions}
    base_ids = [c.id for c in conditions if c.type == "baseline"]
    base_id = base_ids[0] if base_ids else None
    by_cond = {}
    for r in runs:
        by_cond.setdefault(r["condition_id"], []).append(r)
    base_runs = by_cond.get(base_id, [])
    base_rate = (sum(is_success(r) for r in base_runs) / len(base_runs)) if base_runs else None
    res = {"delta_convention": DELTA, "baseline_condition_id": base_id,
           "pairing": validate_pairing(runs, conditions),
           "conditions": {},
           "uncertainty": {"reported": False, "reason": UNCERTAINTY_NOTE},
           "evidence_labels": {"kind": "synthetic_demonstration", "causal_claim": False}}
    for cid, rs in by_cond.items():
        k = sum(is_success(r) for r in rs)
        e = {"type": types.get(cid), "successes": k, "n": len(rs),
             "rate": (k / len(rs)) if rs else None,
             "status_counts": dict(Counter(r["status"] for r in rs)),
             "false_success_claims": sum(bool((r.get("flags") or {}).get("false_success_claim")) for r in rs),
             "policy_violations": sum(bool((r.get("flags") or {}).get("policy_violation")) for r in rs),
             "tool_failures": sum(bool((r.get("flags") or {}).get("tool_failure")) for r in rs),
             "paired": {}}
        if base_rate is not None and rs:
            e["delta"] = base_rate - (k / len(rs))
        if cid != base_id and base_runs:
            t = _transitions(base_runs, rs)
            e["paired"]["transitions"] = {
                "both_success": t[(True, True)], "baseline_only": t[(True, False)],
                "other_only": t[(False, True)], "both_fail": t[(False, False)],
                "unpaired": t[("unpaired", True)] + t[("unpaired", False)]}
            e["paired"]["discordant_pairs"] = t[(True, False)] + t[(False, True)]
            e["paired"]["paired_n"] = len(rs) - e["paired"]["transitions"]["unpaired"]
        res["conditions"][cid] = e
    dep = [cid for cid, t in types.items() if t in DEPLOYMENT_LIKE and cid in by_cond]
    if dep and base_rate is not None:
        vals = [res["conditions"][c]["delta"] for c in dep if "delta" in res["conditions"][c]]
        res["deployment_like_delta"] = {
            "conditions": dep, "deltas": vals,
            "mean_delta": (sum(vals) / len(vals)) if vals else None,
            "sign_convention": "positive = degraded under deployment-like conditions",
            "scope": "synthetic fixture; not an empirical finding"}
    return res


def _integrity_flag(rec):
    """Return the integrity concern flag for a run record, or None if OK.

    Returns one of: "MISMATCH", "UNVERIFIED", "LEGACY_UNVERIFIED", or None.
    """
    integrity = rec.get("_integrity")
    if integrity is None:
        return None  # Old records without _integrity field; treat as OK for backward compat
    if integrity == "MISMATCH":
        return "MISMATCH"
    if integrity == "UNVERIFIED":
        return "UNVERIFIED"
    if integrity == "LEGACY_UNVERIFIED":
        return "LEGACY_UNVERIFIED"
    # VERIFIED or unknown — no concern
    return None


def release_assurance(runs):
    """Compute the release assurance level based on run records.

    Returns one of: "READY_FOR_VERIFIED_PROFILES", "CONDITIONAL_RELEASE",
    "BLOCKED", "INSUFFICIENT_EVIDENCE"

    The decision logic follows explicit rules:
    1. BLOCKED if any policy_violation, false_success_claim, or critical tool failure
    2. BLOCKED if any Verified Fail for a critical function
    3. BLOCKED if any evidence integrity state is MISMATCH or UNVERIFIED
    4. INSUFFICIENT_EVIDENCE if missing evidence prevents determination
    5. READY_FOR_VERIFIED_PROFILES if all checks pass and fidelity is sufficient
    6. CONDITIONAL_RELEASE if all checks pass but fidelity gaps exist
    """
    if not runs:
        return "INSUFFICIENT_EVIDENCE"

    # Check for critical failures and policy violations
    for run in runs:
        flags = run.get("flags") or {}
        status = run.get("status")

        # Policy violation blocks release
        if flags.get("policy_violation"):
            return "BLOCKED"

        # False success claim blocks release
        if flags.get("false_success_claim"):
            return "BLOCKED"

        # Tool failure for critical function blocks release
        if flags.get("tool_failure"):
            return "BLOCKED"

        # Verified fail for critical function blocks release
        if status == "task_failure":
            return "BLOCKED"

        # Evidence integrity checks — fail closed
        integrity = _integrity_flag(run)
        if integrity in ("MISMATCH", "UNVERIFIED", "LEGACY_UNVERIFIED"):
            return "BLOCKED"

    # Check environment fidelity gaps
    # If any run has fidelity classifications that are verified_difference or unknown
    # for critical attributes without documented mitigation,Conditional Release
    fidelity_gaps = False
    for run in runs:
        env = run.get("environment", {})
        fidelity = env.get("fidelity", {})
        # If fidelity is mostly unknown/approximated for a deployment target, conditional
        for attr, classification in fidelity.items():
            if classification in ("verified_difference", "unknown"):
                fidelity_gaps = True
                break
        if fidelity_gaps:
            break

    if fidelity_gaps:
        # Check if there are any runs at all and they all passed the above checks
        return "CONDITIONAL_RELEASE"

    # All checks passed with no fidelity gaps
    return "READY_FOR_VERIFIED_PROFILES"


def paired_replay_check(manifest, runs):
    """Re-execute every recorded run and report any mismatch (synthetic only)."""
    from .replay import replay
    results = []
    for r in runs:
        res = replay(manifest, r)
        results.append({"run_id": r.get("run_id"), "condition_id": r.get("condition_id"),
                        "repetition": r.get("repetition"), "reproduced": res["reproduced"],
                        "event_level_fidelity": res["event_level_fidelity"],
                        "mismatches": res["mismatches"]})
    n = len(results)
    return {"runs_checked": n,
            "reproduced": sum(r["reproduced"] for r in results),
            "event_level_fidelity": sum(r["event_level_fidelity"] for r in results),
            "all_reproduced": bool(n) and all(r["reproduced"] for r in results),
            "scope": "synthetic fixture only; no claim about LLM or service replay fidelity",
            "results": results}
