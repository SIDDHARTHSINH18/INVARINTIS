"""Local, stdlib-only operational tooling for the INVARIANTIS skill.

This package does NOT replace the private remote MIRAGE/evidence/oracle engine
(out of scope, see CLAUDE.md) and never contacts it. It gives a compatible AI
agent a small set of deterministic, independently-testable primitives for the
parts of the INVARIANTIS workflow that don't require that remote service:
capturing and re-verifying evidence (hash, provenance, freshness,
completeness), comparing a baseline/variant pair under a declared
single-factor change, and classifying the resulting evidence into one of 5
admissibility decisions. The agent still performs DISCOVER/INSPECT/EXECUTE
itself with its own filesystem/terminal access and still follows
skill/invariantis/SKILL.md for everything else — this module exists only so
the agent doesn't re-derive hashing/comparison/classification logic from
scratch on every run. See SKILL.md's "Operational tooling" section for when
to use it (optional, capability-gated on Python being available).
"""
from .evidence import build_evidence_record, verify_evidence_record
from .experiment import compare_baseline_variant
from .decision import decide, DECISIONS
from .benchmark import run_harness

__all__ = [
    "build_evidence_record", "verify_evidence_record",
    "compare_baseline_variant", "decide", "DECISIONS", "run_harness",
]
