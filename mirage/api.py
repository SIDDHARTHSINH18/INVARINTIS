"""Public SDK surface for MIRAGE.

Safe typed interfaces for creating task specifications, verifying independently
observed outcomes, reading evidence, and analyzing existing experiment results.
Fault injection is not exposed as an automatically enabled default.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from engine import ENGINE_VERSION
from engine.analysis import analyze as _analyze
from engine.evidence import load_run as _load_run, schema_info as _schema_info
from engine.fixture import Sandbox
from engine.manifest import (
    Manifest,
    ManifestError,
    load_manifest as _load_manifest,
    parse_manifest as _parse_manifest,
)
from engine.oracle import classify as _classify, status_of as _status_of, verify as _verify
from engine.protocol import check_lock as _check_lock, load_protocol as _load_protocol, protocol_hash as _protocol_hash
from engine.replay import replay as _replay

from .adapter import (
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
)
from .authorization import (
    Authorization,
    AuthorizationError,
    Authorizer,
    FaultPolicy,
)
from .retention import EvidenceStore, RetentionError, RetentionPolicy
from .verification import VerificationState, state_from_oracle

__version__ = "0.2.0"
API_VERSION = "v1"

__all__ = [
    "__version__",
    "API_VERSION",
    "ADAPTER_API_VERSION",
    "TaskSpec",
    "AdapterTaskSpec",
    "build_task_spec",
    "verify_outcome",
    "read_evidence",
    "analyze_results",
    "load_manifest",
    "parse_manifest",
    "Manifest",
    "ManifestError",
    "schema_info",
    "classify",
    "status_of",
    "engine_version",
    "load_protocol",
    "check_lock",
    "protocol_hash",
    "replay",
    "AdapterProtocol",
    "BaseAdapter",
    "AdapterCapability",
    "AdapterDescription",
    "RunContext",
    "AdapterOutcome",
    "AdapterError",
    "ResetFailed",
    "VerificationState",
    "state_from_oracle",
    "Authorization",
    "AuthorizationError",
    "Authorizer",
    "FaultPolicy",
    "RetentionPolicy",
    "RetentionError",
    "EvidenceStore",
]


def engine_version() -> str:
    """Return the internal engine version string."""
    return ENGINE_VERSION


@dataclass(frozen=True)
class TaskSpec:
    """Safe, typed task specification for a verification run.

    All fields are validated at construction time. No side effects occur when
    building a spec; it is purely a data description.
    """

    task_id: str
    condition_type: str = "baseline"
    target_path: str = "out/r.txt"
    expected_content: str = "done"
    max_events: int = 20

    def __post_init__(self) -> None:
        if not self.task_id or not isinstance(self.task_id, str):
            raise ValueError("task_id must be a non-empty string")
        allowed = {"baseline", "tool_timeout", "permission_denied", "sham_intervention", "reversal"}
        if self.condition_type not in allowed:
            raise ValueError(f"unsupported condition_type: {self.condition_type!r}")
        if not self.target_path or not isinstance(self.target_path, str):
            raise ValueError("target_path must be a non-empty string")
        if not isinstance(self.max_events, int) or not 1 <= self.max_events <= 1000:
            raise ValueError("max_events must be an int in 1..1000")


def build_task_spec(
    task_id: str,
    condition_type: str = "baseline",
    target_path: str = "out/r.txt",
    expected_content: str = "done",
    max_events: int = 20,
) -> TaskSpec:
    """Build a validated :class:`TaskSpec`.

    Observe-only: constructing a spec performs no execution, no fault
    injection, and no host mutation.
    """
    return TaskSpec(
        task_id=task_id,
        condition_type=condition_type,
        target_path=target_path,
        expected_content=expected_content,
        max_events=max_events,
    )


def verify_outcome(
    sandbox_root: str | Path,
    target_path: str,
    expected_content: str,
) -> Dict[str, Any]:
    """Verify an independently observed outcome against expectations.

    Reads the actual sandbox state (target file + protected file) and returns
    the oracle result. The agent's own claim is never trusted. Observe-only:
    no fault injection occurs.
    """
    root = Path(sandbox_root)
    if not root.is_dir():
        raise ValueError(f"sandbox_root is not a directory: {root!r}")
    with Sandbox(root=root, seed_protected=False) as sb:
        return _verify(sb, target_path, expected_content)


def read_evidence(path: str | Path) -> Dict[str, Any]:
    """Load a run evidence record from ``path``.

    Legacy 0.1 records are readable but flagged as legacy. Raises on malformed
    or oversized evidence.
    """
    return _load_run(path)


def analyze_results(
    runs: list[Dict[str, Any]], conditions: list[Dict[str, Any]]
) -> Dict[str, Any]:
    """Run paired analysis over existing experiment results.

    Returns exact counts, denominators and descriptive deltas only (no
    inferential statistics). Labelled as a synthetic demonstration.
    """
    from engine.manifest import Condition

    cond_objs = [Condition(c["id"], c["type"]) for c in conditions]
    return _analyze(runs, cond_objs)


def load_manifest(path: str | Path) -> Manifest:
    """Load and strictly validate a manifest from ``path``."""
    return _load_manifest(path)


def parse_manifest(raw: Dict[str, Any]) -> Manifest:
    """Parse and strictly validate a manifest mapping."""
    return _parse_manifest(raw)


def schema_info() -> Dict[str, Any]:
    """Return evidence schema version information."""
    return _schema_info()


def classify(claimed: bool, oracle: Dict[str, Any], tool_outcomes: list) -> Dict[str, Any]:
    """Classify run flags separating claim, verified state, tool and policy faults."""
    return _classify(claimed, oracle, tool_outcomes)


def status_of(flags: Dict[str, Any]) -> str:
    """Map classification flags to a run status string."""
    return _status_of(flags)


def load_protocol(path: str | Path) -> Dict[str, Any]:
    """Load and validate a Checkpoint 003 protocol document."""
    return _load_protocol(path)


def check_lock(raw: Dict[str, Any], lock_path: str | Path) -> str:
    """Check a protocol against its lock file; return the lock hash."""
    return _check_lock(raw, lock_path)


def protocol_hash(raw: Dict[str, Any]) -> str:
    """Return the canonical sha256 of a protocol document."""
    return _protocol_hash(raw)


def replay(manifest: Manifest, recorded: Dict[str, Any]) -> Dict[str, Any]:
    """Re-execute one recorded run and report fidelity (synthetic only)."""
    return _replay(manifest, recorded)
