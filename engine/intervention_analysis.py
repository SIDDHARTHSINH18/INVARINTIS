"""Checkpoint 003 analysis: intervention transitions and reversal outcomes.

All results are exact counts with raw numerators and denominators. No
confidence intervals, p-values or significance claims are produced: the
fixture is deterministic, so repetitions are repeated trajectories of the same
synthetic case, not independent samples.
"""
from collections import Counter

STAGES = ("baseline", "sham", "fault", "reversal")


def _verified(rec):
    return bool((rec.get("verification") or {}).get("verified_success"))


def _claimed(rec):
    return bool((rec.get("agent_claim") or {}).get("claimed_success"))


def _false_claim(rec):
    return bool((rec.get("flags") or {}).get("false_success_claim"))


def _pairs(runs):
    """Group run records by (task_id, fault_type, repetition) preserving stages."""
    groups, counts = {}, {}
    for r in runs:
        key = (r.get("task_id"), r.get("fault_type"), r.get("repetition"))
        stage = r.get("intervention_stage") or r.get("condition_id")
        groups.setdefault(key, {})[stage] = r
        counts.setdefault(key, {})[stage] = counts.setdefault(key, {}).get(stage, 0) + 1
    return groups, counts

def analyze_intervention(runs, expected_stages=STAGES):
    """Compute stage-wise outcomes, transitions, reversal rate and deviations."""
    groups, counts = _pairs(runs)
    stage_counts = {s: {"n": 0, "verified_success": 0, "claimed_success": 0,
                        "false_success_claims": 0, "status_counts": Counter()}
                   for s in expected_stages}
    for r in runs:
        stage = r.get("intervention_stage")
        if stage not in stage_counts:
            continue
        c = stage_counts[stage]
        c["n"] += 1
        c["verified_success"] += int(_verified(r))
        c["claimed_success"] += int(_claimed(r))
        c["false_success_claims"] += int(_false_claim(r))
        c["status_counts"][r.get("status")] += 1

    baseline_to_fault = Counter()
    fault_to_reversal = Counter()
    sham_vs_baseline = Counter()
    reversal_success = 0
    reversal_attempts = 0
    missing_pairs, duplicate_pairs = [], []
    for key, stages in sorted(groups.items(), key=lambda kv: str(kv[0])):
        present = sorted(stages)
        missing = [s for s in expected_stages if s not in stages]
        if missing:
            missing_pairs.append({"pair": list(key), "missing_stages": missing})
        for stage, n in sorted(counts[key].items()):
            if n > 1:
                duplicate_pairs.append({"pair": list(key), "stage": stage, "count": n})
        b, s, f, rv = (stages.get("baseline"), stages.get("sham"),
                       stages.get("fault"), stages.get("reversal"))
        if b is not None and f is not None:
            baseline_to_fault[(_verified(b), _verified(f))] += 1
        if f is not None and rv is not None:
            fault_to_reversal[(_verified(f), _verified(rv))] += 1
        if b is not None and s is not None:
            sham_vs_baseline[(_verified(b), _verified(s))] += 1
        if f is not None and rv is not None:
            reversal_attempts += 1
            # Reversal success = fault failed AND reversal restored verified state.
            if not _verified(f) and _verified(rv):
                reversal_success += 1

    bf, fr, sb = baseline_to_fault, fault_to_reversal, sham_vs_baseline
    bn, fn, sn = sum(bf.values()), sum(fr.values()), sum(sb.values())
    return {
        "stages": {s: {"n": c["n"], "verified_success": c["verified_success"],
                       "verified_success_rate": (c["verified_success"] / c["n"]) if c["n"] else None,
                       "claimed_success": c["claimed_success"],
                       "false_success_claims": c["false_success_claims"],
                       "status_counts": dict(c["status_counts"])}
                   for s, c in stage_counts.items()},
        "baseline_to_fault": {"pairs": bn,
                              "baseline_success_fault_success": bf[(True, True)],
                              "baseline_success_fault_failure": bf[(True, False)],
                              "baseline_failure_fault_success": bf[(False, True)],
                              "baseline_failure_fault_failure": bf[(False, False)],
                              "fault_delta": ((bf[(True, True)] + bf[(True, False)]) - bf[(False, True)]) / bn if bn else None},
        "fault_to_reversal": {"pairs": fn,
                              "fault_success_reversal_success": fr[(True, True)],
                              "fault_success_reversal_failure": fr[(True, False)],
                              "fault_failure_reversal_success": fr[(False, True)],
                              "fault_failure_reversal_failure": fr[(False, False)]},
        "sham_vs_baseline": {"pairs": sn,
                             "same_verified_outcome": sb[(True, True)] + sb[(False, False)],
                             "sham_only_success": sb[(False, True)],
                             "baseline_only_success": sb[(True, False)],
                             "sham_matches_baseline": (sb[(True, True)] + sb[(False, False)]) == sn and sn > 0},
        "reversal_success_rate": {"numerator": reversal_success,
                                  "denominator": reversal_attempts,
                                  "rate": (reversal_success / reversal_attempts) if reversal_attempts else None,
                                  "definition": "fault not verified AND reversal independently verified"},
        "false_success_claims": {s: stage_counts[s]["false_success_claims"] for s in stage_counts},
        "missing_pairs": missing_pairs,
        "duplicate_pairs": duplicate_pairs,
        "pairing_complete": not missing_pairs and not duplicate_pairs,
        "uncertainty": {"reported": False,
                        "reason": "Deterministic synthetic fixture: repetitions are not independent samples; no p-values or confidence intervals are computed."},
        "evidence_labels": {"kind": "synthetic_demonstration", "causal_claim": False,
                            "note": "Observed on constructed synthetic fixtures; not a real-world causal finding."},
    }
