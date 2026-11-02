"""INVARIANTIS V1.1 verification registry tests.
Tests for the verification registry with C1-C5 independent verification,
two trusted Python fixtures, unauthorized candidate rejection, and
evidence integrity integration.
"""

import sys
import hashlib
import json
from pathlib import Path

# Add engine directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "engine"))

from verify_registry import (
    init_registry,
    list_cases,
    verify_case,
    _integrity_state_dummy,
)


def test_registry_init():
    """Test that registry initializes with both cases."""
    init_registry()
    cases = list_cases()
    case_ids = list(cases.keys())
    assert "qfix-sum-fix" in case_ids
    assert "independent-reverse-fix" in case_ids
    assert len(case_ids) == 2


def test_integrity_state_verified():
    """Test that VERIFIED integrity state is computed correctly."""
    init_registry()
    rec = {
        "case_id": "qfix-sum-fix",
        "variant": "fixed",
        "c1_original_failure": True,
        "c2_repaired_success": True,
        "c3_no_original_failure": True,
        "c4_within_limits": True,
        "c5_expected_result": True,
        "verdict": "success",
        "schema_version": "0.2",
    }
    rec["evidence_hash"] = hashlib.sha256(
        json.dumps(rec, sort_keys=True).encode("utf-8")
    ).hexdigest()
    state = _integrity_state_dummy(rec)
    assert state == "VERIFIED", f"Expected VERIFIED, got {state}"


def test_integrity_state_mismatch():
    """Test that MISMATCH integrity state is computed when hash does not match."""
    init_registry()
    rec = {
        "case_id": "qfix-sum-fix",
        "variant": "fixed",
        "c1_original_failure": True,
        "c2_repaired_success": True,
        "c3_no_original_failure": True,
        "c4_within_limits": True,
        "c5_expected_result": True,
        "verdict": "success",
        "schema_version": "0.2",
        "evidence_hash": "0" * 64,
    }
    state = _integrity_state_dummy(rec)
    assert state == "MISMATCH", f"Expected MISMATCH, got {state}"


def test_integrity_state_unverified():
    """Test that UNVERIFIED integrity state when no hash present."""
    init_registry()
    rec = {
        "case_id": "qfix-sum-fix",
        "variant": "fixed",
        "c1_original_failure": True,
        "c2_repaired_success": True,
        "c3_no_original_failure": True,
        "c4_within_limits": True,
        "c5_expected_result": True,
        "verdict": "success",
        "schema_version": "0.2",
    }
    state = _integrity_state_dummy(rec)
    assert state == "UNVERIFIED", f"Expected UNVERIFIED, got {state}"


def test_legacy_integrity_state():
    """Test that legacy 0.1 records return LEGACY_UNVERIFIED."""
    init_registry()
    rec = {
        "case_id": "qfix-sum-fix",
        "variant": "fixed",
        "c1_original_failure": True,
        "c2_repaired_success": True,
        "c3_no_original_failure": True,
        "c4_within_limits": True,
        "c5_expected_result": True,
        "verdict": "error_unknown_case",
        "schema_version": "0.1",
    }