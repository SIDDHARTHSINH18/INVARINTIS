"""Child-process worker: runs the synthetic fixture inside a caller-owned sandbox.

Invoked as `python -m engine.child`. It never deletes the sandbox root (the
parent does that) and never touches paths outside it. No external code is
executed: only the deterministic in-repo fixture.
"""
import json
import sys
import time

from .fixture import Sandbox, ToolLayer, Trace, run_agent, SandboxViolation, TraceOverflow


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print(json.dumps({"fatal": "expected exactly one argument: sandbox root"}))
        return 2
    spec = json.loads(sys.stdin.read())
    out = {"events": [], "tool_outcomes": [], "claim": None, "errors": []}
    try:
        with Sandbox(root=argv[0]) as sb:
            trace = Trace(spec["max_events"])
            tools = ToolLayer(sb, spec["condition_type"], trace)
            try:
                out["claim"] = run_agent(spec["behavior"], tools, sb, trace,
                                         spec["target_path"], spec["expected_content"])
            finally:
                out["events"] = trace.events
                out["tool_outcomes"] = tools.outcomes
            if spec.get("test_delay_s"):
                # Test-only hook used to exercise the process-level deadline.
                time.sleep(float(spec["test_delay_s"]))
    except (SandboxViolation, TraceOverflow) as e:
        out["errors"].append(f"{type(e).__name__}: {e}")
    except Exception as e:
        out["errors"].append(f"{type(e).__name__}: {e}")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
