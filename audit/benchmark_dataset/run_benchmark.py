#!/usr/bin/env python3
"""Phase 3 benchmark runner: loads every case under cases/, runs three
methods against it (hash-only, structural-only, full INVARIANTIS), compares
each method's output to the case's independently-established ground truth
(from generate_dataset.py, never re-derived here), and reports per-method
metrics with repeated-trial timing.

Methods (Workstream 3 — "Baseline comparisons"):
  hash_only    - the minimal thing a verifier could do: recompute the
                 variant's hash and say ADMISSIBLE iff it matches the
                 recorded hash and the baseline's hash also matches. No
                 completeness, freshness, pairing, single-factor, or
                 protected-path checks at all.
  structural    - adds completeness/type checks (required fields present
                 and correctly typed) and freshness, but still no
                 pairing/single-factor/protected-path checks. A "does the
                 record look well-formed and current" checker.
  invariantis   - the full tools/ pipeline: verify_evidence_record +
                 compare_baseline_variant + decide, unmodified.

All three are asked to reduce their output to one of two buckets --
ADMISSIBLE or NOT_ADMISSIBLE -- since hash_only/structural have no concept
of INSUFFICIENT/BLOCKED/INCONCLUSIVE; this is the one place the comparison
is leveled to a common, equivalent responsibility (see BASELINE_COMPARISON.md:
"compare only methods with clearly defined and equivalent responsibilities").
The full pipeline's actual 5-way decision is also recorded separately.
"""
from __future__ import annotations

import hashlib
import json
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2] / "skill" / "invariantis"
sys.path.insert(0, str(SKILL_DIR))
from tools import evidence, experiment, decision  # noqa: E402

CASES_DIR = Path(__file__).resolve().parent / "cases"


def load_case(case_dir: Path) -> dict:
    return {
        "baseline_rec": json.loads((case_dir / "evidence_baseline.json").read_text()),
        "variant_rec": json.loads((case_dir / "evidence_variant.json").read_text()),
        "conditions": json.loads((case_dir / "conditions.json").read_text()),
        "ground_truth": json.loads((case_dir / "ground_truth.json").read_text()),
    }


def method_hash_only(case: dict) -> str:
    """Recompute each side's hash directly; ADMISSIBLE iff both match their
    recorded hash (or both declare no target at all). No other check."""
    def side_ok(rec: dict) -> bool:
        target = rec.get("target_path")
        recorded = rec.get("target_content_hash_after")
        if not target:
            return not recorded  # no claim, no contradiction
        try:
            actual = hashlib.sha256(Path(target).read_bytes()).hexdigest()
        except OSError:
            return False
        return actual == recorded
    try:
        ok = side_ok(case["baseline_rec"]) and side_ok(case["variant_rec"])
    except Exception:
        ok = False
    return "ADMISSIBLE" if ok else "NOT_ADMISSIBLE"


def method_structural(case: dict) -> str:
    """Hash check (as above) PLUS required-fields-present/typed and a fixed
    staleness window, via evidence.verify_evidence_record -- but ignores
    pairing, single-factor, and protected-path checks entirely."""
    bv = evidence.verify_evidence_record(case["baseline_rec"])
    vv = evidence.verify_evidence_record(case["variant_rec"])
    ok = (bv.get("evidence_integrity") == "VERIFIED" and vv.get("evidence_integrity") == "VERIFIED"
          and bv.get("complete") and vv.get("complete") and bv.get("fresh") and vv.get("fresh"))
    return "ADMISSIBLE" if ok else "NOT_ADMISSIBLE"


def method_invariantis(case: dict) -> tuple[str, str]:
    """The full tools/ pipeline, unmodified. Returns (collapsed, full)."""
    bv = evidence.verify_evidence_record(case["baseline_rec"])
    vv = evidence.verify_evidence_record(case["variant_rec"])
    cmp = experiment.compare_baseline_variant(
        case["conditions"]["baseline"], case["conditions"]["variant"], bv, vv)
    out = decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
    full = out["decision"]
    collapsed = "ADMISSIBLE" if full == "ADMISSIBLE" else "NOT_ADMISSIBLE"
    return collapsed, full


def expected_collapsed(ground_truth_decision: str) -> str:
    return "ADMISSIBLE" if ground_truth_decision == "ADMISSIBLE" else "NOT_ADMISSIBLE"


def run_all(repeat: int = 3) -> dict:
    case_dirs = sorted(p for p in CASES_DIR.glob("*/case_*") if p.is_dir())
    if not case_dirs:
        raise RuntimeError(f"No cases found under {CASES_DIR} -- run generate_dataset.py first")

    per_method = {"hash_only": [], "structural": [], "invariantis": []}
    full_decision_rows = []

    for case_dir in case_dirs:
        case = load_case(case_dir)
        expected = expected_collapsed(case["ground_truth"]["expected_decision"])
        category = case["ground_truth"]["category"]

        for trial in range(repeat):
            tracemalloc.start()
            t0 = time.perf_counter()
            h = method_hash_only(case)
            t_hash = time.perf_counter() - t0
            _, peak_hash = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            tracemalloc.start()
            t0 = time.perf_counter()
            s = method_structural(case)
            t_struct = time.perf_counter() - t0
            _, peak_struct = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            tracemalloc.start()
            t0 = time.perf_counter()
            inv_collapsed, inv_full = method_invariantis(case)
            t_inv = time.perf_counter() - t0
            _, peak_inv = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            for method, actual, elapsed, peak in (
                ("hash_only", h, t_hash, peak_hash),
                ("structural", s, t_struct, peak_struct),
                ("invariantis", inv_collapsed, t_inv, peak_inv),
            ):
                per_method[method].append({
                    "case": str(case_dir.relative_to(CASES_DIR)),
                    "category": category,
                    "trial": trial,
                    "expected": expected,
                    "actual": actual,
                    "correct": actual == expected,
                    "false_acceptance": expected == "NOT_ADMISSIBLE" and actual == "ADMISSIBLE",
                    "false_rejection": expected == "ADMISSIBLE" and actual == "NOT_ADMISSIBLE",
                    "elapsed_seconds": elapsed,
                    "peak_memory_bytes": peak,
                })

            if trial == 0:
                full_decision_rows.append({
                    "case": str(case_dir.relative_to(CASES_DIR)),
                    "category": category,
                    "expected_full_decision": case["ground_truth"]["expected_decision"],
                    "actual_full_decision": inv_full,
                    "full_decision_matches": inv_full == case["ground_truth"]["expected_decision"],
                })

    results = {}
    for method, rows in per_method.items():
        n = len(rows)
        correct = sum(1 for r in rows if r["correct"])
        fa = sum(1 for r in rows if r["false_acceptance"])
        fr = sum(1 for r in rows if r["false_rejection"])
        not_admissible_n = sum(1 for r in rows if r["expected"] == "NOT_ADMISSIBLE")
        admissible_n = sum(1 for r in rows if r["expected"] == "ADMISSIBLE")
        timings = [r["elapsed_seconds"] for r in rows]
        memories = [r["peak_memory_bytes"] for r in rows]
        # Precision/recall framed on the positive class "correctly flags a
        # problem", i.e. predicting NOT_ADMISSIBLE when that's expected.
        tp = sum(1 for r in rows if r["expected"] == "NOT_ADMISSIBLE" and r["actual"] == "NOT_ADMISSIBLE")
        fp = sum(1 for r in rows if r["expected"] == "ADMISSIBLE" and r["actual"] == "NOT_ADMISSIBLE")
        fn = fa  # expected NOT_ADMISSIBLE, predicted ADMISSIBLE
        precision = tp / (tp + fp) if (tp + fp) else None
        recall = tp / (tp + fn) if (tp + fn) else None
        results[method] = {
            "n_observations": n,
            "n_cases": n // repeat,
            "repeat": repeat,
            "accuracy": correct / n if n else None,
            "false_acceptance_rate": fa / not_admissible_n if not_admissible_n else None,
            "false_acceptance_count": fa,
            "false_rejection_rate": fr / admissible_n if admissible_n else None,
            "false_rejection_count": fr,
            "detection_rate": tp / not_admissible_n if not_admissible_n else None,
            "precision": precision,
            "recall": recall,
            "timing_seconds": {
                "mean": statistics.mean(timings), "median": statistics.median(timings),
                "stdev": statistics.stdev(timings) if len(timings) > 1 else 0.0,
                "max": max(timings), "min": min(timings),
            },
            "peak_memory_bytes": {
                "mean": statistics.mean(memories), "max": max(memories), "min": min(memories),
            },
        }

    return {
        "dataset_cases": len(case_dirs),
        "repeat_trials_per_case": repeat,
        "methods": results,
        "full_5way_decision_check": {
            "n_cases": len(full_decision_rows),
            "n_matching_expected": sum(1 for r in full_decision_rows if r["full_decision_matches"]),
            "mismatches": [r for r in full_decision_rows if not r["full_decision_matches"]],
        },
        "raw_full_decision_rows": full_decision_rows,
    }


def main() -> int:
    result = run_all(repeat=3)
    out_path = Path(__file__).resolve().parent / "benchmark_results.json"
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True))
    summary = {k: v for k, v in result.items() if k != "raw_full_decision_rows"}
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
