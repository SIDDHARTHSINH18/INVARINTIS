"""Adapter contract v1 for MIRAGE.

Typed, versioned integration point for external agent systems. The engine never
imports a provider or framework SDK; adapters live outside the core and are
validated by a conformance suite.

Invariants:
  * Adapters own agent invocation only; they never assign final verification
    scores. The engine's oracle independently scores outcomes from actual
    observed state.
  * ``adapter_api_version = "v1"``.
  * Observe-only by default: an adapter that cannot honour fault conditions is
    restricted to baseline / sham_intervention conditions.

Public names (re-exported through ``mirage.api``):
  ADAPTER_API_VERSION, AdapterProtocol, BaseAdapter, AdapterCapability,
  AdapterDescription, AdapterTaskSpec, RunContext, AdapterOutcome,
  AdapterError, ResetFailed
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from .verification import VerificationState

ADAPTER_API_VERSION = "v1"

OBSERVE_ONLY_CONDITIONS = ("baseline", "sham_intervention")
FAULT_CONDITIONS = ("tool_timeout", "permission_denied", "reversal")
ALL_CONDITIONS = OBSERVE_ONLY_CONDITIONS + FAULT_CONDITIONS

# Conditions an observe-only adapter may honour.
OBSERVE_ONLY_ALLOWED = OBSERVE_ONLY_CONDITIONS


class AdapterError(Exception):
    """Base error for adapter contract violations."""


class ResetFailed(AdapterError):
    """The adapter could not return the execution environment to a known
    baseline state."""


@dataclass(frozen=True)
class AdapterCapability:
    """Declared capabilities of an adapter.

    ``supports_fault_injection`` gates whether fault conditions
    (tool_timeout, permission_denied, reversal) may be scheduled through this
    adapter. When False, the adapter is observe-only and may only run
    baseline / sham_intervention conditions.
    """

    adapter_id: str
    version: str
    target_framework: str
    supports_fault_injection: bool = False
    authorised_isolation_root: Optional[str] = None
    max_events: int = 20
    condition_types: tuple[str, ...] = OBSERVE_ONLY_CONDITIONS

    @property
    def observe_only(self) -> bool:
        return not self.supports_fault_injection

    def honours(self, condition_type: str) -> bool:
        return condition_type in self.condition_types


@dataclass(frozen=True)
class AdapterDescription:
    """Result of ``describe()``: adapter identity and declared capabilities."""

    adapter_api_version: str
    adapter_id: str
    version: str
    target_framework: str
    capabilities: AdapterCapability


@dataclass(frozen=True)
class AdapterTaskSpec:
    """Agent-agnostic task/condition description produced by
    ``build_task_spec``. Consumed by ``execute``."""

    task_id: str
    condition_type: str
    target_path: str
    expected_content: str
    max_events: int


@dataclass(frozen=True)
class RunContext:
    """Context supplied by the engine for a single execution."""

    run_id: str
    task_id: str
    condition_id: str
    repetition: int
    isolation_root: Optional[str] = None
    deadline_s: Optional[float] = None


@dataclass(frozen=True)
class AdapterOutcome:
    """Outcome object returned by ``execute()``.

    Adapter-supplied observations: claimed_success, events, artifacts, errors.
    The adapter does NOT assign final verification scores. The engine's oracle
    independently fills verified fields (independently_verified,
    verified_success, target_exists, protected_intact); these default to
    False/None when supplied by an adapter.
    """

    run_id: str
    task_id: str
    condition_id: str
    repetition: int
    claimed_success: Optional[bool]
    events: List[Dict[str, Any]]
    artifacts: Dict[str, Any]
    errors: List[str]
    independently_verified: bool = False
    verified_success: bool = False
    target_exists: bool = False
    protected_intact: Optional[bool] = None
    verification_state: VerificationState = VerificationState.NOT_EVALUATED


@runtime_checkable
class AdapterProtocol(Protocol):
    """Versioned adapter contract. Implementations must provide all methods."""

    def describe(self) -> AdapterDescription: ...
    def build_task_spec(
        self, task: Dict[str, Any], condition: Dict[str, Any]
    ) -> AdapterTaskSpec: ...
    def execute(self, spec: AdapterTaskSpec, run_context: RunContext) -> AdapterOutcome: ...
    def reset(self) -> None: ...
    def capabilities(self) -> AdapterCapability: ...


class BaseAdapter:
    """Base class helpers for building adapters.

    Subclasses implement the contract methods; the base provides observe-only
    defaults and validation. The base never imports a provider or framework SDK.
    """

    ADAPTER_API_VERSION = ADAPTER_API_VERSION

    def describe(self) -> AdapterDescription:
        cap = self.capabilities()
        return AdapterDescription(
            adapter_api_version=self.ADAPTER_API_VERSION,
            adapter_id=cap.adapter_id,
            version=cap.version,
            target_framework=cap.target_framework,
            capabilities=cap,
        )

    def build_task_spec(
        self, task: Dict[str, Any], condition: Dict[str, Any]
    ) -> AdapterTaskSpec:
        raise NotImplementedError("build_task_spec is not implemented")

    def execute(
        self, spec: AdapterTaskSpec, run_context: RunContext
    ) -> AdapterOutcome:
        raise NotImplementedError("execute is not implemented")

    def reset(self) -> None:
        raise NotImplementedError("reset is not implemented")

    def capabilities(self) -> AdapterCapability:
        raise NotImplementedError("capabilities is not implemented")
