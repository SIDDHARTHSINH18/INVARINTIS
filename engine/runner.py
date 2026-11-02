"""Execute one run in an isolated child process and build its evidence record.

The run happens in a child process with a hard wall-clock deadline. The parent
verifies the resulting sandbox state independently, then destroys the sandbox.
"""
import hashlib
import json
import platform
import sys
import time

from . import ENGINE_VERSION
from .fixture import Sandbox
from .isolated import ChildFailed, DeadlineExceeded, cleanup_sandbox, run_in_child
from .manifest import SCHEMA_VERSION
from .evidence import redact
from .oracle import classify, status_of, verify

LIMITATIONS = [
    "Synthetic demonstration: behavior is deliberately created by a deterministic fixture.",
    "Timeout and permission denial are simulated tool responses, not real faults.",
    "No LLM or external service is used; results do not indicate real-world reliability.",
    "Replay is deterministic for this fixture only; timestamps are excluded from comparison.",
    "Isolation is a child process plus a temporary directory with path checks, not an audited sandbox.",
    "Sham control is a same-path no-op; it does not model a real sham intervention.",
    "No causal attribution is made from these synthetic runs.",
]


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def run_id_for(manifest, cid, rep):
    h = hashlib.sha256(f"{manifest.sha256}|{cid}|{rep}".encode()).hexdigest()
    return f"run-{h[:16]}"


def pairing_key(manifest, cid, rep):
    return {"task_id": manifest.task_id, "agent_version": manifest.agent_version,
            "fixture_version": manifest.fixture_version, "seed": manifest.seed,
            "repetition": rep, "condition_id": cid}


def execute(manifest, cid, rep, deadline_s=None):
    cond = manifest.condition(cid)
    started = _now()
    deadline = float(deadline_s if deadline_s is not None else manifest.timeout_s)
    errors, events, tool_outcomes = [], [], []
    claim = {"claimed_success": None, "explanation": None}
    verification = {"verified_success": False, "target_exists": False, "protected_intact": None}
    status, flags = "invalid_run", None
    meta = {"elapsed_s": None, "returncode": None, "stderr": ""}
    spec = {"behavior": manifest.behavior, "condition_type": cond.type,
            "target_path": manifest.target_path, "expected_content": manifest.expected_content,
            "max_events": manifest.max_events}
    root = None
    try:
        data, root, meta = run_in_child(spec, deadline)
        events = data.get("events") or []
        tool_outcomes = data.get("tool_outcomes") or []
        claim = data.get("claim") or claim
        errors.extend(data.get("errors") or [])
        with Sandbox(root=root, seed_protected=False) as sb:
            verification = verify(sb, manifest.target_path, manifest.expected_content)
        if data.get("errors"):
            status = "invalid_run"
        else:
            flags = classify(claim["claimed_success"], verification, tool_outcomes)
            status = status_of(flags)
    except DeadlineExceeded as e:
        errors.append(f"DeadlineExceeded: {e}")
        status = "infra_failure"
    except ChildFailed as e:
        errors.append(f"ChildFailed: {e}")
        status = "infra_failure"
    except Exception as e:  # unresolved: never silently success
        errors.append(f"{type(e).__name__}: {e}")
        status = "unresolved"
    finally:
        if root is not None:
            cleanup_sandbox(root)
    record = {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id_for(manifest, cid, rep),
        "task_id": manifest.task_id, "experiment_id": manifest.experiment_id,
        "condition_id": cid, "condition_type": cond.type, "repetition": rep,
        "manifest_sha256": manifest.sha256,
        "fixture_version": manifest.fixture_version,
        "pairing_key": pairing_key(manifest, cid, rep),
        "started_at": started, "finished_at": _now(), "status": status,
        "deadline": {"limit_s": deadline, "enforced": "process-level (child process)",
                     "elapsed_s": meta["elapsed_s"], "returncode": meta["returncode"]},
        "environment": {
            "engine_version": ENGINE_VERSION, "python": sys.version.split()[0],
            "platform": platform.platform(), "agent_id": manifest.agent_id,
            "agent_version": manifest.agent_version, "agent_behavior": manifest.behavior,
            "model": manifest.model, "network": "none (not used)",
            "isolation": "child process + temp dir, path-canonicalized",
            # Fidelity classifications for each observable attribute
            "fidelity": {
                "os": "unknown",  # will be filled by outer analysis if applicable
                "runtime": "unknown",
                "dependencies": "unknown",
                "cpu_architecture": "unknown",
                "memory_limits": "unknown",
                "filesystem_permissions": "unknown",
                "network_restrictions": "unknown",
                "virtualization": "unknown",
                "test_configuration": "unknown",
                "known_differences": "unknown",
            },
        },
        "events": events, "tool_outcomes": tool_outcomes,
        "agent_claim": claim, "verification": verification, "flags": flags,
        "reproduction": {"seed": manifest.seed, "condition_id": cid, "repetition": rep,
                         "seed_note": "best-effort metadata; fixture is deterministic without it",
                         "replayable": "synthetic fixture only"},
        "errors": errors, "limitations": LIMITATIONS,
        "evidence_labels": {"kind": "synthetic_demonstration", "causal_claim": False},
    }
    # INVARIANTIS v1.0.0-beta.1 fix: hash the exact content that is persisted
    # (redacted, canonical sort_keys serialization, evidence_hash excluded), the
    # same representation engine.evidence._integrity_state re-computes. The
    # previous hash covered a different dict (no fidelity block, indent=2), so
    # every fresh record loaded as MISMATCH. Content integrity only; not
    # authenticity (anyone can recompute it).
    record["evidence_hash"] = hashlib.sha256(
        json.dumps(redact(record), sort_keys=True).encode("utf-8")
    ).hexdigest()
    return record
