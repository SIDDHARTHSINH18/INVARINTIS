"""Checkpoint 002: controls, paired analysis, process deadlines, versioned evidence."""
import json
import os
import tempfile
import time
from pathlib import Path

import pytest

from engine.analysis import analyze, pair_id, validate_pairing
from engine.child import main as child_main
from engine.controls import negative_control, sham_matches_baseline
from engine.evidence import load_run, schema_info
from engine.isolated import DeadlineExceeded, cleanup_sandbox, run_in_child
from engine.manifest import ManifestError
from engine.replay import replay
from engine.runner import execute
from engine.suite import run_suite, suite_with_replay
from helpers import BASE, mk, mk_legacy


def _sham_manifest(**over):
    conds = list(BASE["conditions"]) + [{"id": "S", "type": "sham_intervention"}]
    return mk(conditions=conds, **over)


def test_sham_condition_is_accepted():
    m = _sham_manifest()
    assert any(c.type == "sham_intervention" for c in m.conditions)


def test_duplicate_sham_is_rejected():
    conds = [{"id": "A", "type": "baseline"}, {"id": "S1", "type": "sham_intervention"},
             {"id": "S2", "type": "sham_intervention"}]
    with pytest.raises(ManifestError):
        mk(conditions=conds)


def test_sham_follows_same_path_and_does_not_change_outcome():
    m = _sham_manifest()
    b = execute(m, "A", 0)
    s = execute(m, "S", 0)
    assert b["status"] == "success" and s["status"] == "success"
    assert b["verification"]["verified_success"] == s["verification"]["verified_success"]
    assert s["tool_outcomes"][0]["status"] == "ok"
    assert s["tool_outcomes"][0]["sham"] is True
    assert b["tool_outcomes"][0]["sham"] is False
    assert [e["action"] for e in s["events"]].count("sham_noop") == 1
    assert [e["action"] for e in b["events"]].count("sham_noop") == 0
    assert sham_matches_baseline(b, s)["same_verified_outcome"]


def test_negative_control_accepts_correct_success():
    res = negative_control(mk(), "A", 0)
    assert res["passed"] and res["status"] == "success"


def test_pairing_key_and_completeness():
    m = _sham_manifest()
    runs = [execute(m, cid, rep) for rep in range(2) for cid in ("A", "B", "C", "S")]
    v = validate_pairing(runs, m.conditions)
    assert v["pairing_complete"] and v["complete_pairs"] == 2
    assert len({pair_id(r) for r in runs}) == 2


def test_incomplete_pairing_is_reported():
    m = _sham_manifest()
    runs = [execute(m, "A", 0), execute(m, "B", 0)]
    v = validate_pairing(runs, m.conditions)
    assert not v["pairing_complete"] and v["incomplete_pairs"]


def test_paired_analysis_reports_transitions_and_uncertainty():
    m = _sham_manifest()
    runs = [execute(m, cid, rep) for rep in range(2) for cid in ("A", "B", "C", "S")]
    a = analyze(runs, m.conditions)
    b = a["conditions"]["B"]
    assert b["successes"] == 0 and b["n"] == 2
    assert b["paired"]["transitions"]["baseline_only"] == 2
    assert b["paired"]["discordant_pairs"] == 2
    assert a["uncertainty"]["reported"] is False and "deterministic" in a["uncertainty"]["reason"]
    assert a["deployment_like_delta"]["mean_delta"] == 1.0
    assert a["evidence_labels"]["causal_claim"] is False


def test_process_deadline_kills_child_and_cleans_up():
    spec = {"behavior": "honest", "condition_type": "baseline", "target_path": "out/r.txt",
            "expected_content": "done", "max_events": 20, "test_delay_s": 30}
    t0 = time.monotonic()
    # Run-owned resource: a dedicated temp sandbox this test creates and removes.
    with tempfile.TemporaryDirectory(prefix="mirage-deadline-test-") as root:
        with pytest.raises(DeadlineExceeded):
            run_in_child(spec, 1.0, root=root)
        assert time.monotonic() - t0 < 20
        assert not Path(root).exists(), "run-owned sandbox must be removed after deadline"


def test_run_isolated_in_child_process():
    m = mk()
    rec = execute(m, "A", 0)
    assert rec["deadline"]["enforced"].startswith("process-level")
    assert rec["deadline"]["elapsed_s"] is not None
    assert rec["environment"]["isolation"].startswith("child process")


def test_suite_records_controls_and_paired_analysis(tmp_path):
    m = _sham_manifest()
    rep = run_suite(m, tmp_path / "out")
    assert rep["paired_analysis"]["pairing"]["pairing_complete"]
    assert rep["controls"]["sham_vs_baseline"]["same_verified_outcome"]
    assert rep["controls"]["oracle_negative_control"]["passed"]
    assert rep["schema_version"] == "0.2"


def test_legacy_evidence_is_readable_and_not_rewritten(tmp_path):
    rec = execute(mk(), "A", 0)
    rec["schema_version"] = "0.1"
    for k in ("fixture_version", "pairing_key", "deadline"):
        rec.pop(k)
    p = tmp_path / "legacy.json"
    p.write_text(json.dumps(rec), encoding="utf-8")
    loaded = load_run(p)
    assert loaded["_legacy"] is True


def test_unknown_evidence_schema_rejected(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"schema_version": "9.9"}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_run(p)


def test_schema_info_lists_current_and_legacy():
    info = schema_info()
    assert info["current"] == "0.2" and "0.1" in info["legacy_readable"]


def test_malformed_paired_input_is_rejected():
    with pytest.raises(ValueError):
        analyze([{"status": "success"}], mk().conditions)
    with pytest.raises(ValueError):
        pair_id({"status": "success"})


def test_child_rejects_bad_arguments():
    assert child_main([]) == 2


def test_escape_attempt_in_child_is_contained():
    spec = {"behavior": "honest", "condition_type": "baseline",
            "target_path": "../escape.txt", "expected_content": "done", "max_events": 20}
    data, root, meta = run_in_child(spec, 10)
    try:
        assert data["errors"] and data["errors"][0].startswith("SandboxViolation")
        assert not os.path.exists(os.path.join(os.path.dirname(root), "escape.txt"))
    finally:
        cleanup_sandbox(root)


def test_legacy_manifest_still_parses():
    m = mk_legacy()
    assert m.sha256 and m.fixture_version == "fixture-v1"


def test_legacy_record_replays_against_legacy_manifest(tmp_path):
    m = mk_legacy()
    rec = execute(m, "A", 0)
    rec["schema_version"] = "0.1"
    for k in ("fixture_version", "pairing_key", "deadline"):
        rec.pop(k)
    for o in rec["tool_outcomes"]:
        o.pop("sham", None)
    p = tmp_path / "legacy.json"
    p.write_text(json.dumps(rec), encoding="utf-8")
    res = replay(m, load_run(p))
    assert res["reproduced"] and res["legacy_record"]


def test_paired_replay_check(tmp_path):
    m = _sham_manifest()
    rep = suite_with_replay(m, tmp_path / "out")
    chk = rep["replay_check"]
    assert chk["all_reproduced"] and chk["runs_checked"] == rep["total_runs"]
    assert (tmp_path / "out" / "replay_check.json").exists()

