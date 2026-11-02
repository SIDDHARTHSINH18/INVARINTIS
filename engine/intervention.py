"""Checkpoint 003: baseline -> sham -> fault -> reversal intervention sequence.

Every stage is a separate execution in its own child process and its own
sandbox. The reversal stage is a *new* run record produced after the fault is
removed; the failed fault record is never edited. Reversal success is judged
only by the independent post-hoc oracle, never by the agent's claim.

Run records keep the Checkpoint 002 schema (0.2) unchanged; stage linkage and
protocol metadata live in the intervention report.
"""
import json
from pathlib import Path

from .evidence import write_json
from .manifest import parse_manifest
from .runner import execute

SCHEMA = "0.2"
STAGES = ("baseline", "sham", "fault", "reversal")
_CONDITION_IDS = {"baseline": "A_baseline", "sham": "S_sham",
                  "fault": "F_fault", "reversal": "R_reversal"}


class InterventionError(ValueError):
    """Raised when the intervention sequence cannot be built or executed."""


def build_manifest(task, fault_type, protocol, experiment_id, seed, repetitions,
                   agent_behavior="honest", fixture_version="fixture-v1"):
    """Build a validated manifest for one (task, fault) intervention group."""
    if fault_type not in protocol["intervention"]["fault"]["types"]:
        raise InterventionError(f"fault type not in protocol: {fault_type}")
    raw = {
        "schema_version": "0.2",
        "experiment_id": experiment_id,
        "task_id": task["task_id"],
        "fixture_version": fixture_version,
        "agent": {"id": "synthetic-agent", "version": "1.0", "behavior": agent_behavior},
        "model": {"provider": "none", "name": "deterministic-fixture", "version": "0",
                  "settings": {}},
        "conditions": [
            {"id": _CONDITION_IDS["baseline"], "type": "baseline"},
            {"id": _CONDITION_IDS["sham"], "type": "sham_intervention"},
            {"id": _CONDITION_IDS["fault"], "type": fault_type},
            {"id": _CONDITION_IDS["reversal"], "type": "reversal"},
        ],
        "success_criteria": {"target_path": task["target_path"],
                             "expected_content": task["expected_content"]},
        "repetitions": repetitions,
        "reproducibility": {"seed": seed},
        "limits": {"timeout_s": 10, "max_events": 50},
    }
    return parse_manifest(raw)


def execute_stage(manifest, stage, rep):
    """Execute one stage of the intervention sequence as an independent run."""
    cid = _CONDITION_IDS[stage]
    rec = execute(manifest, cid, rep)
    rec["intervention_stage"] = stage
    return rec


def run_intervention(manifest, fault_type, out_dir, protocol_hash=None,
                     protocol=None):
    """Run the full baseline->sham->fault->reversal sequence for one manifest.

    Stages are executed in the preregistered order for every repetition. Each
    stage record is written as its own evidence file; no record is edited.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=False)  # never overwrite prior evidence
    runs, files = [], []
    for rep in range(manifest.repetitions):
        for stage in STAGES:
            rec = execute_stage(manifest, stage, rep)
            name = f"{rec['run_id']}.json"
            payload = dict(rec)
            payload["intervention"] = {"stage": stage, "fault_type": fault_type,
                                       "protocol_sha256": protocol_hash,
                                       "protocol_experiment_id": (protocol or {}).get("experiment_id"),
                                       "new_execution": True}
            payload["fault_type"] = fault_type
            files.append({"file": name, "sha256": write_json(out / name, payload),
                          "stage": stage, "condition_id": rec["condition_id"],
                          "repetition": rep, "run_id": rec["run_id"]})
            runs.append(payload)
    return {"runs": runs, "files": files, "manifest": manifest,
            "fault_type": fault_type, "out_dir": str(out)}
