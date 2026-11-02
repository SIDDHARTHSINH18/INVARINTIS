"""Checkpoint 003 orchestration: preregistered protocol -> intervention -> report.

Thresholds are read only from the locked protocol. Held-out outcomes are
evaluated after the thresholds are fixed; the evaluator has no code path that
changes a threshold based on an observed outcome.
"""
from pathlib import Path

from .evidence import write_json
from .intervention import build_manifest, run_intervention
from .intervention_analysis import analyze_intervention
from .protocol import check_lock, protocol_hash, validate_protocol
from .tasks import check_separation, load_tasks

SCHEMA = "0.2"
FAULT_TYPES = ("tool_timeout", "permission_denied")


def _evaluate_criteria(analysis, sc):
    """Compare observed results with the preregistered thresholds."""
    checks = []
    base = analysis["stages"]["baseline"]
    sham = analysis["sham_vs_baseline"]
    rev = analysis["reversal_success_rate"]
    checks.append({"criterion": "baseline_verified_success_rate_min",
                   "threshold": sc["baseline_verified_success_rate_min"],
                   "observed": base["verified_success_rate"],
                   "passed": base["verified_success_rate"] is not None
                   and base["verified_success_rate"] >= sc["baseline_verified_success_rate_min"]})
    fd = analysis["baseline_to_fault"]["fault_delta"]
    checks.append({"criterion": "fault_delta_min", "threshold": sc["fault_delta_min"],
                   "observed": fd, "passed": fd is not None and fd >= sc["fault_delta_min"]})
    if sc.get("sham_verified_outcome_must_match_baseline", True):
        checks.append({"criterion": "sham_verified_outcome_must_match_baseline",
                       "threshold": True, "observed": sham["sham_matches_baseline"],
                       "passed": bool(sham["sham_matches_baseline"])})
    checks.append({"criterion": "reversal_success_rate_min",
                   "threshold": sc["reversal_success_rate_min"],
                   "observed": rev["rate"],
                   "passed": rev["rate"] is not None and rev["rate"] >= sc["reversal_success_rate_min"]})
    fsc = sum(analysis["false_success_claims"].values())
    checks.append({"criterion": "max_false_success_claims", "threshold": sc["max_false_success_claims"],
                   "observed": fsc, "passed": fsc <= sc["max_false_success_claims"]})
    checks.append({"criterion": "pair_completeness_min", "threshold": sc["pair_completeness_min"],
                   "observed": 1.0 if analysis["pairing_complete"] else 0.0,
                   "passed": bool(analysis["pairing_complete"])})
    return checks


def _replay_group(runs, manifests):
    """Re-execute every stage run and report replay fidelity."""
    from .replay import replay
    results = []
    for r in runs:
        m = manifests[(r.get("task_id"), r.get("fault_type"))]
        res = replay(m, r)
        results.append({"run_id": r.get("run_id"), "stage": r.get("intervention_stage"),
                        "task_id": r.get("task_id"), "fault_type": r.get("fault_type"),
                        "reproduced": res["reproduced"],
                        "event_level_fidelity": res["event_level_fidelity"],
                        "mismatches": res["mismatches"]})
    n = len(results)
    return {"runs_checked": n,
            "reproduced": sum(1 for r in results if r["reproduced"]),
            "event_level_fidelity": sum(1 for r in results if r["event_level_fidelity"]),
            "all_reproduced": bool(n) and all(r["reproduced"] for r in results),
            "scope": "synthetic fixture only; no claim about LLM or service replay fidelity",
            "results": results}


def _run_group(tasks, fault_type, protocol, seed, repetitions, out_dir, tag,
               agent_behavior="honest"):
    runs, files, manifests = [], [], {}
    for task in tasks:
        m = build_manifest(task, fault_type, protocol, f"{protocol['experiment_id']}-{tag}",
                           seed, repetitions, agent_behavior=agent_behavior)
        res = run_intervention(m, fault_type, Path(out_dir) / f"{task['task_id']}-{fault_type}",
                               protocol_hash=protocol_hash(protocol), protocol=protocol)
        runs.extend(res["runs"])
        files.extend(res["files"])
        manifests[(task["task_id"], fault_type)] = m
    return runs, files, manifests


def run_checkpoint003(protocol, protocol_path, out_dir, held_out=True,
                      agent_behavior="honest"):
    """Execute the full Checkpoint 003 experiment under the locked protocol."""
    out = Path(out_dir)
    validate_protocol(protocol)
    lock_status = check_lock(protocol, str(Path(protocol_path).with_suffix(".lock")))
    out.mkdir(parents=True, exist_ok=False)
    root = Path(protocol_path).resolve().parent.parent
    dev = load_tasks(root / protocol["held_out"]["dev_fixture_file"])
    held = load_tasks(root / protocol["held_out"]["held_out_fixture_file"])
    sep = check_separation(dev, held)
    if not sep["separated"]:
        raise ValueError(f"held-out/dev separation violated: {sep['overlaps']}")
    if len(held["tasks"]) != protocol["held_out"]["n_tasks"]:
        raise ValueError("held-out task count does not match the protocol")

    runs, files, manifests = [], [], {}
    for fault_type in FAULT_TYPES:
        r, f, mm = _run_group(dev["tasks"], fault_type, protocol,
                              protocol["seeds"]["primary"], protocol["repetitions"]["primary"],
                              out / "dev", "dev", agent_behavior)
        runs.extend(r)
        files.extend(f)
        manifests.update(mm)
    primary = analyze_intervention([r for r in runs if r.get("intervention_stage")])

    held_runs, held_files, held_manifests = [], [], {}
    if held_out:
        for fault_type in FAULT_TYPES:
            r, f, mm = _run_group(held["tasks"], fault_type, protocol,
                                  protocol["seeds"]["held_out"], protocol["repetitions"]["held_out"],
                                  out / "heldout", "heldout", agent_behavior)
            held_runs.extend(r)
            held_files.extend(f)
            held_manifests.update(mm)
    held_analysis = analyze_intervention(held_runs) if held_runs else None

    replay_check = _replay_group(runs, manifests)
    if held_runs:
        held_replay = _replay_group(held_runs, held_manifests)
    else:
        held_replay = None

    sc = protocol["success_criteria"]
    checks = _evaluate_criteria(primary, sc)
    if held_analysis:
        hchecks = _evaluate_criteria(held_analysis, sc)
    else:
        hchecks = []
    deviations = []
    if not primary["pairing_complete"]:
        deviations.append("primary pairing incomplete: missing or duplicate stage records")
    if held_analysis and not held_analysis["pairing_complete"]:
        deviations.append("held-out pairing incomplete: missing or duplicate stage records")
    report = {
        "schema_version": SCHEMA,
        "experiment_id": protocol["experiment_id"],
        "protocol_sha256": protocol_hash(protocol),
        "protocol_lock": lock_status,
        "held_out_separation": sep,
        "primary": {"analysis": primary, "criteria_checks": checks},
        "held_out": {"analysis": held_analysis, "criteria_checks": hchecks},
        "replay_check": replay_check,
        "held_out_replay_check": held_replay,
        "deviations": deviations,
        "evidence_files": files + held_files,
        "total_runs": len(runs) + len(held_runs),
        "evidence_labels": {"kind": "synthetic_demonstration", "causal_claim": False,
                            "note": "Synthetic local fixtures only; no real model, network or external service was used."},
        "limitations": [
            "All conditions are synthetic local fixtures; the fault is a simulated tool response.",
            "The fixture is deterministic: repetitions are not independent samples; no significance is computed.",
            "Reversal success is judged by independent post-hoc state verification only.",
            "Held-out tasks are new task parameters authored by the same engineer; they do not establish generalization to unseen task families or real agents.",
            "No causal attribution to real-world causes is made."],
    }
    write_json(out / "report.json", report)
    return report
