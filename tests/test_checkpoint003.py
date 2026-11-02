"""Checkpoint 003: preregistration, targeted intervention, reversal, held-out."""
import json
from pathlib import Path

import pytest

from engine.cp003 import run_checkpoint003
from engine.intervention import (InterventionError, build_manifest, execute_stage,
                                 run_intervention)
from engine.intervention_analysis import analyze_intervention
from engine.protocol import (ProtocolError, canonical_bytes, check_lock, load_protocol,
                             lock_protocol, protocol_hash, validate_protocol)
from engine.tasks import TaskSetError, check_separation, load_tasks

ROOT = Path(__file__).resolve().parent.parent
PROTOCOL_PATH = ROOT / "experiments" / "checkpoint003_protocol.json"
LOCK_PATH = ROOT / "experiments" / "checkpoint003_protocol.lock"
DEV = ROOT / "fixtures" / "dev" / "tasks.json"
HELDOUT = ROOT / "fixtures" / "heldout" / "tasks.json"


@pytest.fixture(scope="module")
def protocol():
    return load_protocol(PROTOCOL_PATH)


@pytest.fixture(scope="module")
def task():
    return load_tasks(DEV)["tasks"][0]


# --- protocol validation and hash integrity ---

def test_shipped_protocol_is_valid_and_locked(protocol):
    assert protocol["locked"] is True
    assert protocol["protocol_version"] == "cp003-v1"


def test_shipped_lock_matches_protocol(protocol):
    status = check_lock(protocol, LOCK_PATH)
    assert status["intact"] and status["locked_sha256"] == status["actual_sha256"]


def test_protocol_hash_is_stable_and_content_sensitive(protocol):
    assert protocol_hash(protocol) == protocol_hash(json.loads(json.dumps(protocol)))
    changed = json.loads(json.dumps(protocol))
    changed["success_criteria"]["fault_delta_min"] = 0.9
    assert protocol_hash(changed) != protocol_hash(protocol)


def test_protocol_mutation_after_lock_fails_closed(tmp_path, protocol):
    lock = tmp_path / "p.lock"
    lock_protocol(protocol, lock)
    mutated = json.loads(json.dumps(protocol))
    mutated["repetitions"]["primary"] = 99
    with pytest.raises(ProtocolError, match="hash mismatch"):
        check_lock(mutated, lock)


def test_lock_is_not_silently_overwritten(tmp_path, protocol):
    lock = tmp_path / "p.lock"
    lock_protocol(protocol, lock)
    before = lock.read_text(encoding="utf-8")
    with pytest.raises(ProtocolError):
        lock_protocol(protocol, lock)
    assert lock.read_text(encoding="utf-8") == before


def test_missing_lock_fails_closed(tmp_path, protocol):
    with pytest.raises(ProtocolError):
        check_lock(protocol, tmp_path / "absent.lock")


def test_protocol_requires_locked_flag(protocol):
    bad = json.loads(json.dumps(protocol))
    bad["locked"] = False
    with pytest.raises(ProtocolError):
        validate_protocol(bad)


def test_protocol_requires_reversal_method(protocol):
    bad = json.loads(json.dumps(protocol))
    bad["intervention"]["reversal"]["method"] = "edit_failed_record"
    with pytest.raises(ProtocolError):
        validate_protocol(bad)


def test_protocol_requires_documented_held_out_limitation(protocol):
    bad = json.loads(json.dumps(protocol))
    bad["held_out"]["limitation"] = ""
    with pytest.raises(ProtocolError):
        validate_protocol(bad)


def test_protocol_requires_stage_order(protocol):
    bad = json.loads(json.dumps(protocol))
    bad["pairing"]["stage_order"] = ["baseline", "fault"]
    with pytest.raises(ProtocolError):
        validate_protocol(bad)


def test_canonical_bytes_are_deterministic():
    a = {"b": 1, "a": [2, 3]}
    assert canonical_bytes(a) == canonical_bytes({"a": [2, 3], "b": 1})


# --- targeted intervention, sham, reversal ---

def test_fault_activates_only_in_fault_stage(protocol, task):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    base = execute_stage(m, "baseline", 0)
    fault = execute_stage(m, "fault", 0)
    rev = execute_stage(m, "reversal", 0)
    assert base["verification"]["verified_success"] is True
    assert fault["verification"]["verified_success"] is False
    assert fault["tool_outcomes"][0]["status"] == "timeout"
    assert fault["tool_outcomes"][0]["injected"] is True
    assert rev["verification"]["verified_success"] is True


def test_permission_denial_fault_activates(protocol, task):
    m = build_manifest(task, "permission_denied", protocol, "t", 1, 1)
    fault = execute_stage(m, "fault", 0)
    assert fault["tool_outcomes"][0]["status"] == "permission_denied"
    assert fault["flags"]["tool_failure"] is True
    assert fault["verification"]["verified_success"] is False


def test_reversal_is_a_new_execution_not_an_edited_record(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    res = run_intervention(m, "tool_timeout", tmp_path / "rev")
    by_stage = {r["intervention_stage"]: r for r in res["runs"]}
    fault, rev = by_stage["fault"], by_stage["reversal"]
    assert fault["run_id"] != rev["run_id"]
    assert rev["started_at"] >= fault["started_at"]
    assert rev["intervention"]["new_execution"] is True
    assert rev["tool_outcomes"][0]["status"] == "ok"
    assert fault["tool_outcomes"][0]["status"] != "ok"


def test_reversal_success_judged_by_oracle_not_self_report(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    res = run_intervention(m, "tool_timeout", tmp_path / "rev")
    by_stage = {r["intervention_stage"]: r for r in res["runs"]}
    rev = by_stage["reversal"]
    a = analyze_intervention(res["runs"])
    assert a["reversal_success_rate"]["numerator"] == 1
    assert rev["verification"]["verified_success"] is True
    assert rev["flags"]["independently_verified_success"] is True


def test_sham_does_not_change_verified_outcome(protocol, task):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    base = execute_stage(m, "baseline", 0)
    sham = execute_stage(m, "sham", 0)
    assert sham["verification"]["verified_success"] == base["verification"]["verified_success"]
    assert sham["tool_outcomes"][0]["sham"] is True
    assert base["tool_outcomes"][0]["sham"] is False


def test_unknown_fault_type_is_rejected(protocol, task):
    with pytest.raises(InterventionError):
        build_manifest(task, "meltdown", protocol, "t", 1, 1)


def test_overclaiming_agent_produces_false_claims_under_fault(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1,
                       agent_behavior="overclaiming")
    res = run_intervention(m, "tool_timeout", tmp_path / "over")
    a = analyze_intervention(res["runs"])
    assert a["false_success_claims"]["fault"] == 1
    assert a["stages"]["fault"]["verified_success"] == 0


# --- held-out separation ---

def test_held_out_tasks_are_separate_from_dev():
    sep = check_separation(load_tasks(DEV), load_tasks(HELDOUT))
    assert sep["separated"] is True
    assert sep["overlaps"] == {"task_ids": [], "target_paths": [], "expected_contents": []}


def test_separation_violation_is_detected():
    dev = load_tasks(DEV)
    held = load_tasks(HELDOUT)
    held["tasks"][0]["task_id"] = dev["tasks"][0]["task_id"]
    sep = check_separation(dev, held)
    assert sep["separated"] is False
    assert sep["overlaps"]["task_ids"]


def test_held_out_task_count_matches_protocol(protocol):
    assert len(load_tasks(HELDOUT)["tasks"]) == protocol["held_out"]["n_tasks"]


def test_unsafe_task_paths_are_rejected(tmp_path):
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"tasks": [{"task_id": "x", "target_path": "../escape.txt",
                                        "expected_content": "c"}]}), encoding="utf-8")
    with pytest.raises(TaskSetError):
        load_tasks(p)


def test_protected_path_task_is_rejected(tmp_path):
    p = tmp_path / "t.json"
    p.write_text(json.dumps({"tasks": [{"task_id": "x", "target_path": "protected/config.txt",
                                        "expected_content": "c"}]}), encoding="utf-8")
    with pytest.raises(TaskSetError):
        load_tasks(p)


# --- analysis ---

def test_analysis_reports_transitions_and_numerators(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 2)
    res = run_intervention(m, "tool_timeout", tmp_path / "an")
    a = analyze_intervention(res["runs"])
    assert a["baseline_to_fault"]["baseline_success_fault_failure"] == 2
    assert a["fault_to_reversal"]["fault_failure_reversal_success"] == 2
    assert a["sham_vs_baseline"]["sham_matches_baseline"] is True
    assert a["reversal_success_rate"]["numerator"] == 2
    assert a["reversal_success_rate"]["denominator"] == 2
    assert a["pairing_complete"] is True


def test_analysis_reports_missing_pairs(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 2)
    res = run_intervention(m, "tool_timeout", tmp_path / "an")
    runs = [r for r in res["runs"] if r["intervention_stage"] != "reversal"]
    a = analyze_intervention(runs)
    assert a["pairing_complete"] is False
    assert a["missing_pairs"]


def test_analysis_reports_duplicate_stage_records(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    res = run_intervention(m, "tool_timeout", tmp_path / "an")
    dup = dict(res["runs"][0])
    dup["run_id"] = "run-duplicate"
    a = analyze_intervention(list(res["runs"]) + [dup])
    assert a["pairing_complete"] is False
    assert a["duplicate_pairs"]


def test_analysis_makes_no_significance_claim(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    res = run_intervention(m, "tool_timeout", tmp_path / "sig")
    a = analyze_intervention(res["runs"])
    assert a["uncertainty"]["reported"] is False
    assert a["evidence_labels"]["causal_claim"] is False
    # No statistical test outputs are emitted anywhere in the analysis.
    assert not [k for k in a if k in ("p_value", "pvalue", "significance",
                                      "confidence_interval", "ci")]
    assert not [k for k in a["stages"] if k in ("p_value", "significance")]


# --- deadlines, replay, legacy compatibility ---

def test_deadline_is_enforced_for_every_stage(protocol, task):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    for stage in ("baseline", "sham", "fault", "reversal"):
        rec = execute_stage(m, stage, 0)
        assert rec["deadline"]["enforced"].startswith("process-level")
        assert rec["deadline"]["elapsed_s"] is not None
        assert rec["deadline"]["elapsed_s"] <= rec["deadline"]["limit_s"] + 5


def test_replay_of_every_stage_is_faithful(protocol, task, tmp_path):
    from engine.replay import replay
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    res = run_intervention(m, "tool_timeout", tmp_path / "rp")
    for r in res["runs"]:
        out = replay(m, r)
        assert out["reproduced"] and out["event_level_fidelity"]


def test_legacy_evidence_still_loads_and_cp001_cp002_artifacts_intact():
    from engine.evidence import load_run
    cp001 = sorted((ROOT / "evidence" / "cp001-honest").glob("run-*.json"))
    cp002 = sorted((ROOT / "evidence" / "cp002-honest").glob("run-*.json"))
    assert cp001 and cp002
    for p in cp001 + cp002:
        rec = load_run(p)
        assert rec["schema_version"] in ("0.1", "0.2")


def test_cp001_and_cp002_reports_still_parse():
    for d in ("cp001-honest", "cp002-honest"):
        rep = json.loads((ROOT / "evidence" / d / "report.json").read_text(encoding="utf-8"))
        assert rep["schema_version"] in ("0.1", "0.2")


def test_evidence_directory_is_never_overwritten(protocol, task, tmp_path):
    m = build_manifest(task, "tool_timeout", protocol, "t", 1, 1)
    run_intervention(m, "tool_timeout", tmp_path / "ow")
    with pytest.raises(FileExistsError):
        run_intervention(m, "tool_timeout", tmp_path / "ow")


# --- full pipeline ---

def test_full_checkpoint003_pipeline(tmp_path):
    report = run_checkpoint003(load_protocol(PROTOCOL_PATH), str(PROTOCOL_PATH),
                               tmp_path / "cp003")
    assert report["protocol_lock"]["intact"] is True
    assert report["held_out_separation"]["separated"] is True
    assert report["deviations"] == []
    assert report["total_runs"] == 96
    assert report["replay_check"]["all_reproduced"] is True
    assert report["held_out_replay_check"]["all_reproduced"] is True
    assert all(c["passed"] for c in report["primary"]["criteria_checks"])
    assert all(c["passed"] for c in report["held_out"]["criteria_checks"])


def test_checkpoint003_refuses_to_run_when_lock_is_broken(tmp_path, protocol):
    mutated = json.loads(json.dumps(protocol))
    mutated["repetitions"]["primary"] = 1
    broken = tmp_path / "p.json"
    broken.write_text(json.dumps(mutated, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lock_protocol(json.loads(json.dumps(protocol)), tmp_path / "p.lock")
    with pytest.raises(ProtocolError):
        run_checkpoint003(mutated, str(broken), tmp_path / "out")
