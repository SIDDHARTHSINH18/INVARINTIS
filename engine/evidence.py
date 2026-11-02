"""Module 4: redaction, bounded JSON evidence, schema check."""
import hashlib
import json
import re
from pathlib import Path
try:
    from .safe_paths import read_bytes, write_bytes
except ImportError:
    from safe_paths import read_bytes, write_bytes

MAX_BYTES = 1_000_000
LEGACY_SCHEMA = "0.1"
CURRENT_SCHEMA = "0.2"
_BASE_RUN_KEYS = {
    "schema_version", "run_id", "task_id", "experiment_id", "condition_id", "condition_type",
    "repetition", "manifest_sha256", "started_at", "finished_at", "status", "environment",
    "events", "tool_outcomes", "agent_claim", "verification", "flags", "reproduction",
    "errors", "limitations", "evidence_labels",
}
REQUIRED_RUN_KEYS = _BASE_RUN_KEYS | {"fixture_version", "pairing_key", "deadline"}
_PATTERNS = [
    (re.compile(r"(?i)\b(api[_-]?key|token|password|secret)\b\s*[=:]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9]{8,}"), "[REDACTED]"),
    (re.compile(r"(?i)[A-Z]:\\Users\\[^\\\s\"]+"), "[USER_PATH]"),
]


def redact(obj):
    if isinstance(obj, str):
        for pat, rep in _PATTERNS:
            obj = pat.sub(rep, obj)
        return obj
    if isinstance(obj, dict):
        return {k: redact(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [redact(v) for v in obj]
    return obj


def write_json(path, obj, evidence_root=None):
    """Redact, serialize deterministically, refuse overwrite; return sha256 of bytes."""
    data = (json.dumps(redact(obj), indent=2, sort_keys=True) + "\n").encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError("evidence exceeds size bound")
    write_bytes(Path(path).absolute(), data, evidence_root or Path(path).absolute().parent,
                MAX_BYTES, exclusive=True)
    return hashlib.sha256(data).hexdigest()


def _integrity_state(rec):
    """Determine the integrity state of a run record.

    Returns one of: VERIFIED, MISMATCH, UNVERIFIED, LEGACY_UNVERIFIED

    VERIFIED: evidence_hash matches the canonical serialization of the record content
    MISMATCH: evidence_hash does not match the record content
    UNVERIFIED: no evidence_hash present (e.g., record without hash)
    LEGACY_UNVERIFIED: legacy 0.1 record where hash cannot be validated
    """
    ver = rec.get("schema_version")
    if ver == LEGACY_SCHEMA:
        return "LEGACY_UNVERIFIED"
    eh = rec.get("evidence_hash")
    if eh is None:
        return "UNVERIFIED"
    # Re-compute expected hash from the record (excluding evidence_hash itself
    # to avoid circular dependency), then compare
    # Exclude evidence_hash and loader-added private annotations (e.g. "_legacy").
    rec_copy = {k: v for k, v in rec.items() if k != "evidence_hash" and not k.startswith("_")}
    expected = hashlib.sha256(
        json.dumps(rec_copy, sort_keys=True).encode("utf-8")
    ).hexdigest()
    if expected == eh:
        return "VERIFIED"
    return "MISMATCH"


def load_run(path, evidence_root=None):
    """Load a run record. Legacy 0.1 records are readable but flagged as legacy."""
    p = Path(path).absolute()
    return load_run_bytes(read_bytes(p, evidence_root or p.absolute().parent, MAX_BYTES))


def load_run_bytes(data):
    """Validate exactly the byte snapshot whose persisted digest was checked."""
    if len(data) > MAX_BYTES:
        raise ValueError("evidence file too large")
    rec = json.loads(data)
    ver = rec.get("schema_version")
    if ver not in (LEGACY_SCHEMA, CURRENT_SCHEMA):
        raise ValueError(f"unsupported evidence schema_version: {ver!r}")
    required = _BASE_RUN_KEYS if ver == LEGACY_SCHEMA else REQUIRED_RUN_KEYS
    missing = required - set(rec)
    if missing:
        raise ValueError(f"evidence missing keys: {sorted(missing)}")
    rec["_legacy"] = ver == LEGACY_SCHEMA
    rec["_integrity"] = _integrity_state(rec)
    return rec


def schema_info():
    return {"current": CURRENT_SCHEMA, "legacy_readable": [LEGACY_SCHEMA],
            "note": "0.1 records are read-only; the engine never rewrites them."}
