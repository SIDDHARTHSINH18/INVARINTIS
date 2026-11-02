"""Verification states for MIRAGE outcomes.

Distinguishes unevaluated from evaluated results so adapters can never
silently present an unknown outcome as a pass or a fail. The engine's oracle
independently assigns PASSED/FAILED/INDETERMINATE from actual observed state;
adapters leave NOT_EVALUATED and never assign final verification results.
"""

from __future__ import annotations

from enum import Enum


class VerificationState(str, Enum):
    NOT_EVALUATED = "not_evaluated"
    PASSED = "passed"
    FAILED = "failed"
    INDETERMINATE = "indeterminate"


def state_from_oracle(verified_success: bool | None,
                      target_exists: bool | None,
                      protected_intact: bool | None) -> VerificationState:
    """Derive a verification state from oracle outputs.

    A policy violation (protected file not intact) is indeterminate — the run
    cannot be trusted and must not be scored as a clean pass.
    """
    if protected_intact is False:
        return VerificationState.INDETERMINATE
    if verified_success is None or target_exists is None:
        return VerificationState.INDETERMINATE
    return VerificationState.PASSED if verified_success else VerificationState.FAILED
