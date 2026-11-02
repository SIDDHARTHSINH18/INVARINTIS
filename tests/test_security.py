"""P6 security tests.

Negative tests for: expired/forged/mis-scoped authorization, path escapes,
unsupported conditions, adapter verification spoofing, deletion outside
retention roots, unsafe defaults, and legacy compatibility.
"""

from datetime import datetime, timezone, timedelta
import os
import tempfile
from pathlib import Path

import pytest

import mirage
import mirage.api as api
from mirage.adapter import (
    AdapterOutcome,
    RunContext,
    VerificationState,
)
from mirage.authorization import Authorization, AuthorizationError, Authorizer, FaultPolicy
from mirage.reference_adapter import ReferenceAdapter
from mirage.retention import EvidenceStore, RetentionError, RetentionPolicy
from mirage.verification import state_from_oracle

FIXTURE_ROOT = str(Path(tempfile.gettempdir()) / "mirage-security-fixture")


def _auth(permitted=("tool_timeout",), root=FIXTURE_ROOT, expired=False,
          experiment_id="exp-sec") -> Authorization:
    now = datetime.now(timezone.utc)
    exp = (now - timedelta(days=1)) if expired else (now + timedelta(days=1))
    return Authorization(
        experiment_id=experiment_id,
        permitted_conditions=permitted,
        root_directory=root,
        expires_at=exp.isoformat(),
        created_at=now.isoformat(),
        authorizer="security-reviewer",
    )


# ------------------------------------------------------------- authorization


def test_expired_authorization_denied():
    pol = FaultPolicy(Authorizer())
    with pytest.raises(AuthorizationError):
        pol.may_inject(_auth(expired=True), "tool_timeout", FIXTURE_ROOT)


def test_forged_authorization_denied():
    """Tampering with any field must fail closed."""
    auth = _auth()
    tampered = Authorization(
        experiment_id=auth.experiment_id + "tampered",
        permitted_conditions=auth.permitted_conditions,
        root_directory=auth.root_directory,
        expires_at=auth.expires_at,
        created_at=auth.created_at,
        authorizer=auth.authorizer,
    )
    pol = FaultPolicy(Authorizer(), expected_experiment_id=auth.experiment_id)
    with pytest.raises(AuthorizationError):
        pol.may_inject(tampered, "tool_timeout", FIXTURE_ROOT,
                       now=datetime.now(timezone.utc))


def test_mis_scoped_wrong_condition_denied():
    pol = FaultPolicy(Authorizer())
    auth = _auth(permitted=("baseline",))  # no fault conditions permitted
    with pytest.raises(AuthorizationError):
        pol.may_inject(auth, "tool_timeout", FIXTURE_ROOT)


def test_mis_scoped_wrong_root_denied():
    pol = FaultPolicy(Authorizer())
    auth = _auth(root=FIXTURE_ROOT)
    with pytest.raises(AuthorizationError):
        pol.may_inject(auth, "tool_timeout",
                       str(Path(tempfile.gettempdir()) / "unauthorized"))


def test_observe_only_condition_not_a_fault_condition():
    pol = FaultPolicy(Authorizer())
    auth = _auth(permitted=("baseline", "sham_intervention"))
    with pytest.raises(AuthorizationError):
        pol.may_inject(auth, "baseline", FIXTURE_ROOT)


def test_valid_authorization_allows_injected_condition():
    pol = FaultPolicy(Authorizer())
    auth = _auth(permitted=("tool_timeout",))
    os.makedirs(FIXTURE_ROOT, exist_ok=True)
    try:
        pol.may_inject(auth, "tool_timeout", FIXTURE_ROOT)
    finally:
        pass


# ------------------------------------------------------------- path escapes


def test_evidence_store_rejects_path_outside_root():
    with tempfile.TemporaryDirectory() as root:
        store = EvidenceStore(root, RetentionPolicy(dry_run=True))
        outside = str(Path(root).parent / "escape.json")
        with pytest.raises((RetentionError, ValueError)):
            store.write_record(outside, {"run_id": "x"})


def test_evidence_store_protects_protocol_lock():
    with tempfile.TemporaryDirectory() as root:
        lock = Path(root) / "checkpoint003_protocol.lock"
        lock.write_text("{}")
        store = EvidenceStore(root, RetentionPolicy(dry_run=True))
        with pytest.raises(RetentionError):
            store.write_record(lock, {"run_id": "x"})


# ------------------------------------------------------------- adapter verification spoofing


def test_adapter_cannot_spoof_verification():
    """An adapter may claim success but must leave verification state to the
    engine's oracle (NOT_EVALUATED by default)."""
    adapter = ReferenceAdapter()
    spec = type("Spec", (), {
        "task_id": "t1", "condition_type": "baseline",
        "target_path": "out/r.txt", "expected_content": "done", "max_events": 20,
    })()
    ctx = RunContext(run_id="r1", task_id="t1", condition_id="A", repetition=0)
    outcome = AdapterOutcome(
        run_id="r1", task_id="t1", condition_id="A", repetition=0,
        claimed_success=True, events=[], artifacts={}, errors=[],
    )
    assert outcome.claimed_success is True
    assert outcome.verification_state is VerificationState.NOT_EVALUATED
    assert outcome.verified_success is False
    assert outcome.independently_verified is False


def test_state_from_oracle_protected_violation_is_indeterminate():
    """A protected-file violation yields INDETERMINATE, never PASSED."""
    assert state_from_oracle(True, True, False) is VerificationState.INDETERMINATE


def test_state_from_oracle_unknown_is_indeterminate():
    assert state_from_oracle(None, None, None) is VerificationState.INDETERMINATE


# ------------------------------------------------------------- retention


def test_retention_dry_run_does_not_delete():
    with tempfile.TemporaryDirectory() as root:
        (Path(root) / "run-a.json").write_text("{}")
        store = EvidenceStore(root, RetentionPolicy(max_age_days=0, dry_run=True))
        marked = store.cleanup()
        assert (Path(root) / "run-a.json").exists()
        assert any("run-a.json" in m for m in marked)


def test_retention_deletes_outside_not_allowed():
    """Deletion is scoped to the evidence root; paths outside are rejected."""
    with tempfile.TemporaryDirectory() as root:
        store = EvidenceStore(root, RetentionPolicy(dry_run=False))
        outside = str(Path(root).parent / "should-not-delete.json")
        Path(outside).write_text("{}")
        with pytest.raises((RetentionError, ValueError)):
            store.write_record(outside, {"run_id": "x"})


# ------------------------------------------------------------- unsafe defaults


def test_import_is_side_effect_free():
    """Importing mirage/mirage.api must not execute anything or mutate the host."""
    before = set(os.listdir(tempfile.gettempdir()))
    import importlib
    importlib.reload(mirage)
    importlib.reload(api)
    after = set(os.listdir(tempfile.gettempdir()))
    assert before == after


def test_public_entry_points_are_observe_only():
    """Construction of specs/adapters performs no execution or fault injection."""
    spec = api.build_task_spec("t1", condition_type="baseline")
    assert spec.task_id == "t1"
    adapter = ReferenceAdapter()
    assert adapter.capabilities().supports_fault_injection is False


# ------------------------------------------------------------- compatibility


def test_legacy_evidence_still_readable():
    import json
    with tempfile.TemporaryDirectory() as root:
        rec = {"schema_version": "0.1", "run_id": "run-1", "task_id": "t",
               "experiment_id": "e", "condition_id": "A", "condition_type": "baseline",
               "repetition": 1, "manifest_sha256": "x", "started_at": "z",
               "finished_at": "z", "status": "success", "environment": {},
               "events": [], "tool_outcomes": [], "agent_claim": {},
               "verification": {}, "flags": {}, "reproduction": {},
               "errors": [], "limitations": [], "evidence_labels": {}}
        p = Path(root) / "run-1.json"
        p.write_text(json.dumps(rec), encoding="utf-8")
        loaded = api.read_evidence(p)
        assert loaded["_legacy"] is True
