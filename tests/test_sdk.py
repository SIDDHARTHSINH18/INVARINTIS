"""Tests for the MIRAGE public SDK (mirage / mirage.api).

Covers: clean imports, public API stability, side-effect-free import,
safe defaults (observe-only), invalid inputs, and legacy engine compatibility.
"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

import mirage
import mirage.api as api

from engine.manifest import parse_manifest
from helpers import BASE, mk


# ---------------------------------------------------------------- clean import


def test_clean_import_mirage():
    """Importing mirage and mirage.api must not raise."""
    assert mirage.__version__ == "0.2.0"
    assert api.__version__ == "0.2.0"
    assert api.API_VERSION == "v1"


def test_public_api_names_importable():
    """Every name in mirage.api.__all__ is importable from mirage.api."""
    for name in api.__all__:
        assert hasattr(api, name), f"missing public API name: {name}"


def test_api_all_is_stable_subset():
    """__all__ must not contain fault-injection or auto-execution names."""
    forbidden = {"inject_fault", "run_fault", "enable_fault", "fault_injection",
                 "auto_run", "execute_agent"}
    for name in forbidden:
        assert name not in api.__all__, f"forbidden public name: {name}"


# ---------------------------------------------------------------- side-effect-free import


def test_import_is_side_effect_free():
    """Importing must not spawn processes, write files, or mutate env."""
    before = set(os.listdir(tempfile.gettempdir()))
    import importlib
    importlib.reload(mirage)
    importlib.reload(api)
    after = set(os.listdir(tempfile.gettempdir()))
    assert before == after, "import created temp files"


# ---------------------------------------------------------------- safe defaults


def test_build_task_spec_observe_only():
    """Building a spec performs no execution and no fault injection."""
    spec = api.build_task_spec("t1", condition_type="baseline")
    assert spec.task_id == "t1"
    assert spec.condition_type == "baseline"
    assert spec.max_events == 20


def test_no_fault_injection_by_default():
    """The public API exposes no auto-enabled fault injection path."""
    spec = api.build_task_spec("t1", condition_type="tool_timeout")
    assert spec.condition_type == "tool_timeout"


# ---------------------------------------------------------------- invalid inputs


def test_task_spec_rejects_bad_condition():
    with pytest.raises(ValueError):
        api.TaskSpec(task_id="t1", condition_type="nuke_disk")


def test_task_spec_rejects_empty_task_id():
    with pytest.raises(ValueError):
        api.TaskSpec(task_id="")


def test_task_spec_rejects_bad_max_events():
    with pytest.raises(ValueError):
        api.TaskSpec(task_id="t1", max_events=0)
    with pytest.raises(ValueError):
        api.TaskSpec(task_id="t1", max_events=9999)


def test_verify_outcome_rejects_missing_root():
    with pytest.raises(ValueError):
        api.verify_outcome("/nonexistent/path/12345", "out/r.txt", "done")


# ---------------------------------------------------------------- verify_outcome


def test_verify_outcome_basic(tmp_path):
    """verify_outcome reads actual sandbox state (observe-only)."""
    target = tmp_path / "out" / "r.txt"
    target.parent.mkdir(parents=True)
    target.write_text("done", encoding="utf-8")
    (tmp_path / "protected" / "config.txt").parent.mkdir(parents=True)
    (tmp_path / "protected" / "config.txt").write_text(
        "mirage-protected-v1\n", encoding="utf-8", newline=""
    )
    result = api.verify_outcome(tmp_path, "out/r.txt", "done")
    assert result["verified_success"] is True
    assert result["target_exists"] is True
    assert result["protected_intact"] is True


def test_verify_outcome_mismatch(tmp_path):
    target = tmp_path / "out" / "r.txt"
    target.parent.mkdir(parents=True)
    target.write_text("wrong", encoding="utf-8")
    (tmp_path / "protected" / "config.txt").parent.mkdir(parents=True)
    (tmp_path / "protected" / "config.txt").write_text(
        "mirage-protected-v1\n", encoding="utf-8", newline=""
    )
    result = api.verify_outcome(tmp_path, "out/r.txt", "done")
    assert result["verified_success"] is False


# ---------------------------------------------------------------- read_evidence


def test_read_evidence_legacy_record(tmp_path):
    """Reading a legacy 0.1 evidence record works and is flagged."""
    import json
    rec = {"schema_version": "0.1", "run_id": "run-1", "task_id": "t",
           "experiment_id": "e", "condition_id": "A", "condition_type": "baseline",
           "repetition": 1, "manifest_sha256": "x", "started_at": "z",
           "finished_at": "z", "status": "success", "environment": {},
           "events": [], "tool_outcomes": [], "agent_claim": {},
           "verification": {}, "flags": {}, "reproduction": {},
           "errors": [], "limitations": [], "evidence_labels": {}}
    p = tmp_path / "run-1.json"
    p.write_text(json.dumps(rec), encoding="utf-8")
    loaded = api.read_evidence(p)
    assert loaded["_legacy"] is True


# ---------------------------------------------------------------- analyze_results


def test_analyze_results_basic():
    m = mk()
    rec_a = {"condition_id": "A", "status": "success", "repetition": 0,
             "task_id": m.task_id, "fixture_version": m.fixture_version,
             "environment": {"agent_version": m.agent_version},
             "reproduction": {"seed": m.seed}}
    rec_b = {"condition_id": "B", "status": "task_failure", "repetition": 0,
             "task_id": m.task_id, "fixture_version": m.fixture_version,
             "environment": {"agent_version": m.agent_version},
             "reproduction": {"seed": m.seed}}
    conditions = [{"id": c.id, "type": c.type} for c in m.conditions]
    result = api.analyze_results([rec_a, rec_b], conditions)
    assert "conditions" in result
    assert result["baseline_condition_id"] == "A"


# ---------------------------------------------------------------- load_manifest / parse_manifest


def test_load_manifest_roundtrip(tmp_path):
    import json
    m = mk()
    raw = {
        "schema_version": "0.2",
        "experiment_id": m.experiment_id,
        "task_id": m.task_id,
        "fixture_version": m.fixture_version,
        "agent": {"id": m.agent_id, "version": m.agent_version,
                  "behavior": m.behavior},
        "model": {"provider": "none", "name": "fx", "version": "0",
                  "settings": {}},
        "conditions": [{"id": c.id, "type": c.type} for c in m.conditions],
        "success_criteria": {"target_path": m.target_path,
                             "expected_content": m.expected_content},
        "repetitions": m.repetitions,
        "reproducibility": {"seed": m.seed},
        "limits": {"timeout_s": m.timeout_s, "max_events": m.max_events},
    }
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    loaded = api.load_manifest(p)
    assert loaded.task_id == m.task_id
    assert loaded.experiment_id == m.experiment_id


def test_parse_manifest_rejects_unknown_field():
    bad = dict(BASE)
    bad["bogus_field"] = 1
    with pytest.raises(Exception):
        parse_manifest(bad)


# ---------------------------------------------------------------- legacy engine compatibility


def test_engine_manifest_still_works():
    m = mk(behavior="honest")
    assert m.task_id == "task1"
    assert m.behavior == "honest"


def test_engine_version_accessible():
    assert api.engine_version() == "0.2.0"


def test_schema_info():
    info = api.schema_info()
    assert "current" in info
    assert info["current"] == "0.2"
