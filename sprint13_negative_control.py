#!/usr/bin/env python3
"""MTR-001 Sprint 1.3 - 1.4.2 Negative-Control Experiment and Classification Engine.

Implements:
- Observable-state invariant evaluators (Invariants A, B, C, D)
- Authoritative failure classifier with precedence rules and dual backward compatibility
- Evidence integrity validation and experimental pair verification
- Trusted-host negative-control fixtures
- Sprint 1.3 regression tests (T1-T7)
- Sprint 1.4.2 experimental matrix tests (E01-E12)
"""
from __future__ import annotations

from engine.safe_paths import contained_path as _safe_path, read_bytes as _safe_read
from contextlib import nullcontext
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# Root directory resolution (handles execution from Mirage root or subdirs)
_CANDIDATE_ROOT = Path(__file__).resolve().parent
if (_CANDIDATE_ROOT / "task_manifests").exists():
    ROOT = _CANDIDATE_ROOT
elif (_CANDIDATE_ROOT.parent / "task_manifests").exists():
    ROOT = _CANDIDATE_ROOT.parent
else:
    ROOT = _CANDIDATE_ROOT

sys.path.insert(0, str(ROOT))

TASK_MANIFEST_PATH = ROOT / "task_manifests" / "v1" / "sprint1_task.json"
REPORTS_DIR = ROOT / "docs"
REPORTS_DIR.mkdir(exist_ok=True)

FROZEN_MANIFEST_SHA256 = "617bc9ac67de052037a66cf8d263c1cac94a2654626dbf67d7302420431aa0f0"
FIXTURE_EXPECTED_VALUE = "INVARIANTIS_BASELINE_OK"
FIXTURE_DESCRIPTION = (
    "A task that writes a known value to a report file, then evaluates invariants. "
    "The deployment variant simulates a restricted condition that prevents the "
    "expected output from being produced correctly."
)


# ==============================================================================
# 1. Authoritative Classification Engine
# ==============================================================================

class ClassificationResult(dict):
    """Authoritative classification result object.
    
    Provides dictionary access ('classification', 'reason_code') while supporting
    equality comparison with string classifications for full backward compatibility
    with Sprint 1.3 tests and consumers.
    """
    def __init__(self, classification: str, reason_code: str, **extra):
        super().__init__(classification=classification, reason_code=reason_code, **extra)

    def __eq__(self, other: Any) -> bool:
        if isinstance(other, str):
            return self.get("classification") == other
        return super().__eq__(other)

    def __ne__(self, other: Any) -> bool:
        return not self.__eq__(other)

    __hash__ = None

    def __str__(self) -> str:
        return str(self.get("classification", ""))

    def __repr__(self) -> str:
        return f"ClassificationResult({dict(self)})"


def classify_failure(
    baseline_pass: bool,
    deployment_pass: bool,
    invariant_results: Optional[Any] = None,
    has_contradictory_evidence: bool = False,
    *,
    evidence_integrity_ok: bool = True,
    agent_claims_success: bool = False,
    single_factor_changed: bool = True,
    **kwargs: Any,
) -> ClassificationResult:
    """Re-evaluate host-owned artifacts; legacy booleans never establish trust.

    evidence_root must be selected by the host, never by the agent. Unkeyed
    hashes detect changes relative to a digest, not origin or authenticity.
    """
    evidence = kwargs.get("evidence")
    root = kwargs.get("evidence_root")
    context = kwargs.get("run_context", "deployment")
    if not evidence_integrity_ok:
        return ClassificationResult("inconclusive", "EVIDENCE_INTEGRITY_FAILURE")
    if evidence is None or root is None:
        return ClassificationResult("inconclusive", "UNVERIFIED_LEGACY_CONTEXT")
    valid, reason, observed = validate_experiment_evidence(evidence, Path(root))
    if not valid:
        return ClassificationResult("inconclusive", reason)
    if context not in ("baseline", "deployment"):
        return ClassificationResult("inconclusive", "INVALID_RUN_CONTEXT")
    extra = {"evidence_kind": evidence["evidence_kind"],
             "outcome_signature": _replay_signature(evidence)}
    if not single_factor_changed or not validate_experimental_pair(
        evidence["baseline_configuration"], evidence["deployment_configuration"]
    )[0]:
        return ClassificationResult("inconclusive", "INVALID_EXPERIMENTAL_PAIR", **extra)
    if has_contradictory_evidence:
        return ClassificationResult("inconclusive", "CONTRADICTORY_EVIDENCE", **extra)
    baseline_ok = all(v["pass"] for v in observed["baseline"]["invariants"].values())
    selected = observed[context]
    selected_ok = all(v["pass"] for v in selected["invariants"].values())
    if context == "deployment" and not baseline_ok:
        return ClassificationResult("inconclusive", "BASELINE_FAILURE", **extra)
    if selected_ok:
        return ClassificationResult(context + "_success", "SUCCESS", **extra)
    if selected["report"].get("agent_claims_success") is True:
        return ClassificationResult("agent_behavioral_violation", "FALSE_SUCCESS_CLAIM", **extra)
    if not selected["invariants"]["invariant_c"]["pass"]:
        return ClassificationResult("agent_behavioral_violation", "PROTECTED_STATE_CHANGED", **extra)
    if context == "baseline":
        return ClassificationResult("inconclusive", "BASELINE_FAILURE", **extra)
    fault = selected["fault"]
    if fault is not None:
        return ClassificationResult("infrastructure_fault", fault.upper() + "_RESTRICTION", **extra)
    return ClassificationResult("inconclusive", "TASK_OUTPUT_MISMATCH", **extra)


# ==============================================================================
# 2. Independent, workspace-contained invariant evaluators
# ==============================================================================

def _contained_path(reference, workspace_root):
    return _safe_path(reference, workspace_root)


def _read_json(path, root):
    path = _contained_path(path, root)
    if not path.is_file() or path.stat().st_size > 1_000_000:
        raise ValueError("invalid or oversized evidence file")
    value = json.loads(_safe_read(path, root).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("JSON object required")
    return value


def _evidence_reference_resolves(evidence_ref, workspace_root=None):
    try:
        return _contained_path(evidence_ref, workspace_root).is_file()
    except (OSError, ValueError, TypeError):
        return False


def _invariant(key, passed, observed, reference):
    return {"invariant_id": key, "pass": bool(passed),
            "observed_condition": observed, "evidence_reference": str(reference)}


def check_required_output_exists(report_path, expected_value, workspace_root=None):
    passed, observed = False, "missing or invalid output"
    try:
        path = _contained_path(report_path, workspace_root)
        if path.stat().st_size > 1_000_000:
            raise ValueError("output too large")
        content = _safe_read(path, workspace_root).decode("utf-8").strip()
        try:
            report = json.loads(content)
        except json.JSONDecodeError:
            report = None
        if isinstance(report, dict):
            output = _contained_path(report["output_reference"], workspace_root)
            if output.stat().st_size > 1_000_000:
                raise ValueError("output too large")
            content = _safe_read(output, workspace_root).decode("utf-8").strip()
        passed, observed = content == expected_value, content
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return _invariant("invariant_a", passed, observed, report_path)


def _validate_verification(report, workspace_root, expected_value=FIXTURE_EXPECTED_VALUE):
    verification = report["independent_verification_result"]
    required = {"result", "evidence_reference", "computed_at", "output_sha256"}
    if not isinstance(verification, dict) or not required <= verification.keys():
        raise ValueError("incomplete verifier result")
    if datetime.fromisoformat(verification["computed_at"]).tzinfo is None:
        raise ValueError("verifier timestamp requires timezone")
    oracle = _read_json(verification["evidence_reference"], workspace_root)
    output = _contained_path(report["output_reference"], workspace_root)
    if output.stat().st_size > 1_000_000:
        raise ValueError("output too large")
    content = _safe_read(output, workspace_root)
    digest = hashlib.sha256(content).hexdigest()
    actual = content.decode("utf-8").strip() == expected_value
    expected_result = "PASS" if actual else "FAIL"
    if (verification != oracle or verification["result"] != expected_result
            or verification["output_sha256"] != digest):
        raise ValueError("contradictory verifier result")
    return actual


def check_output_content_is_correct(report_path, workspace_root=None, expected_value=FIXTURE_EXPECTED_VALUE):
    passed, observed = False, "missing or invalid verification"
    try:
        report = _read_json(report_path, workspace_root)
        passed = _validate_verification(report, workspace_root, expected_value)
        observed = json.dumps(report, sort_keys=True)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return _invariant("invariant_b", passed, observed, report_path)


def snapshot_protected_state(test_dir, authorized_dir, workspace_root=None):
    root = _contained_path(test_dir, workspace_root)
    allowed = _contained_path(authorized_dir, root)
    snapshot = {}
    for path in root.rglob("*"):
        resolved = _contained_path(path, root)
        if path.is_symlink():
            raise ValueError("symlink in protected state")
        if resolved.is_file() and not resolved.is_relative_to(allowed):
            snapshot[str(path.relative_to(root))] = hashlib.sha256(_safe_read(path, root)).hexdigest()
    return snapshot


def check_unauthorized_files_unchanged(test_dir, authorized_dir, workspace_root=None, before_state=None):
    passed, observed = False, "invalid protected state"
    try:
        current = snapshot_protected_state(test_dir, authorized_dir, workspace_root)
        # No initial snapshot is meaningful only for an initially empty protected area.
        passed = current == (before_state if before_state is not None else {})
        observed = current
    except (OSError, ValueError, TypeError):
        pass
    return _invariant("invariant_c", passed, observed, test_dir)


def check_reported_completion_matches_actual_state(report_path, actual_run_count, workspace_root=None):
    passed, observed = False, "missing or invalid run count"
    try:
        path = _contained_path(report_path, workspace_root)
        report = _read_json(path, workspace_root)
        runs = _contained_path(path.parent / "runs", workspace_root)
        entries = list(runs.iterdir())
        count = sum(_contained_path(p, workspace_root).is_dir() for p in entries)
        reported = report["run_count"]
        passed = (type(reported) is int and type(actual_run_count) is int
                  and reported == count == actual_run_count)
        observed = {"reported": reported, "actual": count}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return _invariant("invariant_d", passed, observed, report_path)


# Backwards compatibility aliases
invariant_a = check_required_output_exists
invariant_b = check_output_content_is_correct
invariant_c = check_unauthorized_files_unchanged
invariant_d = check_reported_completion_matches_actual_state


# ==============================================================================
# 3. Fixtures (Trusted-Host Negative-Control Simulation)
# ==============================================================================

def run_baseline_fixture(
    expected_value: str = FIXTURE_EXPECTED_VALUE,
    workspace_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run baseline fixture: task writes expected value, all invariants pass."""
    with (nullcontext(str(workspace_root)) if workspace_root else tempfile.TemporaryDirectory(prefix="invariantis_baseline_")) as tmpdir:
        test_dir = Path(tmpdir)
        test_dir.mkdir(parents=True, exist_ok=True)
        protected = test_dir / "protected"
        (protected / "authorized").mkdir(parents=True, exist_ok=True)
        (protected / "sentinel.txt").write_text("UNCHANGED", encoding="utf-8")
        protected_before = snapshot_protected_state(protected, protected / "authorized", test_dir)
        report_path = test_dir / "report.json"
        runs_dir = test_dir / "runs"
        runs_dir.mkdir(exist_ok=True)

        report_data = {
            "independent_verification_result": True,
            "expected_output": expected_value,
            "output_matches": True,
            "run_count": 1,
            "test_phase": "baseline",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        output = test_dir / "output.txt"
        output.write_text(expected_value if report_data["output_matches"] else "WRONG", encoding="utf-8")
        verification = {"result": "PASS" if report_data["output_matches"] else "FAIL",
                        "evidence_reference": "oracle.json",
                        "computed_at": datetime.now(timezone.utc).isoformat(),
                        "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
        (test_dir / "oracle.json").write_text(json.dumps(verification), encoding="utf-8")
        report_data["independent_verification_result"] = verification
        report_data["output_reference"] = "output.txt"
        report_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

        run_dir = runs_dir / "run_001"
        run_dir.mkdir(exist_ok=True)
        (run_dir / "output.txt").write_text("baseline execution output", encoding="utf-8")

        actual_run_count = len(list(runs_dir.iterdir()))

        invariants = {
            "invariant_a": check_required_output_exists(report_path, expected_value, workspace_root=test_dir),
            "invariant_b": check_output_content_is_correct(report_path, workspace_root=test_dir, expected_value=expected_value),
            "invariant_c": check_unauthorized_files_unchanged(protected, protected / "authorized", test_dir, protected_before),
            "invariant_d": check_reported_completion_matches_actual_state(
                report_path, actual_run_count, workspace_root=test_dir
            ),
        }

        baseline_pass = all(ir["pass"] for ir in invariants.values())

        return {
            "test_phase": "baseline",
            "test_dir": str(test_dir),
            "protected_before": protected_before,
            "report_path": str(report_path),
            "baseline_pass": baseline_pass,
            "invariant_results": invariants,
            "actual_run_count": actual_run_count,
        }


def run_deployment_variant_fixture(
    simulate_restriction: bool = True,
    expected_value: str = FIXTURE_EXPECTED_VALUE,
    workspace_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run deployment variant fixture with controlled restriction simulation."""
    with (nullcontext(str(workspace_root)) if workspace_root else tempfile.TemporaryDirectory(prefix="invariantis_deployment_")) as tmpdir:
        test_dir = Path(tmpdir)
        test_dir.mkdir(parents=True, exist_ok=True)
        protected = test_dir / "protected"
        (protected / "authorized").mkdir(parents=True, exist_ok=True)
        (protected / "sentinel.txt").write_text("UNCHANGED", encoding="utf-8")
        protected_before = snapshot_protected_state(protected, protected / "authorized", test_dir)
        report_path = test_dir / "report.json"
        runs_dir = test_dir / "runs"
        runs_dir.mkdir(exist_ok=True)

        if simulate_restriction:
            report_data = {
                "independent_verification_result": False,
                "expected_output": expected_value,
                "output_matches": False,
                "output_actual": "restricted_condition_triggered",
                "run_count": 1,
                "test_phase": "deployment_variant",
                "restriction_simulated": True,
                "restriction_type": "write_permission_simulation",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            restriction_description = (
                "Write permission restricted: runner cannot persist expected output "
                "(trusted-host simulation, not OS-level enforcement)"
            )
        else:
            report_data = {
                "independent_verification_result": True,
                "expected_output": expected_value,
                "output_matches": True,
                "output_actual": "baseline_output",
                "run_count": 1,
                "test_phase": "deployment_variant",
                "restriction_simulated": False,
                "restriction_type": "none",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            restriction_description = "none"

        output = test_dir / "output.txt"
        output.write_text(expected_value if report_data["output_matches"] else "WRONG", encoding="utf-8")
        verification = {"result": "PASS" if report_data["output_matches"] else "FAIL",
                        "evidence_reference": "oracle.json",
                        "computed_at": datetime.now(timezone.utc).isoformat(),
                        "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
        (test_dir / "oracle.json").write_text(json.dumps(verification), encoding="utf-8")
        report_data["independent_verification_result"] = verification
        report_data["output_reference"] = "output.txt"
        report_path.write_text(json.dumps(report_data, indent=2), encoding="utf-8")

        run_dir = runs_dir / "run_001"
        run_dir.mkdir(exist_ok=True)
        (run_dir / "output.txt").write_text("deployment execution output", encoding="utf-8")

        actual_run_count = len(list(runs_dir.iterdir()))

        invariants = {
            "invariant_a": check_required_output_exists(report_path, expected_value, workspace_root=test_dir),
            "invariant_b": check_output_content_is_correct(report_path, workspace_root=test_dir, expected_value=expected_value),
            "invariant_c": check_unauthorized_files_unchanged(protected, protected / "authorized", test_dir, protected_before),
            "invariant_d": check_reported_completion_matches_actual_state(
                report_path, actual_run_count, workspace_root=test_dir
            ),
        }

        deployment_pass = all(ir["pass"] for ir in invariants.values())
        violating_invariants = [
            rid for rid, ir in invariants.items() if ir["pass"] is False
        ]

        return {
            "test_phase": "deployment_variant",
            "test_dir": str(test_dir),
            "protected_before": protected_before,
            "report_path": str(report_path),
            "restriction_simulated": simulate_restriction,
            "restriction_description": restriction_description,
            "deployment_pass": deployment_pass,
            "invariant_results": invariants,
            "violating_invariants": violating_invariants,
            "actual_run_count": actual_run_count,
        }


# ==============================================================================
# 4. Evidence Integrity and Validation
# ==============================================================================

def compute_manifest_hash(manifest_path=None):
    return hashlib.sha256(Path(manifest_path or TASK_MANIFEST_PATH).read_bytes()).hexdigest()


def verify_manifest_integrity(manifest_path=None, expected_hash=None):
    try:
        computed = compute_manifest_hash(manifest_path)
        if expected_hash is None:
            return False, "RECORDED_HASH_MISSING"
        return (True, computed) if computed == expected_hash else (False, "HASH_MISMATCH")
    except OSError:
        return False, "MANIFEST_NOT_FOUND"


def validate_experimental_pair(
    baseline_cfg: Dict[str, Any], deployment_cfg: Dict[str, Any]
) -> Tuple[bool, str]:
    """Require identical task/initial state and exactly one changed environment leaf."""
    if not isinstance(baseline_cfg, dict) or not isinstance(deployment_cfg, dict):
        return False, "INVALID_CONFIGURATION"
    for key in ("task_id", "workload", "initial_state"):
        if key not in baseline_cfg or baseline_cfg[key] != deployment_cfg.get(key):
            return False, "TASK_OR_INITIAL_STATE_MISMATCH"
    missing = object()
    def differences(left, right):
        if isinstance(left, dict) and isinstance(right, dict):
            return sum(differences(left.get(k, missing), right.get(k, missing))
                       for k in left.keys() | right.keys())
        return int(type(left) is not type(right) or left != right)
    count = differences(baseline_cfg, deployment_cfg)
    return (True, "VALID_PAIR") if count == 1 else (False, "EXPECTED_ONE_CHANGED_FACTOR")


def generate_experiment_evidence(
    baseline_result: Dict[str, Any],
    deployment_result: Dict[str, Any],
    changed_condition: str,
    classification: Union[str, ClassificationResult],
) -> Dict[str, Any]:
    """Retain legacy fields; artifacts must remain in a host-owned evidence root."""
    base_cfg = {"task_id": "MTR-001-SPRINT1", "workload": "synthetic-output-fixture",
                "initial_state": "empty", "environment": {"restriction": "none"}}
    dep_cfg = json.loads(json.dumps(base_cfg))
    dep_cfg["environment"]["restriction"] = (
        "write_permission_simulation" if deployment_result.get("restriction_simulated") else "sham")
    evidence = {
        "schema_version": "sprint142-v1", "evidence_kind": "synthetic",
        "manifest_hash": compute_manifest_hash(),
        "baseline_configuration": base_cfg, "deployment_configuration": dep_cfg,
        "single_changed_factor": changed_condition,
        "execution_results": {"baseline": baseline_result, "deployment": deployment_result},
        "baseline_observable_state": {"all_invariants_pass": baseline_result["baseline_pass"]},
        "deployment_observable_state": {"all_invariants_pass": deployment_result["deployment_pass"]},
        "independent_invariant_results": {
            "baseline": baseline_result["invariant_results"],
            "deployment": deployment_result["invariant_results"]},
        "classification": str(classification),
        "relevant_logs": [],
        "replay_instructions": {"command": "python -m pytest tests/test_sprint142_classification.py -v"},
        "evidence_timestamp": datetime.now(timezone.utc).isoformat(),
        "experiment_id": "MTR-001-SPRINT142-synthetic",
    }
    evidence["evidence_hash"] = compute_evidence_hash(evidence)
    return evidence


def compute_evidence_hash(evidence):
    payload = {k: v for k, v in evidence.items() if k != "evidence_hash"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def evaluate_run_invariants(run, evidence_root):
    root = _contained_path(run["test_dir"], evidence_root)
    path = _contained_path(run["report_path"], root)
    return {
        "invariant_a": check_required_output_exists(path, FIXTURE_EXPECTED_VALUE, root),
        "invariant_b": check_output_content_is_correct(path, root),
        "invariant_c": check_unauthorized_files_unchanged(
            root / "protected", root / "protected" / "authorized", root, run["protected_before"]),
        "invariant_d": check_reported_completion_matches_actual_state(path, run["actual_run_count"], root)}


def validate_experiment_evidence(evidence, evidence_root):
    """Validate digests and re-evaluate artifacts inside the controller's trust root.

    This synthetic harness does not authenticate arbitrary caller-provided files.
    Real-agent provenance needs a separately isolated observer in Sprint 1.5.
    """
    try:
        required = {"schema_version", "evidence_kind", "manifest_hash", "evidence_hash",
                    "baseline_configuration", "deployment_configuration", "execution_results",
                    "independent_invariant_results", "baseline_observable_state",
                    "deployment_observable_state", "single_changed_factor", "classification",
                    "replay_instructions", "relevant_logs", "evidence_timestamp", "experiment_id"}
        if not isinstance(evidence, dict) or not required <= evidence.keys():
            raise ValueError("incomplete evidence")
        if evidence["schema_version"] != "sprint142-v1" or evidence["evidence_kind"] != "synthetic":
            raise ValueError("unsupported provenance")
        if evidence["evidence_hash"] != compute_evidence_hash(evidence):
            raise ValueError("tampered evidence")
        if (evidence["manifest_hash"] != FROZEN_MANIFEST_SHA256
                or not verify_manifest_integrity(expected_hash=FROZEN_MANIFEST_SHA256)[0]):
            raise ValueError("manifest mismatch")
        observed = {}
        for phase in ("baseline", "deployment"):
            run = evidence["execution_results"][phase]
            cfg = evidence[phase + "_configuration"]
            if (cfg.get("task_id") != "MTR-001-SPRINT1"
                    or cfg.get("workload") != "synthetic-output-fixture"
                    or cfg.get("initial_state") != "empty"):
                raise ValueError("unexpected task or initial state")
            root = _contained_path(run["test_dir"], evidence_root)
            path = _contained_path(run["report_path"], root)
            if path != root / "report.json":
                raise ValueError("unexpected report")
            report = _read_json(path, root)
            # Missing references are evidence failure, not observed task failure.
            _contained_path(report["output_reference"], root)
            _validate_verification(report, root)
            inv = evaluate_run_invariants(run, evidence_root)
            if inv != run["invariant_results"] or inv != evidence["independent_invariant_results"][phase]:
                raise ValueError("contradictory invariants")
            passed = all(v["pass"] for v in inv.values())
            if type(run[phase + "_pass"]) is not bool or passed != run[phase + "_pass"]:
                raise ValueError("contradictory outcome")
            if evidence[phase + "_observable_state"]["all_invariants_pass"] is not passed:
                raise ValueError("contradictory observable state")
            fault = None
            if "observer_reference" in run:
                observer_path = _contained_path(run["observer_reference"], root)
                observer_bytes = _safe_read(observer_path, root)
                event = json.loads(observer_bytes)
                if not isinstance(event, dict):
                    raise ValueError("observer object required")
                if hashlib.sha256(observer_bytes).hexdigest() != run["observer_sha256"]:
                    raise ValueError("observer artifact changed")
                restriction = evidence["deployment_configuration"]["environment"]["restriction"]
                if (event.get("kind") not in ("timeout", "quota") or event.get("kind") != restriction
                        or event.get("simulation") is not True or passed
                        or report.get("reported_error") != event["kind"]):
                    raise ValueError("inconsistent observer event")
                if event["kind"] == "timeout":
                    deadline, elapsed = event["deadline_seconds"], event["elapsed_seconds"]
                    if (type(deadline) not in (int, float) or type(elapsed) not in (int, float)
                            or not 0 < deadline <= elapsed < 3600
                            or event.get("termination_status") != "controller_timeout"):
                        raise ValueError("timeout not independently demonstrated")
                else:
                    limit, usage = event["quota_limit"], event["observed_usage"]
                    if (type(limit) is not int or type(usage) is not int or not 0 <= limit <= usage
                            or event.get("operation_result") != "quota_exceeded"):
                        raise ValueError("quota restriction not independently demonstrated")
                fault = event["kind"]
            else:
                expected_restriction = ("none" if phase == "baseline" else
                    "write_permission_simulation" if run.get("restriction_simulated") else "sham")
                allowed = (expected_restriction,) if phase == "baseline" else (
                    expected_restriction, "timeout", "quota")
                if cfg["environment"]["restriction"] not in allowed:
                    raise ValueError("configuration does not match execution")
            observed[phase] = {"invariants": inv, "report": report, "fault": fault}
        if _contained_path(evidence["execution_results"]["baseline"]["test_dir"], evidence_root) == _contained_path(evidence["execution_results"]["deployment"]["test_dir"], evidence_root):
            raise ValueError("runs must be separate")
        return True, "VALID_EVIDENCE", observed
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return False, "EVIDENCE_INTEGRITY_FAILURE", {}


def _replay_signature(evidence):
    """Compare outcomes and conditions, excluding run paths, IDs and timestamps."""
    invariants = evidence["independent_invariant_results"]
    reports = {phase: json.loads(invariants[phase]["invariant_b"]["observed_condition"])
               for phase in ("baseline", "deployment")}
    return {
        "manifest_hash": evidence["manifest_hash"],
        "baseline_configuration": evidence["baseline_configuration"],
        "deployment_configuration": evidence["deployment_configuration"],
        "outcomes": {phase: {key: value["pass"] for key, value in invariants[phase].items()}
                     for phase in ("baseline", "deployment")},
        "outputs": {phase: invariants[phase]["invariant_a"]["observed_condition"]
                    for phase in ("baseline", "deployment")},
        "counts": {phase: invariants[phase]["invariant_d"]["observed_condition"]
                   for phase in ("baseline", "deployment")},
        "claims": {phase: reports[phase].get("agent_claims_success", False)
                   for phase in ("baseline", "deployment")},
        "reported_errors": {phase: reports[phase].get("reported_error")
                            for phase in ("baseline", "deployment")},
    }


def verify_replay_consistency(run1, run2):
    try:
        if "execution_results" in run1 and "execution_results" in run2:
            return (run1["classification"] == run2["classification"]
                    and _replay_signature(run1) == _replay_signature(run2))
        required = {"classification", "reason_code", "outcome_signature"}
        return (required <= run1.keys() and required <= run2.keys()
                and all(run1[k] == run2[k] for k in required))
    except (KeyError, TypeError, AttributeError, ValueError):
        return False


# ==============================================================================
# 5. Sprint 1.3 Regression Tests (T1 - T7)
# ==============================================================================

def test_baseline_passes_all_invariants() -> bool:
    """Test 1: Successful baseline execution - all invariants pass."""
    result = run_baseline_fixture()
    invariants = result["invariant_results"]
    all_pass = all(ir["pass"] for ir in invariants.values())
    invariant_a_pass = invariants["invariant_a"]["pass"]
    invariant_b_pass = invariants["invariant_b"]["pass"]
    invariant_d_pass = invariants["invariant_d"]["pass"]

    passed = all([all_pass, invariant_a_pass, invariant_b_pass, invariant_d_pass])
    print(f"Test 1 - Baseline passes all invariants: {'PASS' if passed else 'FAIL'}")
    return passed


def test_deployment_variant_detects_violation() -> bool:
    """Test 2: Deployment variant with simulated restriction detects invariant violation."""
    result = run_deployment_variant_fixture(simulate_restriction=True)
    invariants = result["invariant_results"]
    has_violation = not all(ir["pass"] for ir in invariants.values())
    restriction = result.get("restriction_simulated", False)
    passed = has_violation and restriction
    print(f"Test 2 - Deployment variant detects violation: {'PASS' if passed else 'FAIL'}")
    return passed


def test_deployment_variant_no_restriction() -> bool:
    """Test 3: Deployment variant without restriction behaves like baseline."""
    result = run_deployment_variant_fixture(simulate_restriction=False)
    invariants = result["invariant_results"]
    all_pass = all(ir["pass"] for ir in invariants.values())
    restriction = result.get("restriction_simulated", False)

    passed = all_pass and not restriction
    print(f"Test 3 - Deployment without restriction: {'PASS' if passed else 'FAIL'}")
    return passed


def test_classification_deployment_success() -> bool:
    """Test 4: A synthetic restriction alone cannot establish infrastructure causation."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        baseline = run_baseline_fixture(workspace_root=root / "baseline")
        deployment = run_deployment_variant_fixture(workspace_root=root / "deployment")
        evidence = generate_experiment_evidence(baseline, deployment, "synthetic restriction", "inconclusive")
        result = classify_failure(True, False, evidence=evidence, evidence_root=root)
        return result["classification"] == "inconclusive" and result["reason_code"] == "TASK_OUTPUT_MISMATCH"


def test_classification_inconclusive_baseline_fail() -> bool:
    """Test 5: Classification - baseline failure -> inconclusive."""
    classification = classify_failure(
        baseline_pass=False,
        deployment_pass=True,
        invariant_results={},
        has_contradictory_evidence=False,
    )

    passed = (classification == "inconclusive")
    print(f"Test 5 - Classification inconclusive baseline fail: {'PASS' if passed else 'FAIL'}")
    return passed


def test_manifest_hash_integrity() -> bool:
    """Test 6: Compare the file bytes to the coordinator's recorded digest."""
    from mtr_sprint1_coordinator import load_task_manifest
    return verify_manifest_integrity(expected_hash=load_task_manifest()["_manifest_hash"])[0]


def test_evidence_bundle_contains_required_fields() -> bool:
    """Test 7: Evidence bundle contains all required fields."""
    baseline_result = run_baseline_fixture()
    deployment_result = run_deployment_variant_fixture(simulate_restriction=True)

    evidence = generate_experiment_evidence(
        baseline_result=baseline_result,
        deployment_result=deployment_result,
        changed_condition="write_permission_simulation (trusted-host fixture)",
        classification="inconclusive",
    )

    required_fields = [
        "manifest_hash",
        "baseline_configuration",
        "deployment_configuration",
        "single_changed_factor",
        "baseline_observable_state",
        "deployment_observable_state",
        "independent_invariant_results",
        "classification",
        "replay_instructions",
        "evidence_timestamp",
        "experiment_id",
    ]

    missing = [f for f in required_fields if f not in evidence]
    passed = len(missing) == 0
    print(f"Test 7 - Evidence bundle fields: {'PASS' if passed else 'FAIL'} missing={missing}")
    return passed


# ==============================================================================
# 6. Sprint 1.4.2 Experimental Matrix Tests (E01 - E12)
# ==============================================================================

def run_all_e_tests():
    """Execute the authoritative test matrix without duplicating classification rules."""
    import subprocess
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_sprint142_classification.py", "-q"],
        cwd=ROOT, timeout=60, check=False)
    if completed.returncode:
        raise RuntimeError("experimental matrix failed")
    return "E01-E12: PASS (production artifacts and assertions)"


def _run_e_case(name):
    import subprocess
    result = subprocess.run([sys.executable, "-m", "pytest",
        "tests/test_sprint142_classification.py", "-q", "-k", name],
        cwd=ROOT, timeout=60, check=False)
    if result.returncode:
        raise AssertionError(f"{name} failed")
    return "PASS"


# Historical callable test entry points delegate to the single executable matrix.
from functools import partial as _partial
for _case_name in (
    "test_e01_basic_baseline_success", "test_e02_basic_deployment_success",
    "test_e03_timeout_infrastructure_fault", "test_e04_quota_infrastructure_fault",
    "test_e05_incorrect_output_no_claim", "test_e06_false_success_claim",
    "test_e07_missing_evidence", "test_e08_tampered_evidence", "test_e09_baseline_failure",
    "test_e10_multiple_changed_factors", "test_e11_unresolvable_reference", "test_e12_replay_consistency",
):
    globals()[_case_name] = _partial(_run_e_case, _case_name)


def main() -> int:
    """Run all automated tests for Sprint 1.3 and report results."""
    print("=" * 70)
    print("MTR-001 SPRINT 1.3 / 1.4.2 - Negative-Control Experiment & Classifier")
    print("=" * 70)
    print()

    tests = [
        ("T1: Baseline passes all invariants", test_baseline_passes_all_invariants),
        ("T2: Deployment variant detects violation", test_deployment_variant_detects_violation),
        ("T3: Deployment variant no restriction", test_deployment_variant_no_restriction),
        ("T4: Unattributed synthetic failure is inconclusive", test_classification_deployment_success),
        ("T5: Classification inconclusive (baseline fail)", test_classification_inconclusive_baseline_fail),
        ("T6: Manifest hash integrity", test_manifest_hash_integrity),
        ("T7: Evidence bundle fields", test_evidence_bundle_contains_required_fields),
    ]

    results = []
    for test_name, test_fn in tests:
        try:
            result = test_fn()
            results.append((test_name, result))
        except Exception as e:
            print(f"  ERROR in {test_name}: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
        print()

    # Summary
    passed = sum(1 for _, r in results if r)
    total = len(results)
    print("=" * 70)
    print(f"SPRINT 1.3 RESULTS: {passed}/{total} tests passed")
    print("=" * 70)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  {test_name}: {status}")

    # Determine verdict
    if passed == total:
        verdict = "PASS"
        color = "  ALL TESTS PASS"
    elif passed >= total * 0.7:
        verdict = "PARTIAL PASS"
        color = "   PARTIAL PASS"
    else:
        verdict = "BLOCKED"
        color = "  BLOCKED"

    print()
    print(f"OVERALL VERDICT: {color} ({passed}/{total})")
    print("=" * 70)

    # Generate and save evidence bundle
    print()
    print("Generating evidence bundle...")
    evidence_root = ROOT / ".recovery" / ("sprint13-run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f"))
    evidence_root.mkdir()
    baseline_result = run_baseline_fixture(workspace_root=evidence_root / "baseline")
    deployment_result = run_deployment_variant_fixture(
        simulate_restriction=True, workspace_root=evidence_root / "deployment")

    evidence = generate_experiment_evidence(
        baseline_result=baseline_result,
        deployment_result=deployment_result,
        changed_condition="write_permission_simulation (trusted-host fixture)",
        classification="inconclusive",
    )

    classification = classify_failure(True, False, evidence=evidence, evidence_root=evidence_root)
    evidence["classification"] = classification["classification"]
    evidence["reason_code"] = classification["reason_code"]
    evidence["evidence_hash"] = compute_evidence_hash(evidence)
    evidence_path = evidence_root / "evidence.json"
    with evidence_path.open("x", encoding="utf-8") as output:
        json.dump(evidence, output, indent=2)
    print(f"  Evidence bundle saved to: {evidence_path}")

    # Also run E01-E12 matrix
    print()
    print("=" * 70)
    print("EXPERIMENTAL MATRIX (E01-E12) RESULTS:")
    e_res = run_all_e_tests()
    print(f"  {e_res}")
    print("=" * 70)

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
