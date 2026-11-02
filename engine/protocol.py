"""Checkpoint 003: preregistered protocol with a locked content hash.

The protocol is validated strictly before any Checkpoint 003 evidence is
collected. A lock file records the SHA-256 of the canonical protocol bytes; if
the protocol file changes after locking, the lock check fails closed and no
evidence may be collected.
"""
import hashlib
import json
from pathlib import Path

PROTOCOL_SCHEMA = "cp003-v1"
MAX_PROTOCOL_BYTES = 262_144

_REQUIRED_TOP = ("protocol_version", "experiment_id", "locked", "hypotheses",
                 "primary_outcome", "success_criteria", "intervention", "sham",
                 "held_out", "pairing", "seeds", "repetitions", "analysis",
                 "failure_criteria", "exclusion_criteria")


class ProtocolError(ValueError):
    """Raised for any invalid or unlocked protocol."""


def canonical_bytes(raw):
    """Deterministic serialization used for hashing and for storage."""
    return (json.dumps(raw, indent=2, sort_keys=True) + "\n").encode("utf-8")


def protocol_hash(raw):
    return hashlib.sha256(canonical_bytes(raw)).hexdigest()


def validate_protocol(raw):
    """Validate the protocol structure; return the raw dict (unchanged)."""
    if not isinstance(raw, dict):
        raise ProtocolError("protocol must be an object")
    missing = [k for k in _REQUIRED_TOP if k not in raw]
    if missing:
        raise ProtocolError(f"protocol missing fields: {missing}")
    unknown = set(raw) - set(_REQUIRED_TOP)
    if unknown:
        raise ProtocolError(f"unknown protocol fields: {sorted(unknown)}")
    if raw["protocol_version"] != PROTOCOL_SCHEMA:
        raise ProtocolError(f"protocol_version must be {PROTOCOL_SCHEMA!r}")
    if raw["locked"] is not True:
        raise ProtocolError("protocol must be marked locked=true before collection")
    h = raw["hypotheses"]
    for k in ("primary", "null"):
        if not isinstance(h.get(k), str) or not h[k].strip():
            raise ProtocolError(f"hypotheses.{k} must be a non-empty string")
    if not isinstance(raw["primary_outcome"], dict) or not raw["primary_outcome"].get("name"):
        raise ProtocolError("primary_outcome.name is required")
    sc = raw["success_criteria"]
    if not isinstance(sc, dict) or not sc:
        raise ProtocolError("success_criteria must be a non-empty object")
    for k, v in sc.items():
        if k.endswith("_must_match_baseline"):
            if not isinstance(v, bool):
                raise ProtocolError(f"success_criteria.{k} must be boolean")
            continue
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise ProtocolError(f"success_criteria.{k} must be numeric")
    iv = raw["intervention"]
    if not isinstance(iv, dict) or "fault" not in iv or "reversal" not in iv:
        raise ProtocolError("intervention must define fault and reversal")
    if iv["reversal"].get("method") != "remove_fault_fresh_execution":
        raise ProtocolError("reversal method must be remove_fault_fresh_execution")
    held = raw["held_out"]
    for k in ("dev_fixture_file", "held_out_fixture_file", "n_tasks", "separation_rules"):
        if k not in held:
            raise ProtocolError(f"held_out missing {k}")
    if not isinstance(held["n_tasks"], int) or held["n_tasks"] < 1:
        raise ProtocolError("held_out.n_tasks must be a positive integer")
    if not held.get("limitation"):
        raise ProtocolError("held_out.limitation must be documented")
    pair = raw["pairing"]
    for k in ("key_fields", "rule", "stage_order"):
        if k not in pair:
            raise ProtocolError(f"pairing missing {k}")
    if list(pair["stage_order"]) != ["baseline", "sham", "fault", "reversal"]:
        raise ProtocolError("pairing.stage_order must be baseline, sham, fault, reversal")
    for k in ("primary", "held_out"):
        s = raw["seeds"].get(k)
        if isinstance(s, bool) or not isinstance(s, int):
            raise ProtocolError(f"seeds.{k} must be an integer")
        n = raw["repetitions"].get(k)
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ProtocolError(f"repetitions.{k} must be a positive integer")
    if not raw["failure_criteria"] or not raw["exclusion_criteria"]:
        raise ProtocolError("failure and exclusion criteria are required")
    return raw


def load_protocol(path):
    p = Path(path)
    if p.stat().st_size > MAX_PROTOCOL_BYTES:
        raise ProtocolError("protocol file too large")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ProtocolError(f"invalid protocol JSON: {e}") from e
    validate_protocol(raw)
    return raw


def lock_protocol(raw, lock_path):
    """Write the lock file with the protocol hash. Fails if a lock already exists."""
    lp = Path(lock_path)
    if lp.exists():
        raise ProtocolError(f"lock file already exists: {lp}")
    h = protocol_hash(raw)
    lp.write_text(json.dumps({"protocol_sha256": h,
                               "protocol_version": raw["protocol_version"],
                               "algorithm": "sha256",
                               "canonicalization": "json.dumps(indent=2,sort_keys=True)+newline"},
                              indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return h


def check_lock(raw, lock_path):
    """Fail closed if the protocol no longer matches its lock."""
    lp = Path(lock_path)
    if not lp.exists():
        raise ProtocolError(f"protocol lock file missing: {lp}")
    try:
        lock = json.loads(lp.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ProtocolError(f"invalid lock file: {e}") from e
    expected = lock.get("protocol_sha256")
    actual = protocol_hash(raw)
    if expected != actual:
        raise ProtocolError(
            f"protocol hash mismatch: locked={expected} actual={actual}; "
            "the protocol was changed after locking")
    return {"locked_sha256": expected, "actual_sha256": actual, "intact": True}
