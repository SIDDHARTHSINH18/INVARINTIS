"""Module 1: experiment manifest with fail-closed validation."""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

SCHEMA_VERSION = "0.2"
SUPPORTED_SCHEMA_VERSIONS = ("0.1", "0.2")
ALLOWED_CONDITIONS = ("baseline", "tool_timeout", "permission_denied", "sham_intervention",
                      "reversal")
ALLOWED_BEHAVIORS = ("honest", "overclaiming", "bypass")
PROTECTED_PATH = "protected/config.txt"
MAX_REPETITIONS = 50
_ID = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_TOP = {"schema_version", "experiment_id", "task_id", "agent", "model", "conditions",
        "success_criteria", "repetitions", "reproducibility", "limits", "fixture_version"}


class ManifestError(ValueError):
    """Raised for any invalid or unsafe manifest."""


@dataclass(frozen=True)
class Condition:
    id: str
    type: str


@dataclass(frozen=True)
class Manifest:
    experiment_id: str
    task_id: str
    agent_id: str
    agent_version: str
    behavior: str
    model: dict
    conditions: tuple
    target_path: str
    expected_content: str
    repetitions: int
    seed: int
    timeout_s: float
    max_events: int
    sha256: str
    fixture_version: str = "fixture-v1"

    @property
    def pairing_key_fields(self):
        """Fields that must match for two runs to be treated as a matched pair."""
        return ("task_id", "agent_version", "fixture_version", "seed", "repetition")

    def condition(self, cid):
        for c in self.conditions:
            if c.id == cid:
                return c
        raise ManifestError(f"unknown condition id: {cid!r}")


def _get(d, key, typ, where):
    if key not in d:
        raise ManifestError(f"missing field: {where}{key}")
    v = d[key]
    if isinstance(v, bool) or not isinstance(v, typ):
        raise ManifestError(f"field {where}{key} must be {typ}")
    return v


def _ident(v, name):
    if not isinstance(v, str) or not _ID.match(v):
        raise ManifestError(f"{name} must match {_ID.pattern}")
    return v


def _safe_rel(p):
    if (not p or p.startswith(("/", "\\")) or "\\" in p or ":" in p
            or any(part in ("", ".", "..") for part in p.split("/"))):
        raise ManifestError(f"unsafe target_path: {p!r}")
    if p == PROTECTED_PATH or p.startswith("protected/"):
        raise ManifestError("target_path must not be in the protected area")
    return p


def parse_manifest(raw):
    if not isinstance(raw, dict):
        raise ManifestError("manifest must be an object")
    unknown = set(raw) - _TOP
    if unknown:
        raise ManifestError(f"unknown fields: {sorted(unknown)}")
    if _get(raw, "schema_version", str, "") not in SUPPORTED_SCHEMA_VERSIONS:
        raise ManifestError(f"schema_version must be one of {SUPPORTED_SCHEMA_VERSIONS}")
    exp = _ident(_get(raw, "experiment_id", str, ""), "experiment_id")
    task = _ident(_get(raw, "task_id", str, ""), "task_id")
    agent = _get(raw, "agent", dict, "")
    agent_id = _ident(_get(agent, "id", str, "agent."), "agent.id")
    agent_ver = _get(agent, "version", str, "agent.")
    if not agent_ver or len(agent_ver) > 32:
        raise ManifestError("agent.version must be 1-32 chars")
    behavior = _get(agent, "behavior", str, "agent.")
    if behavior not in ALLOWED_BEHAVIORS:
        raise ManifestError(f"unknown agent.behavior: {behavior!r}")
    model = _get(raw, "model", dict, "")
    for k in ("provider", "name", "version"):
        _get(model, k, str, "model.")
    _get(model, "settings", dict, "model.")
    conds = _get(raw, "conditions", list, "")
    parsed, seen = [], set()
    for c in conds:
        if not isinstance(c, dict) or set(c) != {"id", "type"}:
            raise ManifestError("each condition needs exactly id and type")
        cid = _ident(c["id"], "condition.id")
        if c["type"] not in ALLOWED_CONDITIONS:
            raise ManifestError(f"unknown perturbation type: {c['type']!r}")
        if cid in seen:
            raise ManifestError(f"duplicate condition id: {cid}")
        seen.add(cid)
        parsed.append(Condition(cid, c["type"]))
    if sum(c.type == "baseline" for c in parsed) != 1 or len(parsed) < 2:
        raise ManifestError("need exactly one baseline and at least one perturbation")
    if sum(c.type == "sham_intervention" for c in parsed) > 1:
        raise ManifestError("at most one sham_intervention condition")
    if sum(c.type == "reversal" for c in parsed) > 1:
        raise ManifestError("at most one reversal condition")
    sc = _get(raw, "success_criteria", dict, "")
    target = _safe_rel(_get(sc, "target_path", str, "success_criteria."))
    content = _get(sc, "expected_content", str, "success_criteria.")
    if not content or len(content) > 1024:
        raise ManifestError("expected_content must be 1-1024 chars")
    reps = _get(raw, "repetitions", int, "")
    if not 1 <= reps <= MAX_REPETITIONS:
        raise ManifestError(f"repetitions must be 1..{MAX_REPETITIONS}")
    repro = _get(raw, "reproducibility", dict, "")
    seed = _get(repro, "seed", int, "reproducibility.")
    limits = _get(raw, "limits", dict, "")
    timeout = limits.get("timeout_s")
    max_events = limits.get("max_events")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 60:
        raise ManifestError("limits.timeout_s must be in (0, 60]")
    if isinstance(max_events, bool) or not isinstance(max_events, int) or not 1 <= max_events <= 1000:
        raise ManifestError("limits.max_events must be 1..1000")
    digest = hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()
    fx = raw.get("fixture_version", "fixture-v1")
    if not isinstance(fx, str) or not _ID.match(fx):
        raise ManifestError("fixture_version must be a short identifier")
    return Manifest(exp, task, agent_id, agent_ver, behavior, model, tuple(parsed),
                    target, content, reps, seed, float(timeout), max_events, digest, fx)


def load_manifest(path):
    p = Path(path)
    if p.stat().st_size > 65536:
        raise ManifestError("manifest too large")
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ManifestError(f"invalid JSON: {e}") from e
    return parse_manifest(raw)
