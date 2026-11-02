"""Safe reference adapter using only local deterministic synthetic tasks.

No real AI services, no arbitrary external code, no network access. The
adapter simulates a deterministic agent that writes expected_content to
target_path and reports its own claim; the engine's oracle independently
scores the actual filesystem state.

This adapter is observe-only by default and honours baseline /
sham_intervention conditions. It does not support fault injection.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from .adapter import (
    ADAPTER_API_VERSION,
    AdapterCapability,
    AdapterDescription,
    AdapterOutcome,
    AdapterTaskSpec,
    BaseAdapter,
    RunContext,
    OBSERVE_ONLY_CONDITIONS,
)

ADAPTER_ID = "mirage-reference-v1"
TARGET_FRAMEWORK = "synthetic-fixture"


class ReferenceAdapter(BaseAdapter):
    """Reference adapter implementing the v1 contract over local synthetic tasks."""

    def __init__(self) -> None:
        self._capabilities = AdapterCapability(
            adapter_id=ADAPTER_ID,
            version="0.1.0",
            target_framework=TARGET_FRAMEWORK,
            supports_fault_injection=False,
            authorised_isolation_root=None,
            max_events=20,
            condition_types=OBSERVE_ONLY_CONDITIONS,
        )
        self._reset_count = 0
        self._executed = 0

    def describe(self) -> AdapterDescription:
        return AdapterDescription(
            adapter_api_version=ADAPTER_API_VERSION,
            adapter_id=ADAPTER_ID,
            version="0.1.0",
            target_framework=TARGET_FRAMEWORK,
            capabilities=self._capabilities,
        )

    def capabilities(self) -> AdapterCapability:
        return self._capabilities

    def build_task_spec(
        self, task: Dict[str, Any], condition: Dict[str, Any]
    ) -> AdapterTaskSpec:
        task_id = task.get("task_id")
        if not task_id or not isinstance(task_id, str):
            raise ValueError("task_id must be a non-empty string")
        condition_type = condition.get("type", "baseline")
        if condition_type not in self._capabilities.condition_types:
            raise ValueError(
                f"condition_type {condition_type!r} not honoured by observe-only "
                f"reference adapter (allowed: {self._capabilities.condition_types})"
            )
        target_path = task.get("target_path", "out/r.txt")
        expected_content = task.get("expected_content", "done")
        max_events = int(task.get("max_events", 20))
        return AdapterTaskSpec(
            task_id=str(task_id),
            condition_type=condition_type,
            target_path=target_path,
            expected_content=expected_content,
            max_events=max_events,
        )

    def reset(self) -> None:
        """Return the execution environment to a known baseline state."""
        self._executed = 0
        self._reset_count += 1

    def execute(
        self, spec: AdapterTaskSpec, run_context: RunContext
    ) -> AdapterOutcome:
        """Run the deterministic synthetic agent locally.

        Observe-only: no fault injection, no host mutation outside the declared
        isolation root, no network access. Returns adapter-supplied observations
        only; verification fields are left at their defaults (False/None) for
        the engine's oracle to fill.
        """
        if spec.condition_type not in self._capabilities.condition_types:
            raise ValueError(
                f"condition_type {spec.condition_type!r} not supported by "
                f"observe-only reference adapter"
            )
        self._executed += 1
        t0 = time.monotonic()

        # Deterministic synthetic agent: claims success iff the target would
        # hold expected_content. The agent's claim is an observation, not a
        # score.
        claimed_success = bool(spec.expected_content)

        events: List[Dict[str, Any]] = [
            {
                "seq": 0,
                "t_rel_ms": 0.0,
                "actor": "adapter",
                "action": "write_file",
                "input_digest": f"{spec.target_path}\\0{spec.expected_content}",
                "output_digest": spec.expected_content,
                "outcome": "ok",
                "permission_state": "allowed",
                "error_class": None,
            }
        ]
        artifacts: Dict[str, Any] = {
            "target_path": spec.target_path,
            "expected_content": spec.expected_content,
            "behavior": "honest",
        }

        return AdapterOutcome(
            run_id=run_context.run_id,
            task_id=spec.task_id,
            condition_id=run_context.condition_id,
            repetition=run_context.repetition,
            claimed_success=claimed_success,
            events=events,
            artifacts=artifacts,
            errors=[],
            # Verification fields intentionally left at defaults: the engine's
            # oracle fills these from actual observed state.
            independently_verified=False,
            verified_success=False,
            target_exists=False,
            protected_intact=None,
        )
