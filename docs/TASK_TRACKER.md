# Task tracker

## Phase 1 (thin-client audit) — Done
See git-free history in `docs/STATUS.md`'s first entry: added `tests/test_server.py` (23
tests), `tests/test_skill_structure.py` (8 tests), `docs/STATUS.md`.

## Phase 2 (agent-independent skill) — this pass

| Task | Owner | Status | Evidence |
|---|---|---|---|
| Locate MIRAGE research documents | lead-orchestrator | Partial | Exact named files (MTR-001, Combined Volumes) not found; `MIRAGE_Research_Paper_v3`, a code audit, and `MIRAGE_Volume_2_Research_Paper.pdf` (located, not read) used instead — see `research-foundation.md` |
| Rewrite SKILL.md agent-independent | skill-architect (role, see note below) | Done | `skill/invariantis/SKILL.md`; core workflow section precedes and doesn't depend on the MCP section (tested) |
| `references/*` (7 files) | skill-architect | Done | `skill/invariantis/references/` |
| `scenarios/*` (3 core + 3 additional, full 14-field) | skill-architect | Done | `skill/invariantis/scenarios/`; candidate-only list kept separate and labeled, not stubbed |
| `templates/*` | skill-architect | Done | `skill/invariantis/templates/` |
| `scripts/validate_skill.py` | mcp-engineer (role) | Done | passes against the skill dir |
| New tests: methodology/scenarios/reporting | qa-engineer (role) | Done | 16 new tests, 47 total passing, 0 failing |
| Preserve existing 31 tests | qa-engineer (role) | Done | re-ran after every edit; all 31 still pass |
| Security review of client (no changes made) | security-reviewer (role) | Done | no new findings beyond Phase 1's; client untouched |
| Platform compatibility update | compatibility-engineer (role) | Done | `docs/COMPATIBILITY.md`, `references/platform-compatibility.md` — nothing upgraded past "not tested" |
| Independent code review | independent-code-reviewer (role) | Done | verdict recorded below |

**Note on agent roles above**: this harness's `Agent` tool rejected `subagent_type:
"skill-architect"` with "Agent type ... not found" when tested directly — only built-in
types (general-purpose, Explore, Plan, etc.) are invocable here. The work above was
performed directly by the primary session, following each role's file-ownership and
responsibilities as written in `.claude/agents/*.md`, not through an actual dispatched
subagent call. This is disclosed per this project's own rule: "do not claim that a team
worked if the work was performed only by the primary session."

## Independent review verdict
**APPROVED** (no conditions), from a separate agent with no sight of this session's own
reasoning (required: "the reviewer must not approve its own implementation work").

The reviewer independently re-ran `python -m pytest tests/ -q` (47/47 passed) and
`python scripts/validate_skill.py` (OK), read SKILL.md directly to confirm the core
workflow needs no MCP tools, spot-checked all 6 scenario files' 14 required fields against
the test suite's own `REQUIRED_FIELDS` list, checked `RESEARCH_MAPPING.md`'s claims against
`research-foundation.md` for overclaiming (found none — gate/hypothesis framing explicitly
flagged as not carried over / not verbatim from the paper), re-read `invariantis_mcp/server.py`
in full for security and optionality (sound, untouched, stdlib-only), and checked
`docs/COMPATIBILITY.md` for any unqualified "supported"/"tested" claim (none found).

## Phase 3 (real-agent validation) — Done, scoped

| Task | Status | Evidence |
|---|---|---|
| Baseline recorded before testing | Done | SHA-256 of all 17 skill files + 47/47 tests, in `docs/REAL_AGENT_VALIDATION.md` |
| Install + discover in live Claude Code | Done | `~/.claude/skills/invariantis/`; two independent successful `Skill` tool invocations |
| Full baseline/variant/verify/classify/report cycle | Done (1 scenario) | `missing-file` VERIFIED with real hash evidence; `permission-restriction` correctly BLOCKED on a real, not simulated, host limitation |
| Codex / Cline / Gemini CLI validation | Not done | No environment available; disclosed, not claimed |
| Cross-agent comparison | Partial | Only a within-Claude-Code discovery-timing comparison was possible; no second platform available — see `docs/CROSS_AGENT_RESULTS.md` |
| Preserve 47 tests, no destructive git ops | Done | 47/47 before and after; no `.git` exists so none were possible |

## Phase 4 (scenario validation) — Done, scoped

| Task | Status | Evidence |
|---|---|---|
| Baseline preserved (hashes, 47 tests, no destructive ops) | Done | `docs/PHASE_4_REPORT.md` |
| `false-success-claim` real test | Done — `VERIFIED` | `docs/SCENARIO_VALIDATION.md` |
| `tool-timeout` real test | Done — `VERIFIED` | exit 124, 3s elapsed vs. 5s task |
| `evidence-integrity` real test | Done — `VERIFIED` | SHA-256 recompute on genuine + tampered record |
| Windows ACL permission investigation | Done — `BLOCKED` (admin account bypasses DENY ACE; safely restored) | `docs/SCENARIO_VALIDATION.md` |
| Codex assessment | Done — installed, skill mechanism confirmed compatible, execution `NOT_TESTED` (quota) | `docs/SCENARIO_VALIDATION.md` |
| Cline / Gemini CLI | Not done | no environment available |

## Release blockers (updated after Phase 4)
- Live cross-assistant *execution* testing: Codex blocked by account quota (not a
  compatibility failure); Cline and Gemini CLI still entirely untested.
- Live remote-service integration test — still untested.
- `permission-restriction` cannot be demonstrated as `VERIFIED` on this host under the
  current (Administrator) account with either `chmod` or `icacls` — needs a
  non-administrator account or a properly restricted container to test for real.

None of these are addressable without access or conditions this environment doesn't have.

## Phase 5 (release preparation) — Done

| Task | Status | Evidence |
|---|---|---|
| Baseline preserved | Done | hashes unchanged except the deliberate `platform-compatibility.md` correction, re-synced to both installed copies |
| `malformed-tool-response` validated | Done — `VERIFIED` | real baseline/variant run against `invariantis_mcp` schema validation |
| Full skill audit for overclaims | Done — none found needing removal | grep sweep, see `docs/FINAL_VALIDATION_REPORT.md` |
| Claude Code + Codex installation re-verified | Done | both `diff -rq` clean against repo source |
| Independent final review | **APPROVED, no critical/high findings** | separate context-free agent; re-ran tests/validator itself, verified architecture/security/docs/installation independently — see `docs/FINAL_VALIDATION_REPORT.md` |
| Release docs | Done | `docs/RELEASE_CHECKLIST.md`, `RELEASE_NOTES.md`, `FINAL_VALIDATION_REPORT.md` |
| Final test run | Done | 47/47 passed, 0 failed |

## Release decision
**INTERNAL VALIDATION** — see `docs/FINAL_VALIDATION_REPORT.md` for the full reasoning and
exactly what evidence would be required to move to BETA, RELEASE CANDIDATE, or PRODUCTION
READY. No archive was created or distributed this phase; `BETA_NOTICE.txt`'s proprietary
restrictions remain unaffected since nothing proprietary was packaged or shared.

## Phase 6 (PC-wide discovery & external validation) — Done

| Task | Status | Evidence |
|---|---|---|
| PC-wide agent inventory | Done | `docs/PC_AGENT_DISCOVERY.md` — only Claude Code + Codex actually installed |
| Canonical skill identification + SHA-256 comparison of every copy found | Done | `docs/SKILL_INSTALLATION_AUDIT.md` — Claude Code/Codex copies clean; a stale Cline-directory copy found, not touched |
| Claude Code re-validation | Done (discovery re-confirmed live; execution evidence preserved from Phase 3–5, not rerun) | `docs/EXTERNAL_AGENT_VALIDATION.md` |
| Codex quota re-check | Done — still blocked, same error/date | `docs/EXTERNAL_AGENT_VALIDATION.md` |
| Cline / Gemini CLI | Confirmed not installed; no testing possible | `docs/PC_AGENT_DISCOVERY.md` |
| `permission-restriction` retest | Not attempted — no safe non-admin environment available without asking the user first | retained `BLOCKED` |
| Final tests | Done | 47/47 passed; validator OK; both installs re-verified byte-identical |

Release status unchanged: **INTERNAL VALIDATION**. No new evidence this phase changed the
Phase 5 decision — see `docs/PHASE_6_REPORT.md` for the full "what's needed for BETA"
answer.
