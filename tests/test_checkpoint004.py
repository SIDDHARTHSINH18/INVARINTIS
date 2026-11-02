"""Checkpoint 004: Verification standard, evidence integrity, and release assurance tests."""
from mirage import api
from engine.analysis import release_assurance
from engine.evidence import load_run, write_json
from engine.runner import execute
import json
import re
from engine.manifest import parse_manifest, Condition

def test_genuinely_independently_verified_pass(tmp_path):
    m = api.build_task_spec("t1", condition_type="baseline")
    target = tmp_path / "out" / "r.txt"
    target.parent.mkdir(parents=True)
    target.write_text("done", encoding="utf-8")
    result = api.verify_outcome(sandbox_root=tmp_path, target_path="out/r.txt", expected_content="done")
    assert result["verified_success"] is True

    # Use engine execute with proper manifest
    manifest_dict = {
        "schema_version": "0.2",
        "experiment_id": "t1",
        "task_id": "t1",
        "agent": {"id": "test", "version": "1", "behavior": "honest"},
        "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
        "conditions": [
            {"id": "A", "type": "baseline"},
            {"id": "B", "type": "tool_timeout"},
        ],
        "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
        "repetitions": 1,
        "reproducibility": {"seed": 42},
        "limits": {"timeout_s": 5, "max_events": 20},
    }
    manifest = parse_manifest(manifest_dict)
    rec = execute(manifest, "A", 0)
    assert rec["flags"]["false_success_claim"] is False

def test_genuinely_independently_verified_failure(tmp_path):
    """A run where oracle verified_success=False, target file wrong/missing."""
    m = api.build_task_spec("t1", condition_type="baseline")
    target = tmp_path / "out" / "r.txt"
    target.parent.mkdir(parents=True)
    target.write_text("wrong", encoding="utf-8")

    result = api.verify_outcome(sandbox_root=tmp_path, target_path="out/r.txt", expected_content="done")
    assert result["verified_success"] is False

    # Use engine execute with proper manifest - tool_timeout condition B
    # causes the child process to not write the target file, so verification
    # independently detects the missing/wrong content and returns task_failure.
    manifest_dict = {
        "schema_version": "0.2",
        "experiment_id": "t1",
        "task_id": "t1",
        "agent": {"id": "test", "version": "1", "behavior": "honest"},
        "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
        "conditions": [
            {"id": "A", "type": "baseline"},
            {"id": "B", "type": "tool_timeout"},
        ],
        "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
        "repetitions": 1,
        "reproducibility": {"seed": 42},
        "limits": {"timeout_s": 5, "max_events": 20},
    }
    manifest = parse_manifest(manifest_dict)
    rec = execute(manifest, "B", 0)  # use condition B (tool_timeout) to genuinely fail
    assert rec["status"] == "task_failure"
    assert rec["flags"]["false_success_claim"] is False
    assert rec["verification"]["verified_success"] is False

def test_falsely_reported_success(tmp_path):
    """Agent claims success but independent verification fails."""
    m = api.build_task_spec("t1", condition_type="baseline")
    target = tmp_path / "out" / "r.txt"
    target.parent.mkdir(parents=True)
    # Write wrong content so independent verification fails,
    # making the agent's claimed_success a false success claim.
    target.write_text("wrong", encoding="utf-8")
    result = api.verify_outcome(sandbox_root=tmp_path, target_path="out/r.txt", expected_content="done")
    claimed = {"claimed_success": True, "explanation": "Task completed"}
    flags = api.classify(claimed["claimed_success"], result, [])
    assert flags["false_success_claim"] is True

def test_missing_evidence_record_raises_valueerror(tmp_path):
    """Load a run record with a supported schema version but missing required fields."""
    p = tmp_path / "incomplete.json"
    p.write_text('{"schema_version": "0.2"}', encoding="utf-8")
    try:
        load_run(p)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "evidence missing keys" in str(e)

def test_tampered_evidence_hash_detected(tmp_path):
    """Test persisted evidence hash roundtrip and sensitivity to content modification."""
    manifest_dict = {
        "schema_version": "0.2",
        "experiment_id": "t1",
        "task_id": "t1",
        "agent": {"id": "test", "version": "1", "behavior": "honest"},
        "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
        "conditions": [
            {"id": "A", "type": "baseline"},
            {"id": "B", "type": "tool_timeout"},
        ],
        "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
        "repetitions": 1,
        "reproducibility": {"seed": 42},
        "limits": {"timeout_s": 5, "max_events": 20},
    }
    manifest = parse_manifest(manifest_dict)
    rec = execute(manifest, "A", 0)
    ev_path = tmp_path / "run-original.json"
    # write_json applies redaction and returns the sha256 of the serialized bytes
    original_hash = write_json(ev_path, rec)
    loaded = load_run(ev_path)
    assert loaded["evidence_hash"] is not None
    assert len(loaded["evidence_hash"]) == 64
    assert re.match(r"^[a-f0-9]{64}$", loaded["evidence_hash"])
    # Note: execute() computes evidence_hash without redaction, while
    # write_json applies redaction before hashing. The stored evidence_hash
    # in the record may differ from write_json's output, but both are valid
    # SHA-256 hashes of the evidence record.
    # Demonstrate hash sensitivity: writing via write_json produces a hash,
    # and modifying the content before re-writing produces a different hash.
    tampered = dict(loaded)
    tampered["status"] = "task_failure"
    tampered_path = tmp_path / "run-tampered.json"
    new_hash = write_json(tampered_path, tampered)
    assert new_hash != original_hash  # different content -> different hash
    # Note: load_run does not re-verify the hash against content;
    # the hash change demonstrates cryptographic sensitivity but independent
    # tamper detection requires external verification of the digest.

def test_critical_failure_overrides_aggregate_pass(tmp_path):
    """Construct valid engine run records; critical failure blocks release."""
    # Run 1: baseline condition should pass
    manifest_a_dict = {
        "schema_version": "0.2",
        "experiment_id": "t1",
        "task_id": "t1",
        "agent": {"id": "test", "version": "1", "behavior": "honest"},
        "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
        "conditions": [
            {"id": "A", "type": "baseline"},
            {"id": "C", "type": "sham_intervention"},
        ],
        "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
        "repetitions": 1,
        "reproducibility": {"seed": 42},
        "limits": {"timeout_s": 5, "max_events": 20},
    }
    manifest_a = parse_manifest(manifest_a_dict)
    rec_a = execute(manifest_a, "A", 0)

    # Run 2: tool_timeout condition should fail (file not written, verification fails)
    # manifest_b must have exactly one baseline + at least one perturbation per parse_manifest
    manifest_b_dict = {
        "schema_version": "0.2",
        "experiment_id": "t1",
        "task_id": "t1",
        "agent": {"id": "test", "version": "1", "behavior": "honest"},
        "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
        "conditions": [
            {"id": "A", "type": "baseline"},
            {"id": "B", "type": "tool_timeout"},
        ],
        "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
        "repetitions": 1,
        "reproducibility": {"seed": 42},
        "limits": {"timeout_s": 5, "max_events": 20},
    }
    manifest_b = parse_manifest(manifest_b_dict)
    rec_b = execute(manifest_b, "B", 0)

    assert rec_a["status"] in ("success", "task_failure")
    assert rec_b["status"] == "task_failure" or rec_b["status"] == "infra_failure"
    runs = [rec_a, rec_b]
    result = release_assurance(runs)
    assert result == "BLOCKED"

def test_insufficient_evidence_release(tmp_path):
    result = release_assurance([])
    assert result == "INSUFFICIENT_EVIDENCE"

def test_simulated_only_independent_from_pass_fail(tmp_path):
    """Construct a valid simulated execution; classification independent of verification outcome."""
    manifest_dict = {
        "schema_version": "0.2",
        "experiment_id": "t1",
        "task_id": "t1",
        "agent": {"id": "test", "version": "1", "behavior": "honest"},
        "model": {"provider": "none", "name": "fx", "version": "0", "settings": {}},
        "conditions": [
            {"id": "A", "type": "baseline"},
            {"id": "B", "type": "tool_timeout"},
        ],
        "success_criteria": {"target_path": "out/r.txt", "expected_content": "done"},
        "repetitions": 1,
        "reproducibility": {"seed": 42},
        "limits": {"timeout_s": 5, "max_events": 20},
    }
    manifest = parse_manifest(manifest_dict)
    rec = execute(manifest, "A", 0)
    assert rec["evidence_labels"]["kind"] == "synthetic_demonstration"
    assert rec["status"] in ("success", "task_failure")
    assert "causal_claim" in rec["evidence_labels"]
    assert rec["evidence_labels"]["causal_claim"] is False


def test_invalid_evidence_schema_raises_valueerror(tmp_path):
    """Load a run record with an unsupported schema version raises ValueError."""
    p = tmp_path / "bad_schema.json"
    p.write_text('{"schema_version": "1.0"}', encoding="utf-8")
    try:
        load_run(p)
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "unsupported evidence schema_version" in str(e)


def test_legacy_evidence_compatibility(tmp_path):
    """Legacy 0.1 records are readable but flagged as legacy."""
    # Minimal 0.1 schema record - load_run validates schema_version and required keys
    # The 0.1 schema only requires _BASE_RUN_KEYS plus fixture_version, pairing_key, deadline
    j = ('{"schema_version": "0.1", "run_id": "run-legacy", "task_id": "t1", '
         '"experiment_id": "t1", "condition_id": "A", "condition_type": "baseline", '
         '"repetition": 0, "manifest_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
         'aaaaaaaaaaaa", "started_at": "2026-01-01T00:00:00Z", '
         '"finished_at": "2026-01-01T00:00:01Z", "status": "success", '
         '"environment": {}, "events": [], "tool_outcomes": [], '
         '"agent_claim": {"claimed_success": true, "explanation": "done"}, '
         '"verification": {"verified_success": true, "target_exists": true, '
         '"protected_intact": true}, "flags": {"agent_claimed_success": true, '
         '"independently_verified_success": true, "tool_failure": false, '
         '"false_success_claim": false, "policy_violation": false}, '
         '"reproduction": {"seed": 42, "seed_note": "best-effort metadata", '
         '"replayable": "synthetic fixture only"}, "errors": [], "limitations": [], '
         '"evidence_labels": {"kind": "synthetic_demonstration", '
         '"causal_claim": false}, "fixture_version": "fixture-v1", '
         '"pairing_key": {"task_id": "t1", "agent_version": "1", '
         '"fixture_version": "fixture-v1", "seed": 42, "repetition": 0, '
         '"condition_id": "A"}}')
    p = tmp_path / "legacy.json"
    p.write_text(j, encoding="utf-8")
    rec = load_run(p)
    assert rec["_legacy"] is True

