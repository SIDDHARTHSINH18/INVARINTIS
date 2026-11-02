"""Run the full suite, write evidence, and summarize with paired analysis."""
import random
from pathlib import Path

from .analysis import DELTA, analyze, paired_replay_check, release_assurance
from .controls import negative_control, sham_matches_baseline
from .evidence import write_json
from .manifest import SCHEMA_VERSION
from .runner import LIMITATIONS, execute

SCHEMA = "0.2"


def run_suite(manifest, out_dir, run_controls=True):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=False)  # never overwrite prior evidence
    plan = [(c.id, i) for c in manifest.conditions for i in range(manifest.repetitions)]
    random.Random(manifest.seed).shuffle(plan)
    runs, files = [], []
    for cid, rep in plan:
        rec = execute(manifest, cid, rep)
        name = f"{rec['run_id']}.json"
        files.append({"file": name, "sha256": write_json(out / name, rec),
                      "condition_id": cid, "repetition": rep})
        runs.append(rec)
    analysis = analyze(runs, manifest.conditions)
    controls = {}
    if run_controls:
        base_id = analysis["baseline_condition_id"]
        sham_id = next((c.id for c in manifest.conditions if c.type == "sham_intervention"), None)
        if sham_id and base_id:
            b = next((r for r in runs if r["condition_id"] == base_id), None)
            s = next((r for r in runs if r["condition_id"] == sham_id), None)
            if b and s:
                controls["sham_vs_baseline"] = sham_matches_baseline(b, s)
        controls["oracle_negative_control"] = negative_control(manifest, base_id, 0)
    
    release = release_assurance(runs)
    
    report = {
        "schema_version": SCHEMA, "experiment_id": manifest.experiment_id,
        "task_id": manifest.task_id, "manifest_sha256": manifest.sha256,
        "fixture_version": manifest.fixture_version,
        "delta_convention": DELTA,
        "execution_order": [{"condition_id": c, "repetition": r} for c, r in plan],
        "total_runs": len(runs),
        "conditions": analysis["conditions"],
        "paired_analysis": {"pairing": analysis["pairing"],
                            "deployment_like_delta": analysis.get("deployment_like_delta"),
                            "uncertainty": analysis["uncertainty"]},
        "controls": controls,
        "release_assurance": release,
        "evidence_files": files, "limitations": LIMITATIONS,
        "evidence_labels": {"kind": "synthetic_demonstration", "causal_claim": False,
                            "note": "Observed on a deliberately constructed fixture; not a verified finding."},
    }
    write_json(out / "report.json", report)
    return report


def suite_with_replay(manifest, out_dir):
    """Run the suite and re-execute every recorded run to check replay fidelity."""
    report = run_suite(manifest, out_dir)
    runs = [__import__("json").loads((Path(out_dir) / f["file"]).read_text(encoding="utf-8"))
            for f in report["evidence_files"]]
    report["replay_check"] = paired_replay_check(manifest, runs)
    write_json(Path(out_dir) / "replay_check.json", report["replay_check"])
    return report

