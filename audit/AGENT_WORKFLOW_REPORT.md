# AGENT_WORKFLOW_REPORT.md — Phase 2

Source: Agent 4 (Agent Workflow/CLI audit), a `general-purpose` subagent dispatched to use
`skill/invariantis/` exactly as an unfamiliar compatible agent would, from a temp directory
outside the repo. Full agent output: `audit/phase2_findings_agent_workflow_cli.md`.

## Headline result: YES, an agent can complete the full workflow end-to-end from
documentation alone

The agent verified live that skill-discovery frontmatter is accurate and would trigger
correctly; that `python -m tools.cli --help` works exactly as `SKILL.md` describes; ran
`--help` for all 5 subcommands; and completed a full baseline→variant→decide cycle using
only `SKILL.md` + `--help` + the CLI's own error messages — **without needing to read
`cli.py`/`decision.py`/`evidence.py` source** to get a correct result.

## Gaps found and fixed

1. **No `help=` strings on any CLI argument.** `--help` alone (without `SKILL.md`'s worked
   examples) was not self-sufficient — especially for `--claimed-success`/
   `--protected-path-touched` (string "true"/"false", not boolean flags) and
   `--baseline-conditions`/`--variant-conditions` (must be JSON object strings, no shape
   hint).
   **Fix**: every `argparse` argument across all 5 subcommands in `cli.py` now has a
   `help=` string stating its type/format and, where relevant, an example.

2. **`build-evidence --target-path <nonexistent file>` silently exited 0** and produced a
   normal-looking record (empty hash, `UNVERIFIED`) instead of signaling anything — the one
   case in the whole CLI that could mislead (e.g. a typo'd path) rather than clearly block.
   **Fix**: `cmd_build_evidence` now prints a stderr warning naming the missing path and
   explaining that its absence is being recorded as evidence, while still exiting 0 (a
   genuinely missing expected artifact remains a legitimate thing to record — this is a
   usability fix, not a behavior change). Regression test:
   `test_cli_build_evidence_warns_on_missing_target`.

3. **Minor**: `compare`'s JSON-parse error didn't say which of the two `--*-conditions`
   flags was malformed.
   **Fix**: a new `_load_conditions(raw, flag_name)` helper in `cli.py` names the flag in
   every error it raises, and additionally now rejects a syntactically-valid-but-wrong-shaped
   value (array/number/null instead of an object) with a clear message instead of letting a
   `TypeError` propagate (this also closes a finding from the Security audit — see
   SECURITY_TEST_REPORT.md). Regression test: `test_cli_conditions_wrong_shape_rejected_cleanly`.

## Also noted, not changed
`decide`'s `reasons` field is a single packed sentence — readable without reading source,
but not a structured per-check breakdown. Left as-is: it already satisfies "an agent can act
on it without reading source," and a structured breakdown was not requested by the brief.

A fifth subcommand, `benchmark-harness-selftest`, exists but was not mentioned in
`SKILL.md`'s main examples (it is an internal correctness self-test, not part of the normal
agent-facing workflow, and is already labeled as such in its own `--help` text).

## Re-verification after fixes
`--stale-after-seconds` was also added to `verify-evidence`/`compare`/`decide` this phase
(a separate, smaller finding from the Core Engineering audit — see
PHASE2_IMPLEMENTATION_REPORT.md) and is documented the same way, with a `help=` string
giving its default.

## Verdict
The end-to-end agent workflow genuinely works without reading source. Two real usability
gaps (missing help text, silent success on a likely-typo'd path) and one minor gap (unnamed
flag in an error) found and fixed, all with regression coverage.
`python -m pytest tests/ -q` → 87 passed after the fixes.
