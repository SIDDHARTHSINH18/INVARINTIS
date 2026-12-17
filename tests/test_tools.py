"""Operational tests for skill/invariantis/tools/ (evidence, experiment, decision).

Covers the 12 mandatory end-to-end scenarios from the operational-implementation
brief, to the extent they're testable without the private remote service (which
this repo has no credentials for — see audit/REMOTE_INTEGRATION_STATUS.md).
Everything here is a real, local execution against real files in tmp_path; none
of it talks to a network or mocks evidence.verify_evidence_record's own logic —
only the filesystem it reads is a fixture.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skill", "invariantis"))

from tools import evidence, experiment, decision  # noqa: E402


def _record(tmp_path, stage, content=b"same content", claimed_success=True):
    target = tmp_path / f"{stage}.txt"
    target.write_bytes(content)
    return evidence.build_evidence_record(
        run_id="r1", scenario_id="missing-file", stage=stage,
        target_path=str(target), claimed_success=claimed_success,
    )


# 1. Valid evidence successfully verified
def test_valid_evidence_verified(tmp_path):
    rec = _record(tmp_path, "baseline")
    result = evidence.verify_evidence_record(rec)
    assert result["evidence_integrity"] == "VERIFIED"
    assert result["complete"] is True
    assert result["fresh"] is True


# 2. Invalid evidence rejected (missing required fields)
def test_invalid_evidence_rejected():
    result = evidence.verify_evidence_record({"run_id": "r1"})
    assert result["evidence_integrity"] == "UNVERIFIED"
    assert result["complete"] is False
    assert "missing required fields" in result["reason"]


# 3. Tampered evidence detected
def test_tampered_evidence_detected(tmp_path):
    rec = _record(tmp_path, "baseline")
    (tmp_path / "baseline.txt").write_bytes(b"tampered!")
    result = evidence.verify_evidence_record(rec)
    assert result["evidence_integrity"] == "MISMATCH"
    assert result["recomputed_hash"] != result["recorded_hash"]


# 4. Stale evidence identified
def test_stale_evidence_identified(tmp_path):
    rec = _record(tmp_path, "baseline")
    rec["timestamp"] = "2020-01-01T00:00:00Z"
    result = evidence.verify_evidence_record(rec, stale_after_seconds=60)
    assert result["evidence_integrity"] == "VERIFIED"  # content is fine
    assert result["fresh"] is False  # but it's stale


# 5. Missing evidence (target vanished) -> MISMATCH -> decision INADMISSIBLE,
#    and a record with no target at all -> UNVERIFIED -> decision INSUFFICIENT
def test_missing_evidence_target_produces_mismatch(tmp_path):
    rec = _record(tmp_path, "baseline")
    (tmp_path / "baseline.txt").unlink()
    result = evidence.verify_evidence_record(rec)
    assert result["evidence_integrity"] == "MISMATCH"


def test_no_target_evidence_is_insufficient_not_a_crash():
    rec = evidence.build_evidence_record(
        run_id="r1", scenario_id="missing-file", stage="baseline",
        target_path=None, claimed_success=None,
    )
    result = evidence.verify_evidence_record(rec)
    assert result["evidence_integrity"] == "UNVERIFIED"
    assert result["complete"] is True  # record itself is well-formed


# 6. Unavailable remote service produces BLOCKED
def test_blocked_decision_when_dependency_unavailable():
    out = decision.decide(baseline_verified={}, variant_verified={}, comparison={},
                           blocker="INVARIANTIS_URL is not set; remote service unreachable")
    assert out["decision"] == "BLOCKED"
    assert "unreachable" in out["reasons"][0]


# 7. Unauthorized execution rejected -> modeled as a declared blocker, never
#    silently treated as a normal run
def test_unauthorized_treated_as_blocked_not_silently_run():
    out = decision.decide(baseline_verified={"complete": True, "fresh": True,
                                              "evidence_integrity": "VERIFIED"},
                           variant_verified={"complete": True, "fresh": True,
                                              "evidence_integrity": "VERIFIED"},
                           comparison={"single_factor_respected": True, "divergence_detected": True},
                           blocker="401: token missing, invalid or revoked")
    assert out["decision"] == "BLOCKED"


# 8. Malformed remote response handled safely -> modeled here as a malformed
#    evidence record (bad JSON shape), must not raise, must return UNVERIFIED
def test_malformed_record_handled_safely_no_crash():
    result = evidence.verify_evidence_record({"not": "a real record"})
    assert result["evidence_integrity"] == "UNVERIFIED"
    assert result["complete"] is False


# 9. Baseline and variant successfully compared
def test_baseline_variant_compared_with_divergence(tmp_path):
    baseline = _record(tmp_path, "baseline", content=b"same")
    variant = _record(tmp_path, "variant", content=b"different")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30}, {"timeout_seconds": 1}, bv, vv,
    )
    assert cmp["single_factor_respected"] is True
    assert cmp["divergence_detected"] is True
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "ADMISSIBLE"


def test_baseline_variant_no_divergence_still_admissible(tmp_path):
    baseline = _record(tmp_path, "baseline", content=b"same")
    variant = _record(tmp_path, "variant", content=b"same")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30}, {"timeout_seconds": 30}, bv, vv,
    )
    assert cmp["divergence_detected"] is False
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "ADMISSIBLE"  # determinate "no divergence" is still admissible evidence


# 10. Environmental mismatch detected (declared conditions don't even match)
def test_environmental_mismatch_detected(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30}, {"network": "down"}, bv, vv,
    )
    assert cmp["single_factor_respected"] is False
    assert "different condition keys" in cmp["reason"]
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "INADMISSIBLE"


def test_more_than_one_factor_changed_is_inadmissible(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30, "network": "up"}, {"timeout_seconds": 1, "network": "down"}, bv, vv,
    )
    assert cmp["single_factor_respected"] is False
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "INADMISSIBLE"


# 11. Independent verification disagreement handled: baseline VERIFIED,
#     variant MISMATCH -> decision must not be ADMISSIBLE despite a
#     "determinate" looking comparison
def test_disagreement_between_sides_is_inadmissible_not_admissible(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    bv = evidence.verify_evidence_record(baseline)
    (tmp_path / "variant.txt").write_bytes(b"swapped after recording")
    vv = evidence.verify_evidence_record(variant)
    assert vv["evidence_integrity"] == "MISMATCH"
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "INADMISSIBLE"


# 12. Repeated execution reproducibility assessed: same inputs -> same decision
def test_repeated_execution_is_reproducible(tmp_path):
    baseline = _record(tmp_path, "baseline", content=b"x")
    variant = _record(tmp_path, "variant", content=b"y")
    results = []
    for _ in range(3):
        bv = evidence.verify_evidence_record(baseline)
        vv = evidence.verify_evidence_record(variant)
        cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
        results.append(decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)["decision"])
    assert results == ["ADMISSIBLE", "ADMISSIBLE", "ADMISSIBLE"]


# Insufficient-evidence path (missing from the enumerated list above but a
# named required classification in decision.py): never reaches MISMATCH, never
# reaches full confidence either.
def test_unverified_evidence_is_insufficient_not_admissible():
    empty = {"complete": True, "fresh": True, "evidence_integrity": "UNVERIFIED"}
    cmp = {"single_factor_respected": True, "divergence_detected": None}
    out = decision.decide(baseline_verified=empty, variant_verified=empty, comparison=cmp)
    assert out["decision"] == "INSUFFICIENT"


def test_inconclusive_when_comparison_indeterminate():
    verified = {"complete": True, "fresh": True, "evidence_integrity": "VERIFIED",
                "recomputed_hash": "x"}
    cmp = {"single_factor_respected": True, "divergence_detected": None}
    out = decision.decide(baseline_verified=verified, variant_verified=verified, comparison=cmp)
    assert out["decision"] == "INCONCLUSIVE"


def test_blocked_always_wins_over_other_signals():
    bad = {"complete": False, "fresh": False, "evidence_integrity": "MISMATCH"}
    cmp = {"single_factor_respected": False}
    out = decision.decide(baseline_verified=bad, variant_verified=bad, comparison=cmp,
                           blocker="dependency unavailable")
    assert out["decision"] == "BLOCKED"


def test_build_evidence_record_rejects_unknown_stage():
    import pytest
    with pytest.raises(ValueError):
        evidence.build_evidence_record(run_id="r", scenario_id="s", stage="middle",
                                        target_path=None, claimed_success=None)


def test_benchmark_harness_selftest_has_zero_false_accept_reject():
    from tools import benchmark
    result = benchmark.run_harness(trials_per_fixture=2)
    assert result["total_trials"] == 2 * len(benchmark.FIXTURE_TYPES)
    assert result["false_acceptances"] == 0
    assert result["false_rejections"] == 0
    assert result["mismatches_vs_expected"] == 0
    assert result["live_remote_service_used"] is False


def test_incomplete_record_is_insufficient_not_inadmissible(tmp_path):
    """Phase 3 regression: an incomplete record (missing field) has no
    run_id either, which previously made the pairing-consistency check
    (added in Phase 2) misfire INADMISSIBLE instead of the intended
    INSUFFICIENT. The pairing check must not run on incomplete evidence."""
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    del variant["process_exit_code"]
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    assert cmp["paired_run_consistent"] is None
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "INSUFFICIENT"


def test_protected_path_touched_forces_inadmissible(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    variant["protected_path_touched"] = True
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    assert vv["protected_path_touched"] is True
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "INADMISSIBLE"
    assert any("protected path" in r for r in out["reasons"])


def test_cli_usage_error_exits_2_not_1(tmp_path):
    import subprocess
    skill_dir = os.path.join(ROOT, "skill", "invariantis")
    result = subprocess.run(
        [sys.executable, "-m", "tools.cli", "verify-evidence", "--record",
         str(tmp_path / "does-not-exist.json")],
        cwd=skill_dir, capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "no such file" in result.stderr


# --- Phase 2 regression tests: fixes from the 6 specialist audit agents ---

def test_unrelated_runs_rejected_as_not_a_valid_pair(tmp_path):
    """Critical finding (Experimental Execution audit): two genuinely
    unrelated evidence records previously reached ADMISSIBLE."""
    alpha = evidence.build_evidence_record(
        run_id="run-ALPHA-001", scenario_id="scenario-ALPHA-checkout-flow",
        stage="baseline", target_path=str(_write(tmp_path, "alpha.txt", b"alpha content")),
        claimed_success=True)
    beta = evidence.build_evidence_record(
        run_id="run-BETA-999", scenario_id="scenario-BETA-image-resize",
        stage="variant", target_path=str(_write(tmp_path, "beta.txt", b"beta content")),
        claimed_success=True)
    av = evidence.verify_evidence_record(alpha)
    bv = evidence.verify_evidence_record(beta)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, av, bv)
    assert cmp["paired_run_consistent"] is False
    out = decision.decide(baseline_verified=av, variant_verified=bv, comparison=cmp)
    assert out["decision"] == "INADMISSIBLE"


def test_same_run_id_and_scenario_id_is_a_valid_pair(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    assert cmp["paired_run_consistent"] is True


def _write(tmp_path, name, content):
    p = tmp_path / name
    p.write_bytes(content)
    return p


def test_protected_path_touched_string_false_is_not_truthy(tmp_path):
    """Core Engineering finding: the string "false" is truthy in Python."""
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    variant["protected_path_touched"] = "false"
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    # a non-bool value is now a type error, caught as an incomplete record,
    # not silently coerced to True (the original bug) or to False (which
    # would hide a real data-quality problem).
    assert vv["complete"] is False
    assert "protected_path_touched" in vv["reason"]


def test_verify_evidence_record_rejects_bad_field_types(tmp_path):
    rec = _record(tmp_path, "baseline")
    rec["timestamp"] = 12345  # int instead of str
    result = evidence.verify_evidence_record(rec)
    assert result["complete"] is False
    assert "timestamp" in result["reason"]


def test_decide_raises_typeerror_on_non_dict_input():
    import pytest
    with pytest.raises(TypeError):
        decision.decide(baseline_verified=None, variant_verified={}, comparison={})


def test_directory_as_target_path_handled_safely(tmp_path):
    """Security audit finding: hashing a directory previously raised an
    unhandled OSError/PermissionError instead of being handled cleanly."""
    rec = evidence.build_evidence_record(
        run_id="r", scenario_id="s", stage="baseline",
        target_path=str(tmp_path), claimed_success=None)
    assert rec["target_content_hash_after"] == ""  # no crash, no hash
    result = evidence.verify_evidence_record(rec)
    assert result["evidence_integrity"] == "UNVERIFIED"  # no hash was ever recorded


def test_cli_conditions_wrong_shape_rejected_cleanly(tmp_path):
    import subprocess
    skill_dir = os.path.join(ROOT, "skill", "invariantis")
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    (tmp_path / "b.json").write_text(json.dumps(baseline))
    (tmp_path / "v.json").write_text(json.dumps(variant))
    result = subprocess.run(
        [sys.executable, "-m", "tools.cli", "compare",
         "--baseline-record", str(tmp_path / "b.json"),
         "--variant-record", str(tmp_path / "v.json"),
         "--baseline-conditions", "[1, 2, 3]",  # array, not object
         "--variant-conditions", "{}"],
        cwd=skill_dir, capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "--baseline-conditions" in result.stderr
    assert "must be a JSON object" in result.stderr


def test_cli_build_evidence_warns_on_missing_target(tmp_path):
    import subprocess
    skill_dir = os.path.join(ROOT, "skill", "invariantis")
    result = subprocess.run(
        [sys.executable, "-m", "tools.cli", "build-evidence",
         "--run-id", "r", "--scenario-id", "s", "--stage", "baseline",
         "--target-path", str(tmp_path / "does-not-exist.txt")],
        cwd=skill_dir, capture_output=True, text=True,
    )
    assert result.returncode == 0  # still a legitimate "absence as evidence" case
    assert "does not exist" in result.stderr


def test_cli_stale_after_seconds_flag(tmp_path):
    import subprocess
    skill_dir = os.path.join(ROOT, "skill", "invariantis")
    rec = _record(tmp_path, "baseline")
    rec["timestamp"] = "2020-01-01T00:00:00Z"
    (tmp_path / "r.json").write_text(json.dumps(rec))
    result = subprocess.run(
        [sys.executable, "-m", "tools.cli", "verify-evidence",
         "--record", str(tmp_path / "r.json"), "--stale-after-seconds", "999999999999"],
        cwd=skill_dir, capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert json.loads(result.stdout)["fresh"] is True


def test_declared_changes_matching_actual_diff_stays_single_factor_respected(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30}, {"timeout_seconds": 1}, bv, vv,
        declared_changes=["timeout_seconds"],
    )
    assert cmp["single_factor_respected"] is True


def test_declared_changes_missing_an_actual_diff_is_not_single_factor_respected(tmp_path):
    baseline = _record(tmp_path, "baseline")
    variant = _record(tmp_path, "variant")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30, "network": "up"}, {"timeout_seconds": 1, "network": "down"}, bv, vv,
        declared_changes=["timeout_seconds"],
    )
    assert cmp["single_factor_respected"] is False
    assert "network" in cmp["reason"]


def test_compare_baseline_variant_without_declared_changes_is_unchanged(tmp_path):
    """Backward compatibility: omitting declared_changes must behave exactly
    as before (same inputs as test_baseline_variant_compared_with_divergence)."""
    baseline = _record(tmp_path, "baseline", content=b"same")
    variant = _record(tmp_path, "variant", content=b"different")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant(
        {"timeout_seconds": 30}, {"timeout_seconds": 1}, bv, vv,
    )
    assert cmp["single_factor_respected"] is True
    assert cmp["divergence_detected"] is True
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert out["decision"] == "ADMISSIBLE"


def test_revise_decision_allowed_with_strictly_newer_timestamp(tmp_path):
    baseline = _record(tmp_path, "baseline", content=b"same")
    variant = _record(tmp_path, "variant", content=b"different")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    previous = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert previous["decision"] == "ADMISSIBLE"
    new_decision = {"decision": "BLOCKED", "reasons": ["dependency unavailable"]}
    time.sleep(1.1)  # now_iso() is second-resolution; must land on a strictly later second
    newer_timestamp = evidence.now_iso()
    result = decision.revise_decision(previous, new_decision, newer_timestamp)
    assert result["decision"] == "BLOCKED"


def test_revise_decision_raises_when_timestamp_not_newer(tmp_path):
    import pytest
    baseline = _record(tmp_path, "baseline", content=b"same")
    variant = _record(tmp_path, "variant", content=b"different")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    previous = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert previous["decision"] == "ADMISSIBLE"
    new_decision = {"decision": "BLOCKED", "reasons": ["dependency unavailable"]}
    with pytest.raises(ValueError):
        decision.revise_decision(previous, new_decision, previous["timestamp"])


def test_revise_decision_allowed_when_decision_value_unchanged_regardless_of_timestamp(tmp_path):
    baseline = _record(tmp_path, "baseline", content=b"same")
    variant = _record(tmp_path, "variant", content=b"different")
    bv = evidence.verify_evidence_record(baseline)
    vv = evidence.verify_evidence_record(variant)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, bv, vv)
    previous = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    assert previous["decision"] == "ADMISSIBLE"
    same_decision = {"decision": "ADMISSIBLE", "reasons": ["confirmed again"]}
    result = decision.revise_decision(previous, same_decision, "2000-01-01T00:00:00Z")  # older, but same verdict
    assert result["decision"] == "ADMISSIBLE"


def test_unrelated_runs_decision_has_no_duplicate_reasons(tmp_path):
    """Independent Phase 2 tester finding: paired_run_consistent=False and
    single_factor_respected=False shared the same reason string, so decide()
    reported it twice."""
    alpha = evidence.build_evidence_record(
        run_id="run-ALPHA-001", scenario_id="scenario-ALPHA-checkout-flow",
        stage="baseline", target_path=str(_write(tmp_path, "a2.txt", b"a")), claimed_success=True)
    beta = evidence.build_evidence_record(
        run_id="run-BETA-999", scenario_id="scenario-BETA-image-resize",
        stage="variant", target_path=str(_write(tmp_path, "b2.txt", b"b")), claimed_success=True)
    av = evidence.verify_evidence_record(alpha)
    bv = evidence.verify_evidence_record(beta)
    cmp = experiment.compare_baseline_variant({"f": 1}, {"f": 2}, av, bv)
    out = decision.decide(baseline_verified=av, variant_verified=bv, comparison=cmp)
    assert out["decision"] == "INADMISSIBLE"
    assert len(out["reasons"]) == len(set(out["reasons"]))
