"""MTR-001 Sprint 1 — Paired Execution Coordinator (core imports and manifest)

DO NOT modify V1.1 tool contracts or server behavior.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

TASK_MANIFEST_PATH = ROOT / "task_manifests" / "v1" / "sprint1_task.json"


def load_task_manifest() -> dict:
    """Load and validate the frozen task manifest."""
    raw = TASK_MANIFEST_PATH.read_bytes()
    manifest = json.loads(raw)
    required = {
        "task_id", "version", "title", "allowed_tools",
        "execution_constraints", "invariant_definitions", "evidence_requirements"
    }
    missing = required - set(manifest.keys())
    if missing:
        raise ValueError(f"Task manifest missing required keys: {sorted(missing)}")
    manifest_hash = hashlib.sha256(raw).hexdigest()
    manifest["_manifest_hash"] = manifest_hash
    return manifest


# ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───
# Service bootstrap and MPI communication
# ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ─── ───