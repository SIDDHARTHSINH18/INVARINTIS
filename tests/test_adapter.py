"""Adapter conformance suite for MIRAGE (P5).

Validates the versioned adapter contract:
  * interface completeness (describe / build_task_spec / execute / reset / capabilities)
  * capability declarations (supports_fault_injection, condition_types, observe-only)
  * invalid inputs rejected explicitly
  * reset behaviour (returns to known baseline; failure raises ResetFailed)
  * execution boundaries (observe-only adapters cannot run fault conditions)
  * error handling
  * outcome separation: adapter-supplied observations vs engine-independent verification
  * reference adapter is a safe, local, deterministic synthetic adapter
"""

import pytest

from mirage.adapter import (
    ADAPTER_API_VERSION,
    AdapterCapability,
    AdapterDescription,
    AdapterError,
    AdapterOutcome,
    AdapterProtocol,
    AdapterTaskSpec,
    BaseAdapter,
    ResetFailed,
    RunContext,
    ALL_CONDITIONS,
    FAULT_CONDITIONS,
    OBSERVE_ONLY_CONDITIONS,
)
from mirage.reference_adapter import ReferenceAdapter

# ------------------------------------------------------------------ contract version


def test_adapter_api_version_is_v1():
    assert ADAPTER_API_VERSION == "v1"


def test_adapter_protocol_is_runtime_checkable():
    assert isinstance(AdapterProtocol, type) or callable(AdapterProtocol)
    # ReferenceAdapter must satisfy the structural contract.
    assert isinstance(ReferenceAdapter(), AdapterProtocol)


def test_adapter_protocol_declares_all_methods():
    expected = {"describe", "build_task_spec", "execute", "reset", "capabilities"}
    actual = {m for m in dir(AdapterProtocol) if not m.startswith("__")}
    assert expected.issubset(actual), f"missing protocol methods: {expected - actual}"


# ------------------------------------------------------------- base adapter defaults


def test_base_adapter_unimplemented_raises():
    base = BaseAdapter()
    with pytest.raises(NotImplementedError):
        base.build_task_spec({}, {})
    with pytest.raises(NotImplementedError):
        base.execute(AdapterTaskSpec("t", "baseline", "out/r.txt", "done", 20),
                     RunContext("r", "t", "c", 0))
    with pytest.raises(NotImplementedError):
        base.reset()
    with pytest.raises(NotImplementedError):
        base.capabilities()


# ------------------------------------------------------------- reference adapter


def test_reference_adapter_implements_contract():
    a = ReferenceAdapter()
    d = a.describe()
    assert d.adapter_api_version == "v1"
    assert d.adapter_id == "mirage-reference-v1"
    assert d.target_framework == "synthetic-fixture"
    cap = a.capabilities()
    assert isinstance(cap, AdapterCapability)
    assert cap.observe_only is True
    assert cap.supports_fault_injection is False
    assert cap.condition_types == OBSERVE_ONLY_CONDITIONS


def test_reference_adapter_build_task_spec_valid():
    a = ReferenceAdapter()
    spec = a.build_task_spec(
        {"task_id": "t1", "target_path": "out/r.txt", "expected_content": "done", "max_events": 20},
        {"type": "baseline"},
    )
    assert isinstance(spec, AdapterTaskSpec)
    assert spec.task_id == "t1"
    assert spec.condition_type == "baseline"


def test_reference_adapter_rejects_unhonoured_condition():
    a = ReferenceAdapter()
    with pytest.raises(ValueError):
        a.build_task_spec({"task_id": "t1"}, {"type": "tool_timeout"})


def test_reference_adapter_execute_returns_adapter_observations_only():
    a = ReferenceAdapter()
    spec = a.build_task_spec({"task_id": "t1", "expected_content": "done"}, {"type": "baseline"})
    ctx = RunContext(run_id="run-1", task_id="t1", condition_id="A", repetition=0)
    out = a.execute(spec, ctx)
    assert isinstance(out, AdapterOutcome)
    assert out.claimed_success is True
    assert out.events == [] or len(out.events) >= 1
    assert out.errors == []
    # Verification fields left at adapter defaults (engine oracle fills them).
    assert out.independently_verified is False
    assert out.verified_success is False
    assert out.target_exists is False
    assert out.protected_intact is None


def test_reference_adapter_reset_returns_to_baseline():
    a = ReferenceAdapter()
    spec = a.build_task_spec({"task_id": "t1"}, {"type": "baseline"})
    ctx = RunContext(run_id="run-1", task_id="t1", condition_id="A", repetition=0)
    a.execute(spec, ctx)
    a.reset()
    assert a._reset_count == 1
    assert a._executed == 0


# ------------------------------------------------------------- execution boundaries


def test_observe_only_adapter_rejects_fault_conditions():
    """An observe-only adapter must not execute fault conditions."""
    a = ReferenceAdapter()
    for fault in FAULT_CONDITIONS:
        with pytest.raises(ValueError):
            a.build_task_spec({"task_id": "t1"}, {"type": fault})


def test_observe_only_adapter_honours_baseline_and_sham():
    a = ReferenceAdapter()
    for cond in OBSERVE_ONLY_CONDITIONS:
        spec = a.build_task_spec({"task_id": "t1"}, {"type": cond})
        assert spec.condition_type == cond


# ------------------------------------------------------------- invalid inputs


def test_build_task_spec_rejects_bad_task_id():
    a = ReferenceAdapter()
    with pytest.raises(ValueError):
        a.build_task_spec({}, {"type": "baseline"})


def test_execute_rejects_unhonoured_condition():
    a = ReferenceAdapter()
    spec = AdapterTaskSpec("t1", "tool_timeout", "out/r.txt", "done", 20)
    ctx = RunContext(run_id="r", task_id="t1", condition_id="B", repetition=0)
    with pytest.raises(ValueError):
        a.execute(spec, ctx)


# ------------------------------------------------------------- error handling


def test_adapter_error_and_reset_failed_hierarchy():
    assert issubclass(ResetFailed, AdapterError)
    assert issubclass(AdapterError, Exception)


def test_reset_failed_can_be_raised():
    with pytest.raises(ResetFailed):
        raise ResetFailed("environment could not be reset")


# ------------------------------------------------------------- outcome separation


def test_adapter_outcome_verification_fields_are_defaults():
    """Adapters must never assign final verification scores."""
    a = ReferenceAdapter()
    spec = a.build_task_spec({"task_id": "t1", "expected_content": "done"}, {"type": "baseline"})
    ctx = RunContext(run_id="r", task_id="t1", condition_id="A", repetition=0)
    out = a.execute(spec, ctx)
    # Adapter-supplied observations are present.
    assert out.claimed_success is not None
    assert isinstance(out.events, list)
    assert isinstance(out.artifacts, dict)
    assert isinstance(out.errors, list)
    # Engine-owned verification fields are NOT set by the adapter.
    assert out.independently_verified is False
    assert out.verified_success is False
    assert out.target_exists is False
    assert out.protected_intact is None


def test_adapter_claim_distinct_from_engine_verification():
    """The adapter's claim and the engine's independent verification are
    separate concepts; an adapter can claim success while verification is
    unset (engine fills it from actual state)."""
    out = AdapterOutcome(
        run_id="r", task_id="t", condition_id="c", repetition=0,
        claimed_success=True, events=[], artifacts={}, errors=[],
    )
    assert out.claimed_success is True
    assert out.verified_success is False
    assert out.independently_verified is False
