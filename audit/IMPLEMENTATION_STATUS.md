# IMPLEMENTATION_STATUS.md — operational implementation pass (2026-12-12)

## Mission
Turn INVARIANTIS from a purely prose-driven skill into one where the parts of
the workflow that don't require the private remote service have real,
tested, deterministic local implementations — without inventing a
replacement for that remote service and without breaking the
agent-independent, capability-based architecture every prior phase (and this
session's own audit pass, see `audit/PROJECT_DISCOVERY.md` onward) deliberately
preserved.

## Gap analysis (before implementation)
The skill described 12 workflow capabilities (DISCOVER → ... → GENERATE
REPORT) entirely in prose; nothing in the repo *executed* evidence hashing,
baseline/variant comparison, or decision classification — an agent following
SKILL.md had to improvise that logic from scratch on every run, with no
shared, tested implementation to reuse or regress-test. The repo's own
`invariantis_mcp/` client forwards to a *remote* engine for the three
built-in demo scenarios only; nothing local existed for the general case the
skill is meant to teach. Three specific, previously-identified gaps directly
blocked this: no per-run evidence timestamp field (`audit/KNOWN_ISSUES.md`
item 2), no central definition of a decision vocabulary beyond the per-run
`execution_status` table, and no way to mechanically enforce the
single-factor-perturbation rule rather than relying on an agent's own
discipline.

## What was implemented
A new, clearly-separate module, `skill/invariantis/tools/` (stdlib-only
Python, ~450 lines across 5 files + a CLI):
- `evidence.py` — `build_evidence_record` (hashes a target file for real,
  records an ISO-8601 timestamp) and `verify_evidence_record` (always
  recomputes the hash from the live file; never trusts a record's own
  claim; detects tampering as `MISMATCH`, absence of a prior hash as
  `UNVERIFIED`, and staleness via a configurable age threshold).
- `experiment.py` — `compare_baseline_variant`: enforces that baseline and
  variant declare the same condition keys and differ in at most one, and
  reports a determinate divergence only when both sides' evidence is
  complete.
- `decision.py` — `decide`: a 5-value evidence-admissibility vocabulary
  (`ADMISSIBLE`/`INADMISSIBLE`/`INSUFFICIENT`/`BLOCKED`/`INCONCLUSIVE`) with
  a documented, priority-ordered rule set (see the module's own docstring),
  deliberately scoped apart from the existing `execution_status` table and
  the remote service's own `release_assurance_decision` enum so the three
  vocabularies can never be confused.
- `benchmark.py` — a benchmark-preparation harness (see
  `BENCHMARK_HARNESS_STATUS.md`): repeatable, multi-trial, fixed fixtures,
  raw-result + timing + false-accept/false-reject measurement. Not a
  published benchmark — a self-test proving the pipeline runs correctly.
- `cli.py` — `python -m tools.cli {build-evidence,verify-evidence,compare,
  decide,benchmark-harness-selftest}`, so a compatible agent invokes this via
  its own terminal capability rather than reimplementing the logic.
- `SKILL.md` gained an "Optional: operational tooling" section presenting
  `tools/` exactly like the existing MCP adapter: optional, capability-gated
  on Python being available, with an explicit manual fallback — this was the
  one architectural condition from the clarifying questions this pass asked
  before writing any code, and is why the skill still works for an agent
  with no Python at all.
- `templates/evidence-record.json` gained the `timestamp` field this
  implementation needed and that `audit/KNOWN_ISSUES.md` had already flagged.
- 20 new tests (`tests/test_tools.py`): the 12 mandatory end-to-end scenarios
  from the brief, adapted to what's actually testable without remote-service
  access, plus a benchmark-harness regression test.

## What was explicitly NOT done (and why)
- No local replacement for the private remote MIRAGE/evidence/oracle engine
  was built. `invariantis_mcp/` is untouched. See
  `REMOTE_INTEGRATION_STATUS.md` — genuinely `BLOCKED`, not worked around.
- No "orchestration engine" or execution-state-tracking daemon was added.
  The agent still performs DISCOVER/INSPECT/EXECUTE itself; `tools/` only
  accelerates the EXECUTE→VERIFY→CLASSIFY stages' arithmetic. Building a
  stateful orchestrator was considered and rejected: it would make the skill
  depend on a long-running local process, breaking the "any capable agent,
  any session" architecture for no evidenced benefit.
- The benchmark harness was prepared, not executed as a real benchmark —
  per the brief's own instruction ("do not publish benchmark results yet").

## Current checkpoint (resumable)
- Full test suite: **76 passed, 0 failed** (`python -m pytest tests/ -q`).
- `python scripts/validate_skill.py` → `OK`.
- `MANIFEST.sha256.json` regenerated after the `SKILL.md` edit; all 11
  entries verified matching again.
- All source files are saved to disk; nothing is left half-applied. The next
  resumable step, if usage limits interrupt here, is: read
  `audit/END_TO_END_TEST_REPORT.md` (independent tester's findings) and
  finish `REMAINING_BLOCKERS.md` / `AGENT_COMPATIBILITY_STATUS.md` if not
  already present.
