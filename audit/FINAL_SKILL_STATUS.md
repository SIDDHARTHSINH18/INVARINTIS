# FINAL_SKILL_STATUS.md — 2026-12-12 re-audit

## Release classification: **INTERNAL VALIDATION**

Not PRODUCTION-READY, not RELEASE CANDIDATE, not NOT READY. This classification is backed
by the evidence below, independently gathered this pass and then re-verified a second
time (orchestrator spot-check against Agent 7's independent review, after Agent 7 had
already re-verified the 6 audit agents' findings without seeing their reasoning). Passing
local tests alone is explicitly not treated as sufficient for a higher tier — the gate
below the line is what caps it at INTERNAL VALIDATION.

## What was already present (before this pass)
A mature, honestly self-documented skill package: `skill/invariantis/` (agent-independent
methodology, 7 references, 6 scenarios, 3 templates) plus an optional, stdlib-only
`invariantis_mcp/` thin client, 47 passing tests, a structural validator, 7
`.claude/agents/` role configs, and 20 docs files recording 6 prior work phases ending in
the same INTERNAL VALIDATION status this pass reaches again — independently, not by
copying that conclusion forward.

## What was fixed this pass
- Stale `MANIFEST.sha256.json` entry for `SKILL.md` (regenerated; all 11/11 now match,
  reconfirmed independently 3 times: this session, Agent 4, Agent 7).
- `scripts/validate_skill.py`'s non-recursive scenario glob, which silently skipped
  `scenarios/additional-scenarios/` (now recursive; reconfirmed working).
- A repo-specific sentence leaked into an otherwise target-agnostic scenario file.
- `docs/STATUS.md`'s claim about the manifest, which had gone stale.
Full diff-level detail: `CHANGELOG.md`.

## What was newly added this pass
- `skill/invariantis/references/methodology.md`'s "Secondary vocabularies" section
  (closes a gap independently flagged by 3 of the 6 parallel audit agents).
- 9 new regression tests in `tests/test_server.py` (malformed-response variants,
  connection/service-busy failures, id-injection attempts) — all genuinely pass against
  unmodified code; no bug found or hidden.
- This `audit/` directory's 11 deliverables.

## Which agents actually executed
Genuine parallel delegation, using this harness's built-in `general-purpose` agent type
(custom `subagent_type` values from `.claude/agents/*.md`, e.g. `"skill-architect"`, were
tried implicitly via the role briefs but — consistent with `docs/TASK_TRACKER.md`'s prior
finding — this harness only dispatches built-in agent types; there is still no mechanism
here to invoke a custom project-defined subagent type by name):
- Agent 1 (Architecture), Agent 2 (Workflow), Agent 3 (Methodology), Agent 4 (Security),
  Agent 5 (Testing), Agent 6 (Compatibility) — 6 real, independent, concurrently-running
  subagents, launched in one batch, each briefed with that role's scope from
  `.claude/agents/*.md`, each writing exactly one report file so no two could conflict.
- Agent 7 (Independent Release Reviewer) — one real subagent, dispatched after
  integration, with no sight of the orchestrator's or the other 6 agents' reasoning (fresh
  context, briefed only with facts, not conclusions).
- The orchestrator (this session) performed Phase 0 discovery, Phase 7 integration
  (deciding which audit findings justified a fix), and a final independent spot-check of
  Agent 7's own claims (tests, validator, manifest, security code) before writing this
  file — i.e., no single agent's say-so was the last word on anything load-bearing.

## Exact test results
- Start of this pass: `python -m pytest tests/ -q` → **47 passed, 0 failed** (0.30s).
- End of this pass: `python -m pytest tests/ -q` → **56 passed, 0 failed** (0.09s–0.10s,
  re-run 3 times across this session, Agent 7, and this final check — identical each
  time). `python -m pytest tests/ --collect-only -q` → 56 tests collected, matching the
  per-file counts (`test_server.py` 32, `test_skill_structure.py` 8, `test_methodology.py`
  7, `test_scenarios.py` 4, `test_reporting.py` 5).
- `python scripts/validate_skill.py` → `OK`, before and after all fixes.
- Caveat (Agent 7's, confirmed): no git history exists to cryptographically prove the
  47→56 delta is purely additive; it rests on the audit trail's own record (this
  conversation + `docs/STATUS.md`), not on a diff. The 56 tests themselves were read and
  confirmed non-tautological (specific exception/match assertions).

## Compatibility actually verified (vs. theoretical)
| Platform | Discovery/install | Execution | Classification |
|---|---|---|---|
| Claude Code | Verified (live `Skill` tool invocation, this and prior sessions) | Verified (full baseline→variant→verify→classify cycle, Phase 3; 2 more real cycles run fresh this pass by Agent 2) | **Verified compatible** |
| OpenAI Codex | Verified (installed, skill dir byte-identical to repo source) | **Not verified** — blocked. Prior phases recorded this as a quota block; this pass's compatibility agent independently hit a different error (`model_not_found`) and flagged the discrepancy rather than papering over it. Either way, execution remains genuinely untested end-to-end. | **Partially verified** |
| Cline | Not installed on this machine | Not tested | **Not tested** |
| Gemini CLI | Not installed on this machine | Not tested | **Not tested** |
| Generic skills-capable agent (architecture-level claim) | N/A | N/A — no third real agent was run | **Theoretically compatible** (prose/capability-based instructions, zero MCP coupling in the mandatory workflow, graceful per-capability fallbacks — all structurally confirmed — but the general claim itself rests on design, not a third live execution) |

## Remote-service validation status
**Never contacted, this pass or any prior one.** No credentials exist in this environment
for the private remote MIRAGE/INVARIANTIS service, and `BETA_NOTICE.txt` forbids probing
it anyway. Every status report in this repo that touches the remote service says
`BLOCKED` or `NOT_TESTED`, never `PASS` — reconfirmed true by this pass's own gate review
(Agent 7's "Remote-service / live-engine gate: BLOCKED (correctly so)"), and by this
orchestrator's own reading of `docs/STATUS.md`'s release-status section. This is the
single largest reason the classification is capped at INTERNAL VALIDATION.

## Security findings
0 critical, 0 high. 1 medium (the stale manifest entry — now fixed). 1 low
(`invariantis_mcp/schemas.py`'s `INTEGRITY` enum is declared but not wired into the output
schema's evidence-integrity fields, which stay an unconstrained `{"type": "object"}` —
deliberately left open this pass, see `KNOWN_ISSUES.md` item 3, because tightening it
without ever having observed a real remote response risks rejecting a legitimate one). 1
informational (a slightly imprecise error-message wording in `server.py`'s https-refusal
path; the refusal behavior itself is correct). No real secrets found anywhere in the repo
(`BETA_NOTICE.txt`'s proprietary restrictions remain unaffected — nothing proprietary was
exposed or packaged this pass).

## Remaining blockers (full list: `KNOWN_ISSUES.md`)
1. Live remote-service test — no access, this or any pass.
2. Codex execution — blocked (cause disputed between phases: quota vs. `model_not_found`;
   either way, untested).
3. Cline / Gemini CLI — not installed, not tested.
4. `permission-restriction` scenario — has never produced a real non-`BLOCKED` result on
   any host tested (current account's Administrator rights bypass both `chmod` and
   Windows ACL DENY); needs a non-administrator account or isolated container, which this
   pass did not create unprompted.
5. Three lower-priority gaps deliberately deferred this pass (reproducibility polish on
   one scenario, no per-run timestamp field in the evidence-record template, the schemas.py
   enum-wiring item above) — see `KNOWN_ISSUES.md` for why each was judged lower priority
   than the fixes actually made.

## Final release decision
**INTERNAL VALIDATION.** Upgrading to BETA requires, at minimum, one scenario executed
successfully end-to-end on a second real platform beyond Claude Code — this remains
unmet (Codex blocked, Cline/Gemini CLI absent). Upgrading further to RELEASE CANDIDATE or
PRODUCTION-READY additionally requires at least one real exchange with the live remote
service and a real non-`BLOCKED` resolution of `permission-restriction`. None of this is
addressable from this environment without access or conditions it doesn't have. This
decision is evidence-gated, re-derived independently this pass (not copied from
`docs/STATUS.md`'s prior phases), and happens to match them — which is itself a form of
cross-check, not a reason to trust it less.

No INVARIANTIS research-paper work was started, per this task's explicit scope boundary.
A resumable checkpoint is these 11 files under `audit/`, the regenerated manifest, and the
source-tree edits recorded in `CHANGELOG.md` — nothing was left half-applied.
