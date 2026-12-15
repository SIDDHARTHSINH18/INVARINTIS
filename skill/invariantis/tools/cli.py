#!/usr/bin/env python3
"""Command-line entry point for skill/invariantis/tools/.

Lets a compatible AI agent invoke this module via its own terminal-execution
capability instead of hand-rolling hashing/comparison/classification logic.
Standard library only, Python 3.7+ (every `X | Y` type hint here is behind
`from __future__ import annotations`, so it's annotation-only and never
evaluated at runtime on an older interpreter). Every subcommand prints one
JSON object to stdout and exits 0 on success. A usage or input error prints
a message to stderr and exits 2 — never an unhandled traceback and never a
silent wrong answer (both were real bugs found and fixed in Phase 2: see
audit/PHASE2_IMPLEMENTATION_REPORT.md).

Run from inside the skill's own directory (works both in this repo, at
skill/invariantis/, and once installed at e.g. ~/.claude/skills/invariantis/):

  python -m tools.cli build-evidence --run-id R1 --scenario-id missing-file \\
      --stage baseline --target-path /tmp/out.txt --claimed-success true
  python -m tools.cli verify-evidence --record path/to/record.json
  python -m tools.cli compare --baseline-record b.json --variant-record v.json \\
      --baseline-conditions '{"timeout_seconds": 30}' \\
      --variant-conditions '{"timeout_seconds": 1}'
  python -m tools.cli decide --baseline-record b.json --variant-record v.json \\
      --baseline-conditions '{...}' --variant-conditions '{...}' [--blocker "..."]

Run `python -m tools.cli <subcommand> --help` for that subcommand's exact
arguments.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools import evidence, experiment, decision, benchmark
else:
    from . import evidence, experiment, decision, benchmark


def _usage_error(msg: str) -> None:
    """Print to stderr and exit 2 — the module's documented usage-error exit
    code. (Previously `SystemExit(str)` silently produced exit code 1
    instead; found by the independent integration tester and fixed.)"""
    print(f"error: {msg}", file=sys.stderr)
    raise SystemExit(2)


def _load(path: str) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        _usage_error(f"no such file: {path}")
    except json.JSONDecodeError as e:
        _usage_error(f"{path} is not valid JSON: {e}")
    except IsADirectoryError:
        _usage_error(f"{path} is a directory, not a file")


def _load_conditions(raw: str, flag_name: str) -> dict:
    """Parse one --*-conditions flag's JSON and require it to be an object.
    Naming the flag in the error (Phase 2 finding: a bare JSON parse error
    didn't say which of the two --*-conditions flags was malformed) and
    rejecting a syntactically-valid-but-wrong-shaped value (an array,
    number, string or null instead of an object — previously raised an
    unhandled TypeError deep inside experiment.py; Phase 2 security finding)."""
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as e:
        _usage_error(f"{flag_name} is not valid JSON: {e}")
    if not isinstance(value, dict):
        _usage_error(f"{flag_name} must be a JSON object (e.g. {{\"factor\": \"value\"}}), "
                     f"got {type(value).__name__}")
    return value


def _bool(s: str | None) -> bool | None:
    if s is None:
        return None
    if s.lower() in ("true", "1", "yes"):
        return True
    if s.lower() in ("false", "0", "no"):
        return False
    _usage_error(f"expected true/false, got {s!r}")


def cmd_build_evidence(args: argparse.Namespace) -> dict:
    if args.target_path and not Path(args.target_path).exists():
        print(f"warning: --target-path {args.target_path!r} does not exist right now; "
              "recording its absence as evidence (hash_after left empty) rather than "
              "erroring. If this was a typo, the record below will misleadingly look "
              "like a legitimate 'expected artifact never appeared' case.",
              file=sys.stderr)
    return evidence.build_evidence_record(
        run_id=args.run_id, scenario_id=args.scenario_id, stage=args.stage,
        target_path=args.target_path, claimed_success=_bool(args.claimed_success),
        hash_before=args.hash_before, process_exit_code=args.process_exit_code,
        wall_clock_seconds=args.wall_clock_seconds,
        protected_path_touched=_bool(args.protected_path_touched), notes=args.notes or "",
    )


def cmd_verify_evidence(args: argparse.Namespace) -> dict:
    return evidence.verify_evidence_record(_load(args.record), stale_after_seconds=args.stale_after_seconds)


def cmd_compare(args: argparse.Namespace) -> dict:
    baseline_verified = evidence.verify_evidence_record(_load(args.baseline_record),
                                                          stale_after_seconds=args.stale_after_seconds)
    variant_verified = evidence.verify_evidence_record(_load(args.variant_record),
                                                         stale_after_seconds=args.stale_after_seconds)
    return experiment.compare_baseline_variant(
        _load_conditions(args.baseline_conditions, "--baseline-conditions"),
        _load_conditions(args.variant_conditions, "--variant-conditions"),
        baseline_verified, variant_verified,
    )


def cmd_decide(args: argparse.Namespace) -> dict:
    baseline_verified = evidence.verify_evidence_record(_load(args.baseline_record),
                                                          stale_after_seconds=args.stale_after_seconds)
    variant_verified = evidence.verify_evidence_record(_load(args.variant_record),
                                                         stale_after_seconds=args.stale_after_seconds)
    comparison = experiment.compare_baseline_variant(
        _load_conditions(args.baseline_conditions, "--baseline-conditions"),
        _load_conditions(args.variant_conditions, "--variant-conditions"),
        baseline_verified, variant_verified,
    )
    return decision.decide(baseline_verified=baseline_verified, variant_verified=variant_verified,
                            comparison=comparison, blocker=args.blocker)


def _add_stale_arg(sp: argparse.ArgumentParser) -> None:
    sp.add_argument("--stale-after-seconds", type=int, default=evidence.STALE_AFTER_SECONDS_DEFAULT,
                     help="Max age in seconds before evidence is considered stale "
                          f"(default: {evidence.STALE_AFTER_SECONDS_DEFAULT}, i.e. 1 day).")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="tools.cli", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="command", required=True)

    be = sub.add_parser("build-evidence",
                         help="Hash a real file right now and build one evidence record for it.")
    be.add_argument("--run-id", required=True, help="Identifier shared by the baseline and variant of one run.")
    be.add_argument("--scenario-id", required=True, help="Which scenario/check this run belongs to.")
    be.add_argument("--stage", required=True, choices=["baseline", "variant"],
                     help="Whether this record is the baseline or the variant side of the run.")
    be.add_argument("--target-path",
                     help="File to hash as evidence. Omit if this stage makes no filesystem claim.")
    be.add_argument("--claimed-success", help="true/false/yes/no: what the task under test claimed, if anything.")
    be.add_argument("--hash-before", help="SHA-256 of the target before execution, if you captured one.")
    be.add_argument("--process-exit-code", type=int, help="Exit code of the command that produced target-path.")
    be.add_argument("--wall-clock-seconds", type=float, help="How long that command took to run.")
    be.add_argument("--protected-path-touched",
                     help="true/false: did execution touch a path it should never touch?")
    be.add_argument("--notes", help="Free-text note to carry alongside this record.")
    be.set_defaults(func=cmd_build_evidence)

    ve = sub.add_parser("verify-evidence",
                         help="Re-check one evidence record against the live filesystem right now.")
    ve.add_argument("--record", required=True, help="Path to a JSON evidence record (e.g. from build-evidence).")
    _add_stale_arg(ve)
    ve.set_defaults(func=cmd_verify_evidence)

    cp = sub.add_parser("compare",
                         help="Compare a verified baseline/variant pair under declared conditions.")
    cp.add_argument("--baseline-record", required=True, help="Path to the baseline's JSON evidence record.")
    cp.add_argument("--variant-record", required=True, help="Path to the variant's JSON evidence record.")
    cp.add_argument("--baseline-conditions", required=True,
                     help='JSON object of declared conditions for the baseline, e.g. \'{"timeout_seconds": 30}\'.')
    cp.add_argument("--variant-conditions", required=True,
                     help='JSON object of declared conditions for the variant, e.g. \'{"timeout_seconds": 1}\'.')
    _add_stale_arg(cp)
    cp.set_defaults(func=cmd_compare)

    dc = sub.add_parser("decide",
                         help="Classify a baseline/variant pair's evidence as ADMISSIBLE/INADMISSIBLE/"
                              "INSUFFICIENT/BLOCKED/INCONCLUSIVE.")
    dc.add_argument("--baseline-record", required=True, help="Path to the baseline's JSON evidence record.")
    dc.add_argument("--variant-record", required=True, help="Path to the variant's JSON evidence record.")
    dc.add_argument("--baseline-conditions", required=True,
                     help='JSON object of declared conditions for the baseline, e.g. \'{"timeout_seconds": 30}\'.')
    dc.add_argument("--variant-conditions", required=True,
                     help='JSON object of declared conditions for the variant, e.g. \'{"timeout_seconds": 1}\'.')
    dc.add_argument("--blocker", help="If set, forces BLOCKED with this message instead of evaluating evidence.")
    _add_stale_arg(dc)
    dc.set_defaults(func=cmd_decide)

    bh = sub.add_parser("benchmark-harness-selftest",
                         help="Run the local benchmark harness as a correctness self-test. "
                              "Never a live remote-service benchmark and never a published result.")
    bh.add_argument("--trials-per-fixture", type=int, default=5,
                     help="Repetitions of each of the 5 built-in fixture types (default: 5).")
    bh.set_defaults(func=lambda a: benchmark.run_harness(a.trials_per_fixture))

    args = p.parse_args(argv)
    try:
        result = args.func(args)
    except (ValueError, TypeError, OSError) as e:
        # Broadened from ValueError-only after the Phase 2 security audit found
        # a directory target_path (OSError/PermissionError) and a malformed
        # evidence record passed through decide() (TypeError) both leaked an
        # unhandled Python traceback instead of this documented clean exit.
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
