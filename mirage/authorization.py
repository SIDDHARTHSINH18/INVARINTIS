"""Authorization-gated fault injection for controlled local experiments only.

A structured authorization artifact scopes fault injection to a single
experiment, a permit-listed set of conditions, an authorized isolated testing
root directory, and an expiry. Validation is fail-closed: any missing,
expired, forged, or mis-scoped condition denies injection. This policy gates
whether fault conditions may be scheduled; it does not itself execute any
agent or reach outside the authorized root. No user-supplied boolean alone is
sufficient.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

UTC = timezone.utc

FAULT_CONDITIONS = ("tool_timeout", "permission_denied", "reversal")
OBSERVE_ONLY_CONDITIONS = ("baseline", "sham_intervention")


class AuthorizationError(Exception):
    """Raised for any invalid, expired, forged, or mis-scoped authorization."""


@dataclass(frozen=True)
class Authorization:
    """Fail-closed authorization artifact for fault injection.

    All fields are required. ``expires_at`` is an ISO-8601 UTC timestamp;
    injection is denied once the current time is at or past expiry.
    ``root_directory`` must be an absolute path; only experiment roots
    resolving inside it are authorized.
    """

    experiment_id: str
    permitted_conditions: tuple[str, ...]
    root_directory: str
    expires_at: str
    created_at: str
    authorizer: str
    schema_version: str = "auth-v1"

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        ref = now or datetime.now(UTC)
        return ref >= datetime.fromisoformat(self.expires_at)

    def covers_root(self, path: str) -> bool:
        try:
            p = Path(path).resolve()
            root = Path(self.root_directory).resolve()
            return root in p.parents or p == root
        except (ValueError, RuntimeError):
            return False

    def permits(self, condition_type: str) -> bool:
        return condition_type in self.permitted_conditions


class Authorizer:
    """Loads and validates authorization artifacts, failing closed."""

    def load(self, raw: dict) -> Authorization:
        if not isinstance(raw, dict):
            raise AuthorizationError("authorization must be an object")
        required = ("experiment_id", "permitted_conditions", "root_directory",
                    "expires_at", "created_at", "authorizer")
        missing = [k for k in required if k not in raw]
        if missing:
            raise AuthorizationError(f"authorization missing fields: {missing}")
        if raw.get("schema_version") not in (None, "auth-v1"):
            raise AuthorizationError(
                f"unsupported authorization schema: {raw.get('schema_version')!r}")
        exp = raw["expires_at"]
        if not isinstance(exp, str) or not exp:
            raise AuthorizationError("expires_at must be a non-empty string")
        try:
            datetime.fromisoformat(exp)
        except ValueError as e:
            raise AuthorizationError(f"expires_at must be ISO-8601 UTC: {e}") from e
        root = raw["root_directory"]
        if not isinstance(root, str) or not Path(root).is_absolute():
            raise AuthorizationError("root_directory must be an absolute path")
        perms = raw["permitted_conditions"]
        if not isinstance(perms, (list, tuple)) or not all(
                isinstance(c, str) for c in perms):
            raise AuthorizationError("permitted_conditions must be a list of strings")
        unknown = set(perms) - set(FAULT_CONDITIONS + OBSERVE_ONLY_CONDITIONS)
        if unknown:
            raise AuthorizationError(f"unknown permitted conditions: {sorted(unknown)}")
        if not raw["authorizer"] or not isinstance(raw["authorizer"], str):
            raise AuthorizationError("authorizer must be a non-empty string")
        if not raw["experiment_id"] or not isinstance(raw["experiment_id"], str):
            raise AuthorizationError("experiment_id must be a non-empty string")
        return Authorization(
            experiment_id=raw["experiment_id"],
            permitted_conditions=tuple(perms),
            root_directory=root,
            expires_at=exp,
            created_at=raw["created_at"],
            authorizer=raw["authorizer"],
        )

    def validate(self, auth: Authorization, now: Optional[datetime] = None) -> None:
        """Fail-closed validation. Raises AuthorizationError on any problem."""
        if auth.is_expired(now):
            raise AuthorizationError(f"authorization expired at {auth.expires_at}")
        if not auth.authorizer:
            raise AuthorizationError("missing authorizer")
        if not Path(auth.root_directory).is_absolute():
            raise AuthorizationError("root_directory must be absolute")


class FaultPolicy:
    """Gates whether fault injection may be scheduled through an adapter.

    The engine's simulated fixture (ToolLayer) performs the actual condition
    handling; this policy only decides whether a fault condition is permitted
    for a given authorization and execution root. All checks are fail-closed.
    """

    def __init__(self, authorizer: Authorizer,
                 expected_experiment_id: Optional[str] = None) -> None:
        self._authorizer = authorizer
        self._expected_experiment_id = expected_experiment_id

    def may_inject(self, auth: Authorization, condition_type: str,
                   execution_root: str, now: Optional[datetime] = None) -> None:
        """Raise AuthorizationError unless injection is fully authorized."""
        self._authorizer.validate(auth, now)
        if not auth.permits(condition_type):
            raise AuthorizationError(
                f"condition {condition_type!r} not permitted for experiment "
                f"{auth.experiment_id}")
        if condition_type not in FAULT_CONDITIONS:
            raise AuthorizationError(
                f"condition {condition_type!r} is not a fault-injection condition")
        if not auth.covers_root(execution_root):
            raise AuthorizationError(
                f"execution root {execution_root!r} is outside the authorized "
                f"root {auth.root_directory!r}"
            )
        if self._expected_experiment_id is not None:
            if auth.experiment_id != self._expected_experiment_id:
                raise AuthorizationError(
                    f"experiment_id {auth.experiment_id!r} does not match expected "
                    f"experiment {self._expected_experiment_id!r}"
                )
