# INVARIANTIS

**An evidence-driven reliability and verification skill for AI coding agents.** Enforces
structured evidence validation, adversarial checks, reproducible decisions, and explicit
failure classification.

INVARIANTIS is a **methodology**, taught to an AI coding agent as an Agent Skill — not a
product you install and run separately. It teaches the agent to check whether a task that
"passed" actually happened, under a controlled single-factor variation, using independent
evidence instead of trusting its own claim. It needs only the agent's own filesystem and
terminal access; no local reliability engine, no mandatory external service.

```
"Use INVARIANTIS to check whether this script's reported success is actually
verified when its write permission is denied."
```

## What it actually is
- **The skill** (`skill/invariantis/`) is the primary, complete deliverable: instructions,
  a scenario library, and reference docs the agent follows using its own tools.
- **An optional local accelerator** (`skill/invariantis/tools/`) — a small, stdlib-only
  Python module that hashes/compares/classifies evidence the agent already produced, so it
  doesn't have to hand-roll that logic. Never required; never replaces the agent's own
  work.
- **An optional MCP adapter** (`invariantis_mcp/`) — a thin client for three demo
  scenarios against a private reference service, configured via `mcp_config.example.json`.
  Never required; the skill works fully without it. See `BETA_NOTICE.txt` for the
  service's terms (the client/skill code itself is MIT-licensed; the private reference
  service it can optionally talk to is a separate, access-gated thing).

No part of this project is a local reliability engine, and none of it certifies a real
system as production-ready. Every result is scoped to the specific condition tested.

## Install
```
cp -r skill/invariantis ~/.claude/skills/invariantis   # or your agent's skills folder
```
No `pip install` needed for the skill or `tools/` — standard library only, Python 3.7+.
Full steps and the optional MCP adapter's setup: `docs/INSTALLATION.md`.

## Example workflows
- "Design a baseline/variant experiment for this agent's file-save step and tell me if the
  outcome diverges under a timeout."
- "Run the INVARIANTIS false-success-claim scenario and explain the report."
- "Use `tools/cli.py` to build evidence for this run, verify it independently, and tell me
  if it's admissible."

A full worked example against a real (non-production) sample application, including a
real tampering-detection run, is in `audit/OPERATIONAL_DEMONSTRATION.md`. An example
decision report is in `skill/invariantis/templates/execution-report.md`; a filled example
is in `audit/demo_project/REPRODUCTION.md`. `SCENARIOS.md` lists the three built-in demo
scenarios the optional MCP adapter can run; the skill's own, larger scenario library
lives under `skill/invariantis/scenarios/`. Found a problem using the skill? Fill in
`FEEDBACK_TEMPLATE.md` or open an issue (see `CONTRIBUTING.md`).

## Benchmark methodology and results
A controlled, 150-case synthetic dataset with independently-established ground truth
(10 failure/success categories) compares the full pipeline against two deliberately
simpler baselines (hash-only check, structural-only check). Full methodology:
`audit/BENCHMARK_PROTOCOL.md` and `audit/BENCHMARK_DATASET.md`. Results and confidence
intervals: `audit/BENCHMARK_RESULTS.md`, `audit/STATISTICAL_ANALYSIS.md`. An independent
replication of this benchmark was planned but did not complete in time for this release
— see `audit/PHASE3_FINAL_STATUS.md` for the exact status; this is disclosed, not
hidden.

Headline (full detail and all caveats in the files above — do not quote this number
outside that context): on that dataset, the full pipeline reached 100% accuracy with 0
false acceptances across all 10 categories; a hash-only check caught 1 of 9 failure
modes, a structural-only check caught 5 of 9. This is a synthetic-dataset result on one
development machine, not a production performance claim.

## Supported agents
Only Claude Code has been exercised end-to-end. Protocol-level MCP compatibility and
honest per-agent status (including explicitly `NOT_TESTED` agents) is in
`docs/COMPATIBILITY.md` — this project does not claim universal agent support.

## Known limitations
See `docs/STATUS.md`, `audit/FINAL_PHASE2_STATUS.md`, and `audit/STATISTICAL_ANALYSIS.md`
for the current, honest state, including: no live run against the private remote
reference service has been exercised in most environments (it is optional and stays
`BLOCKED` without credentials — this is expected, not a defect); compatibility with
agents other than Claude Code is untested; benchmark numbers are from a synthetic dataset,
not production traffic.

## Contributing, security, license
`CONTRIBUTING.md` · `SECURITY.md` · `LICENSE` (MIT) · `CHANGELOG.md`.
