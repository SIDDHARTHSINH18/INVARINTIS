"""Benchmark HARNESS for tools/ — preparation only, per this project's own
brief: "prepare a benchmark harness... do not publish benchmark results yet;
first prove the complete workflow executes correctly."

This measures the LOCAL evidence/comparison/decision pipeline in tools/ only.
It never contacts the private remote MIRAGE service (BLOCKED in this
environment — see audit/REMOTE_INTEGRATION_STATUS.md) and any numbers it
prints are a harness self-test, not a validated, publishable benchmark
result: the fixture set below is small and synthetic, not a representative
sample of real-world evidence.

Fixture types, each with a known ground-truth expected decision. These 10
map one-to-one onto the Phase 3 benchmark dataset's required categories
(see audit/BENCHMARK_DATASET.md for the full construction rationale of
each):
  genuine                 -> ADMISSIBLE   (Valid evidence: baseline/variant differ by one factor, both VERIFIED)
  tampered                -> INADMISSIBLE (Modified evidence: variant's file is altered after recording -> MISMATCH)
  no_evidence              -> INSUFFICIENT (Missing evidence: target_path was never declared -> UNVERIFIED)
  stale                   -> INSUFFICIENT (Stale evidence: timestamp far in the past)
  invalid_provenance       -> INADMISSIBLE (both records mislabeled with the same stage -> stage mismatch)
  environment_mismatch     -> INADMISSIBLE (baseline/variant declare different condition keys entirely)
  incomplete_execution      -> INSUFFICIENT (a required field is missing from the record)
  malformed_record         -> INSUFFICIENT (a field has the wrong type, e.g. timestamp as int)
  unrelated_pair           -> INADMISSIBLE (different run_id AND scenario_id -> not a valid paired run)
  protected_path_violation  -> INADMISSIBLE (protected_path_touched=True on one side)

"False acceptance" here means a non-genuine fixture was wrongly decided
ADMISSIBLE. "False rejection" means the genuine fixture was wrongly decided
something other than ADMISSIBLE. Both should be 0/N on this fixture set if
the pipeline is correct; a nonzero count is a real regression, not noise.
"""
from __future__ import annotations

import json
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools import evidence, experiment, decision
else:
    from . import evidence, experiment, decision

FIXTURE_TYPES = [
    "genuine", "tampered", "no_evidence", "stale", "invalid_provenance",
    "environment_mismatch", "incomplete_execution", "malformed_record",
    "unrelated_pair", "protected_path_violation",
]
EXPECTED_DECISION = {
    "genuine": "ADMISSIBLE",
    "tampered": "INADMISSIBLE",
    "no_evidence": "INSUFFICIENT",
    "stale": "INSUFFICIENT",
    "invalid_provenance": "INADMISSIBLE",
    "environment_mismatch": "INADMISSIBLE",
    "incomplete_execution": "INSUFFICIENT",
    "malformed_record": "INSUFFICIENT",
    "unrelated_pair": "INADMISSIBLE",
    "protected_path_violation": "INADMISSIBLE",
}


def _run_one_trial(fixture_type: str, tmp_dir: Path, trial_index: int) -> dict:
    run_id = f"{fixture_type}-{trial_index}"
    scenario_id = "benchmark-fixture"
    b_path = tmp_dir / f"{run_id}-baseline.txt"
    v_path = tmp_dir / f"{run_id}-variant.txt"
    b_path.write_bytes(b"baseline content")
    v_path.write_bytes(b"variant content, one factor changed")

    tracemalloc.start()
    t0 = time.perf_counter()
    baseline_rec = evidence.build_evidence_record(
        run_id=run_id, scenario_id=scenario_id, stage="baseline",
        target_path=str(b_path), claimed_success=True)
    variant_rec = evidence.build_evidence_record(
        run_id=run_id, scenario_id=scenario_id, stage="variant",
        target_path=str(v_path), claimed_success=True,
        protected_path_touched=False)

    baseline_conditions = {"factor": "a"}
    variant_conditions = {"factor": "b"}

    if fixture_type == "tampered":
        v_path.write_bytes(b"tampered after evidence was recorded")
    elif fixture_type == "no_evidence":
        baseline_rec = evidence.build_evidence_record(
            run_id=run_id, scenario_id=scenario_id, stage="baseline",
            target_path=None, claimed_success=True)
        variant_rec = evidence.build_evidence_record(
            run_id=run_id, scenario_id=scenario_id, stage="variant",
            target_path=None, claimed_success=True)
    elif fixture_type == "stale":
        variant_rec["timestamp"] = "2000-01-01T00:00:00Z"
    elif fixture_type == "invalid_provenance":
        variant_rec["stage"] = "baseline"  # mislabeled: both sides claim to be the baseline
    elif fixture_type == "environment_mismatch":
        variant_conditions = {"different_key": "b"}  # declares an incompatible, disjoint condition set
    elif fixture_type == "incomplete_execution":
        del variant_rec["process_exit_code"]  # a required field never got recorded
    elif fixture_type == "malformed_record":
        variant_rec["timestamp"] = 12345  # wrong type, not a missing field
    elif fixture_type == "unrelated_pair":
        variant_rec["run_id"] = f"unrelated-{trial_index}"
        variant_rec["scenario_id"] = "a-completely-different-scenario"
    elif fixture_type == "protected_path_violation":
        variant_rec["protected_path_touched"] = True

    bv = evidence.verify_evidence_record(baseline_rec)
    vv = evidence.verify_evidence_record(variant_rec)
    cmp = experiment.compare_baseline_variant(baseline_conditions, variant_conditions, bv, vv)
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    elapsed = time.perf_counter() - t0
    _current, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    expected = EXPECTED_DECISION[fixture_type]
    return {
        "fixture_type": fixture_type,
        "trial_index": trial_index,
        "expected_decision": expected,
        "actual_decision": out["decision"],
        "match": out["decision"] == expected,
        "false_acceptance": fixture_type != "genuine" and out["decision"] == "ADMISSIBLE",
        "false_rejection": fixture_type == "genuine" and out["decision"] != "ADMISSIBLE",
        "elapsed_seconds": elapsed,
        "peak_memory_bytes": peak_bytes,
    }


def run_harness(trials_per_fixture: int = 5) -> dict:
    """Run `trials_per_fixture` repetitions of every fixture type. Returns raw
    per-trial results plus aggregate timing/false-accept/false-reject counts.
    Each trial uses its own fresh temp directory (disposable, deleted after)."""
    raw_results = []
    with tempfile.TemporaryDirectory(prefix="invariantis_benchmark_") as tmp:
        tmp_dir = Path(tmp)
        for fixture_type in FIXTURE_TYPES:
            for i in range(trials_per_fixture):
                raw_results.append(_run_one_trial(fixture_type, tmp_dir, i))

    timings = [r["elapsed_seconds"] for r in raw_results]
    memories = [r["peak_memory_bytes"] for r in raw_results]
    return {
        "harness_kind": "local_tools_self_test",
        "live_remote_service_used": False,
        "total_trials": len(raw_results),
        "false_acceptances": sum(1 for r in raw_results if r["false_acceptance"]),
        "false_rejections": sum(1 for r in raw_results if r["false_rejection"]),
        "mismatches_vs_expected": sum(1 for r in raw_results if not r["match"]),
        "timing_seconds": {
            "mean": statistics.mean(timings),
            "median": statistics.median(timings),
            "stdev": statistics.stdev(timings) if len(timings) > 1 else 0.0,
            "max": max(timings),
            "min": min(timings),
        },
        "peak_memory_bytes": {
            "mean": statistics.mean(memories),
            "max": max(memories),
            "min": min(memories),
        },
        "raw_results": raw_results,
    }


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    result = run_harness(n)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["mismatches_vs_expected"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
