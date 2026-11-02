"""Minimal CLI. `python -m engine run|replay|analyze`."""
import argparse
import json
import sys
from pathlib import Path

from .analysis import analyze
from .evidence import load_run, schema_info
from .manifest import ManifestError, load_manifest
from .replay import replay
from .suite import run_suite, suite_with_replay


def main(argv=None):
    ap = argparse.ArgumentParser(prog="engine", description="MIRAGE V0.2 (synthetic fixture only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="run the experiment suite")
    r.add_argument("manifest")
    r.add_argument("--out", help="output dir (must not exist); default evidence/<experiment_id>")
    r.add_argument("--with-replay", action="store_true",
                   help="also re-execute every run and write replay_check.json")
    p = sub.add_parser("replay", help="replay one recorded run")
    p.add_argument("manifest")
    p.add_argument("run_file")
    a = sub.add_parser("analyze", help="paired analysis of an existing evidence directory")
    a.add_argument("manifest")
    a.add_argument("evidence_dir")
    s = sub.add_parser("schema", help="show evidence schema versions")
    cp = sub.add_parser("cp003", help="run the Checkpoint 003 intervention experiment")
    cp.add_argument("protocol")
    cp.add_argument("--out", help="output dir (must not exist)")
    lk = sub.add_parser("lock-protocol", help="write the protocol hash lock file")
    lk.add_argument("protocol")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "schema":
            print(json.dumps(schema_info(), indent=2, sort_keys=True))
            return 0
        if args.cmd == "lock-protocol":
            from .protocol import load_protocol, lock_protocol
            p = load_protocol(args.protocol)
            h = lock_protocol(p, str(Path(args.protocol).with_suffix(".lock")))
            print(json.dumps({"locked_sha256": h}, indent=2, sort_keys=True))
            return 0
        if args.cmd == "cp003":
            from .cp003 import run_checkpoint003
            from .protocol import load_protocol
            p = load_protocol(args.protocol)
            out = args.out or str(Path(__file__).resolve().parent.parent / "evidence" /
                                   p["experiment_id"])
            rep = run_checkpoint003(p, args.protocol, out)
            print(json.dumps({"report": str(Path(out) / "report.json"),
                              "protocol_sha256": rep["protocol_sha256"],
                              "total_runs": rep["total_runs"],
                              "primary": rep["primary"]["criteria_checks"],
                              "held_out": rep["held_out"]["criteria_checks"],
                              "deviations": rep["deviations"]},
                             indent=2, sort_keys=True))
            return 0
        m = load_manifest(args.manifest)
        if args.cmd == "run":
            out = args.out or str(Path(__file__).resolve().parent.parent / "evidence" / m.experiment_id)
            report = suite_with_replay(m, out) if args.with_replay else run_suite(m, out)
            print(json.dumps({"report": str(Path(out) / "report.json"),
                              "conditions": report["conditions"],
                              "controls": report.get("controls"),
                              "paired_analysis": report.get("paired_analysis"),
                              "replay_check": report.get("replay_check")}, indent=2, sort_keys=True))
            return 0
        if args.cmd == "analyze":
            d = Path(args.evidence_dir)
            runs = [load_run(f) for f in sorted(d.glob("run-*.json"))]
            if not runs:
                raise ValueError(f"no run records found in {d}")
            print(json.dumps(analyze(runs, m.conditions), indent=2, sort_keys=True))
            return 0
        res = replay(m, load_run(args.run_file))
        print(json.dumps(res, indent=2, sort_keys=True))
        return 0 if res["reproduced"] else 2
    except (ManifestError, ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
