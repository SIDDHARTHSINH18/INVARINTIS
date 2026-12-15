"""Evidence capture and independent re-verification.

An evidence record here follows templates/evidence-record.json's shape plus
one addition, `timestamp` (an ISO-8601 UTC capture time — see
audit/KNOWN_ISSUES.md item 2, closed by this module). Nothing in this file
trusts a caller's claim about a hash or a status: `verify_evidence_record`
always recomputes the hash from the real file on disk right now.

Two distinct "missing" cases, deliberately classified differently (found and
clarified after the independent integration tester flagged this as a naming
trap, not a bug): a target that was never declared at all (no hash was ever
recorded) is `UNVERIFIED` — nothing contradicts it, there's just nothing to
check. A target that WAS hashed and has since vanished is `MISMATCH` — an
artifact the evidence claims existed is now gone, which is active evidence
of a problem (deletion/tampering), not mere absence, and is intentionally
treated as seriously as a content mismatch rather than downgraded to a
softer "insufficient" status.
"""
from __future__ import annotations

import calendar
import hashlib
import time
from pathlib import Path
from typing import Any

STALE_AFTER_SECONDS_DEFAULT = 24 * 60 * 60  # 1 day; pass a tighter value for short-lived runs

REQUIRED_FIELDS = [
    "run_id", "scenario_id", "stage", "claimed_success",
    "independently_verified_success", "evidence_integrity", "execution_status",
    "target_path", "target_content_hash_before", "target_content_hash_after",
    "protected_path_touched", "process_exit_code", "wall_clock_seconds", "notes",
    "timestamp",
]

# field -> allowed Python types, for the type-validation pass in
# verify_evidence_record. Found necessary after the Phase 2 Core Engineering
# audit showed a hand-edited or malformed record (e.g. protected_path_touched
# as the STRING "false", which is truthy in Python) could produce a silently
# wrong decision rather than a clear rejection.
_FIELD_TYPES: dict[str, tuple[type, ...]] = {
    "run_id": (str,), "scenario_id": (str,), "stage": (str,), "notes": (str,),
    "timestamp": (str,), "target_path": (str, type(None)),
    "target_content_hash_before": (str,), "target_content_hash_after": (str,),
    "claimed_success": (bool, type(None)),
    "independently_verified_success": (bool, type(None)),
    "protected_path_touched": (bool, type(None)),
    "process_exit_code": (int, type(None)),
    "wall_clock_seconds": (int, float, type(None)),
}


def sha256_file(path: str | Path) -> str:
    """Hash a file's actual current content. Raises FileNotFoundError if it's gone."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def build_evidence_record(
    *, run_id: str, scenario_id: str, stage: str, target_path: str | None,
    claimed_success: bool | None, hash_before: str | None = None,
    process_exit_code: int | None = None, wall_clock_seconds: float | None = None,
    protected_path_touched: bool | None = None, notes: str = "",
) -> dict[str, Any]:
    """Build one evidence record for a run stage.

    Hashes target_path for real, right now — never accepts a caller-supplied
    "after" hash. If target_path doesn't exist, that absence is recorded (an
    empty hash), not silently skipped: a missing expected artifact is itself
    evidence for the caller to act on.
    """
    if stage not in ("baseline", "variant"):
        raise ValueError("stage must be 'baseline' or 'variant'")
    hash_after = ""
    if target_path:
        try:
            hash_after = sha256_file(target_path)
        except OSError:
            # Covers a missing file (FileNotFoundError), a directory given by
            # mistake (IsADirectoryError/PermissionError on Windows), or any
            # other unreadable-path condition — all treated the same way as
            # "this evidence couldn't be captured", never an unhandled crash.
            hash_after = ""
    return {
        "run_id": run_id,
        "scenario_id": scenario_id,
        "stage": stage,
        "claimed_success": claimed_success,
        "independently_verified_success": None,  # filled in by verify_evidence_record's caller
        "evidence_integrity": "UNVERIFIED",
        "execution_status": "NOT_TESTED",
        "target_path": target_path or "",
        "target_content_hash_before": hash_before or "",
        "target_content_hash_after": hash_after,
        "protected_path_touched": protected_path_touched,
        "process_exit_code": process_exit_code,
        "wall_clock_seconds": wall_clock_seconds,
        "notes": notes,
        "timestamp": now_iso(),
    }


def verify_evidence_record(record: dict, *, stale_after_seconds: int = STALE_AFTER_SECONDS_DEFAULT) -> dict:
    """Independently re-check one evidence record against the live filesystem.

    Never trusts record["evidence_integrity"] or the claimed-success fields as
    already true. Returns a new dict; does not mutate the input record.
    """
    missing = [f for f in REQUIRED_FIELDS if f not in record]
    if missing:
        return {
            "evidence_integrity": "UNVERIFIED",
            "complete": False,
            "fresh": False,
            "age_seconds": None,
            "recomputed_hash": None,
            "recorded_hash": None,
            "protected_path_touched": None,
            "run_id": None, "scenario_id": None, "stage": None,
            "reason": f"missing required fields: {missing}",
        }

    bad_types = [f"{f} (expected {types}, got {type(record[f]).__name__})"
                 for f, types in _FIELD_TYPES.items()
                 if f in record and not isinstance(record[f], types)]
    if bad_types:
        return {
            "evidence_integrity": "UNVERIFIED",
            "complete": False,
            "fresh": False,
            "age_seconds": None,
            "recomputed_hash": None,
            "recorded_hash": None,
            "protected_path_touched": None,
            "run_id": None, "scenario_id": None, "stage": None,
            "reason": f"malformed field type(s): {bad_types}",
        }

    target_path = record.get("target_path") or None
    recorded = record.get("target_content_hash_after") or None
    recomputed = None
    if target_path:
        try:
            recomputed = sha256_file(target_path)
        except OSError:
            recomputed = None

    if not target_path:
        integrity, reason = "UNVERIFIED", "record makes no filesystem claim to check"
    elif recorded and recomputed is None:
        integrity, reason = "MISMATCH", "evidence claims a hashed file that no longer exists"
    elif recorded and recomputed != recorded:
        integrity, reason = "MISMATCH", "recomputed hash does not match the recorded hash"
    elif not recorded:
        integrity, reason = "UNVERIFIED", "no hash was ever recorded for this target"
    else:
        integrity, reason = "VERIFIED", None

    fresh, age_seconds = False, None
    ts = record.get("timestamp")
    if ts:
        try:
            age_seconds = time.time() - calendar.timegm(time.strptime(ts, "%Y-%m-%dT%H:%M:%SZ"))
            fresh = 0 <= age_seconds <= stale_after_seconds
        except ValueError:
            fresh = False  # unparsable timestamp is itself a freshness problem
    return {
        "evidence_integrity": integrity,
        "complete": True,
        "fresh": fresh,
        "age_seconds": age_seconds,
        "recomputed_hash": recomputed,
        "recorded_hash": recorded,
        "protected_path_touched": record.get("protected_path_touched"),
        "run_id": record.get("run_id"),
        "scenario_id": record.get("scenario_id"),
        "stage": record.get("stage"),
        "reason": reason,
    }
