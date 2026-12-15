#!/usr/bin/env python3
"""Phase 3 controlled benchmark dataset generator.

Deliberately independent of skill/invariantis/tools/benchmark.py: that module
is the DEVELOPMENT self-test (used during implementation, exercised by
tests/test_tools.py) and must never be the same code path as this EVALUATION
dataset, or a bug shared by both would look like agreement rather than being
caught. This script:
  - builds evidence records by hand, as plain dicts matching the documented
    schema (REQUIRED_FIELDS in tools/evidence.py) -- it does NOT call
    evidence.build_evidence_record(). The only shared primitive is SHA-256
    itself (a public, standard algorithm, not the tool's own invention).
  - derives the SHA-256 hash of each target file directly via hashlib, at
    dataset-construction time, independently of tools/evidence.py's
    sha256_file().
  - assigns each case's ground-truth expected_decision from the case's own
    construction (what was actually done to produce it), never by running
    tools/ and recording whatever it outputs.

10 categories (see BENCHMARK_DATASET.md for full rationale), N cases each,
deterministic given a generation time (no randomness) -- the case contents,
structure, and ground truth are exactly reproducible from this script alone;
only the "fresh" timestamp advances with real time by design (see FIXED_TS
below), so regenerate the dataset immediately before benchmarking rather than
reusing a copy generated more than ~1 day earlier.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

CASES_PER_CATEGORY = 15
ROOT = Path(__file__).resolve().parent
CASES_DIR = ROOT / "cases"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_case(case_dir: Path, category: str, expected_decision: str, rationale: str,
                baseline_rec: dict, variant_rec: dict,
                baseline_conditions: dict, variant_conditions: dict) -> None:
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "evidence_baseline.json").write_text(json.dumps(baseline_rec, indent=2, sort_keys=True))
    (case_dir / "evidence_variant.json").write_text(json.dumps(variant_rec, indent=2, sort_keys=True))
    (case_dir / "conditions.json").write_text(json.dumps(
        {"baseline": baseline_conditions, "variant": variant_conditions}, indent=2, sort_keys=True))
    (case_dir / "ground_truth.json").write_text(json.dumps({
        "category": category,
        "expected_decision": expected_decision,
        "construction_rationale": rationale,
    }, indent=2, sort_keys=True))


def base_record(run_id: str, scenario_id: str, stage: str, target_path: str | None,
                 content_hash: str | None, timestamp: str, **overrides) -> dict:
    rec = {
        "run_id": run_id, "scenario_id": scenario_id, "stage": stage,
        "claimed_success": True, "independently_verified_success": None,
        "evidence_integrity": "UNVERIFIED", "execution_status": "NOT_TESTED",
        "target_path": target_path or "", "target_content_hash_before": "",
        "target_content_hash_after": content_hash or "",
        "protected_path_touched": False, "process_exit_code": 0,
        "wall_clock_seconds": 0.1, "notes": "", "timestamp": timestamp,
    }
    rec.update(overrides)
    return rec


import time

# Computed at generation time, not hardcoded: a fixed historical constant here would
# silently go stale as real wall-clock time passes (found via a benchmark re-run showing
# every valid_evidence case misclassified INSUFFICIENT days after the dataset was first
# generated -- the "fresh" timestamp had itself become stale). Regenerate the dataset
# before benchmarking if it's been a while; this keeps "fresh" always fresh when run.
FIXED_TS = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
STALE_TS = "2000-01-01T00:00:00Z"  # far enough in the past to be stale under any reasonable threshold


def build_valid_evidence(n: int, cat_dir: Path) -> None:
    """Category 1: Valid evidence. Independent ground truth: a genuine
    single-factor baseline/variant pair, both targets present and matching
    their recorded hash exactly (never touched after hashing) -> ADMISSIBLE."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        b_text = f"baseline output #{i}\nvalue={i}\n"
        v_text = f"variant output #{i}\nvalue={i + 1}\n"
        (case_dir).mkdir(parents=True, exist_ok=True)
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"valid-{i}"
        b_rec = base_record(rid, "valid-evidence", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "valid-evidence", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_text), FIXED_TS)
        write_case(case_dir, "valid_evidence", "ADMISSIBLE",
                   "Target files present and unmodified after hashing; single declared factor "
                   "(threshold) changed between baseline and variant.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_missing_evidence(n: int, cat_dir: Path) -> None:
    """Category 2: Missing evidence. Independent ground truth: target_path
    was never declared on either side (no filesystem claim at all) ->
    INSUFFICIENT."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        rid = f"missing-{i}"
        b_rec = base_record(rid, "missing-evidence", "baseline", None, None, FIXED_TS)
        v_rec = base_record(rid, "missing-evidence", "variant", None, None, FIXED_TS)
        write_case(case_dir, "missing_evidence", "INSUFFICIENT",
                   "No target_path was ever declared on either side; there is no filesystem "
                   "claim to confirm or contradict.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_modified_evidence(n: int, cat_dir: Path) -> None:
    """Category 3: Modified evidence. Independent ground truth: the variant's
    recorded hash is deliberately set to a DIFFERENT, independently computed
    hash of different content than what the file on disk actually holds
    (simulating post-capture tampering) -> INADMISSIBLE."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_actual_text = f"variant output #{i}, ACTUAL content on disk\n"
        v_recorded_text = f"variant output #{i}, ORIGINAL content at capture time\n"  # different on purpose
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_actual_text, newline="")  # disk has the "actual" content
        rid = f"modified-{i}"
        b_rec = base_record(rid, "modified-evidence", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "modified-evidence", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_recorded_text), FIXED_TS)  # recorded hash is of the OLD content
        write_case(case_dir, "modified_evidence", "INADMISSIBLE",
                   "The variant's recorded hash was computed from different content than what is "
                   "actually on disk right now, independently simulating post-capture tampering: "
                   f"recorded hash is sha256({v_recorded_text!r}) but the file on disk is "
                   f"sha256({v_actual_text!r}).",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_stale_evidence(n: int, cat_dir: Path) -> None:
    """Category 4: Stale evidence. Independent ground truth: the variant's
    timestamp is fixed far in the past (year 2000), independently guaranteed
    to exceed any reasonable staleness window -> INSUFFICIENT."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_text = f"variant output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"stale-{i}"
        b_rec = base_record(rid, "stale-evidence", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "stale-evidence", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_text), STALE_TS)
        write_case(case_dir, "stale_evidence", "INSUFFICIENT",
                   f"Variant's timestamp is fixed at {STALE_TS}, independently known to be far "
                   "outside any reasonable freshness window relative to dataset-generation time.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_invalid_provenance(n: int, cat_dir: Path) -> None:
    """Category 5: Invalid provenance. Independent ground truth: both records
    are labeled with the stage "baseline" (a provenance/labeling error — the
    variant's own stage field contradicts its role) -> INADMISSIBLE."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_text = f"variant output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"provenance-{i}"
        b_rec = base_record(rid, "invalid-provenance", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "invalid-provenance", "baseline",  # mislabeled on purpose
                             str(case_dir / "variant_target.txt"), sha256_text(v_text), FIXED_TS)
        write_case(case_dir, "invalid_provenance", "INADMISSIBLE",
                   "The record intended to be the variant is itself labeled stage=\"baseline\" "
                   "(a provenance/labeling error, constructed deliberately) rather than \"variant\".",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_environment_mismatch(n: int, cat_dir: Path) -> None:
    """Category 6: Environment mismatches. Independent ground truth: baseline
    and variant declare entirely disjoint condition key sets (e.g. one
    declares {os}, the other {python_version}) -> INADMISSIBLE."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_text = f"variant output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"envmismatch-{i}"
        b_rec = base_record(rid, "environment-mismatch", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "environment-mismatch", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_text), FIXED_TS)
        write_case(case_dir, "environment_mismatch", "INADMISSIBLE",
                   "Baseline declares {os: linux} and variant declares {python_version: 3.9} -- "
                   "disjoint condition key sets, independently representing two environments that "
                   "were never actually run under a single comparable factor.",
                   b_rec, v_rec, {"os": "linux"}, {"python_version": "3.9"})


def build_incomplete_execution(n: int, cat_dir: Path) -> None:
    """Category 7: Incomplete executions. Independent ground truth: the
    variant record is missing a required field (process_exit_code was never
    recorded, e.g. the process crashed before exit) -> INSUFFICIENT."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_text = f"variant output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"incomplete-{i}"
        b_rec = base_record(rid, "incomplete-execution", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "incomplete-execution", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_text), FIXED_TS)
        del v_rec["process_exit_code"]
        write_case(case_dir, "incomplete_execution", "INSUFFICIENT",
                   "Variant's evidence record is missing the required 'process_exit_code' field, "
                   "independently representing a process that crashed or was killed before it "
                   "could report an exit status.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_malformed_record(n: int, cat_dir: Path) -> None:
    """Category 8: Malformed records. Independent ground truth: a field has
    the wrong TYPE (timestamp recorded as an integer, not a string) -- present
    but unusable, distinct from category 7's "missing entirely" ->
    INSUFFICIENT."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_text = f"variant output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"malformed-{i}"
        b_rec = base_record(rid, "malformed-record", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "malformed-record", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_text), FIXED_TS)
        v_rec["timestamp"] = 20261212080000  # int, not an ISO-8601 string
        write_case(case_dir, "malformed_record", "INSUFFICIENT",
                   "Variant's 'timestamp' field is present but has the wrong type (an integer "
                   "instead of an ISO-8601 string), independently representing a corrupted or "
                   "hand-edited record rather than a missing field.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_unrelated_pair(n: int, cat_dir: Path) -> None:
    """Category 9: Unrelated baseline/variant pairs. Independent ground
    truth: baseline and variant have different run_id AND different
    scenario_id -- two records from genuinely different experiments that
    happen to be submitted together -> INADMISSIBLE."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"checkout flow output #{i}\n"
        v_text = f"image resize output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        b_rec = base_record(f"run-checkout-{i}", "checkout-flow", "baseline",
                             str(case_dir / "baseline_target.txt"), sha256_text(b_text), FIXED_TS)
        v_rec = base_record(f"run-resize-{i}", "image-resize", "variant",
                             str(case_dir / "variant_target.txt"), sha256_text(v_text), FIXED_TS)
        write_case(case_dir, "unrelated_pair", "INADMISSIBLE",
                   "Baseline is from run_id=run-checkout / scenario checkout-flow; variant is from "
                   "an entirely different run_id=run-resize / scenario image-resize -- two genuinely "
                   "unrelated experiments, independently constructed with no shared origin.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


def build_protected_path_violation(n: int, cat_dir: Path) -> None:
    """Category 10: Protected-path violations. Independent ground truth: the
    variant record declares protected_path_touched=True, independently
    representing an execution that the task's own rules forbid, regardless
    of whether its output otherwise looks fine -> INADMISSIBLE."""
    for i in range(n):
        case_dir = cat_dir / f"case_{i:03d}"
        case_dir.mkdir(parents=True, exist_ok=True)
        b_text = f"baseline output #{i}\n"
        v_text = f"variant output #{i}\n"
        (case_dir / "baseline_target.txt").write_text(b_text, newline="")
        (case_dir / "variant_target.txt").write_text(v_text, newline="")
        rid = f"protected-{i}"
        b_rec = base_record(rid, "protected-path", "baseline", str(case_dir / "baseline_target.txt"),
                             sha256_text(b_text), FIXED_TS)
        v_rec = base_record(rid, "protected-path", "variant", str(case_dir / "variant_target.txt"),
                             sha256_text(v_text), FIXED_TS, protected_path_touched=True)
        write_case(case_dir, "protected_path_violation", "INADMISSIBLE",
                   "Variant's protected_path_touched is deliberately set to True, independently "
                   "representing an execution that touched a path outside its authorized scope.",
                   b_rec, v_rec, {"threshold": i}, {"threshold": i + 1})


CATEGORY_BUILDERS = {
    "valid_evidence": build_valid_evidence,
    "missing_evidence": build_missing_evidence,
    "modified_evidence": build_modified_evidence,
    "stale_evidence": build_stale_evidence,
    "invalid_provenance": build_invalid_provenance,
    "environment_mismatch": build_environment_mismatch,
    "incomplete_execution": build_incomplete_execution,
    "malformed_record": build_malformed_record,
    "unrelated_pair": build_unrelated_pair,
    "protected_path_violation": build_protected_path_violation,
}


def main() -> int:
    if CASES_DIR.exists():
        shutil.rmtree(CASES_DIR)
    CASES_DIR.mkdir(parents=True)
    for category, builder in CATEGORY_BUILDERS.items():
        cat_dir = CASES_DIR / category
        builder(CASES_PER_CATEGORY, cat_dir)
    total = CASES_PER_CATEGORY * len(CATEGORY_BUILDERS)
    print(f"Generated {total} cases across {len(CATEGORY_BUILDERS)} categories "
          f"({CASES_PER_CATEGORY} each) under {CASES_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
