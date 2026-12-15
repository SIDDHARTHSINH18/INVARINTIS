# Contributing to INVARIANTIS

## Before you start
Read `CLAUDE.md` (project rules) and `docs/ARCHITECTURE.md` (why the code is laid out the
way it is). The core rule: **INVARIANTIS stays an agent-executed methodology, never a
local reliability engine.** Do not add code that runs the task under test on the skill's
behalf, invents a new evidence/benchmark engine, or makes the remote MCP adapter
mandatory.

## Scope map
- `skill/invariantis/` — the skill itself (SKILL.md, references/, scenarios/, templates/).
  Changes here are the highest-impact and need the most care: re-run
  `python scripts/validate_skill.py` and regenerate `MANIFEST.sha256.json` (see below)
  after any edit to a manifest-tracked file.
- `skill/invariantis/tools/` — the optional local evidence accelerator. Stdlib-only,
  Python 3.7+. Not manifest-tracked.
- `invariantis_mcp/` — the optional MCP client. Stdlib-only, no new dependencies.
- `tests/` — pytest. Every confirmed defect needs a regression test here.
- `audit/` — audit trail and benchmark artifacts. Do not edit past reports; add new ones.

## Workflow
1. Inspect before editing — read the function/file you're changing and its callers.
2. Make the smallest change that fully fixes the issue; add a regression test for every
   bug fix.
3. Run `python -m pytest tests/ -q` and `python scripts/validate_skill.py` before and
   after your change.
4. If you changed `skill/invariantis/SKILL.md` or any other manifest-tracked file,
   regenerate `MANIFEST.sha256.json` (recompute each tracked file's SHA-256 and rewrite
   the JSON — see any prior commit for the exact script shape).
5. Never fabricate a benchmark result, a test count, or a compatibility claim. If
   something is untested, say `NOT_TESTED` — don't round it up.
6. Open a pull request describing what changed and why, and which tests cover it.

## Reporting a bug
Open an issue with: exact command run, exact output, expected output, and which file(s)
you believe are responsible. A reproduction beats a description.
