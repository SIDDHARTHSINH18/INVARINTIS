# INVARIANTIS client package — honest status (2026-12-10)

## What this repository actually is
A **thin MCP client + skill** (`invariantis_mcp/`, `skill/invariantis/SKILL.md`) that talks
to a private remote INVARIANTIS service over HTTPS. It contains **no verification engine,
scenario runner, oracle, or evidence store** — those run server-side and are out of scope
for this repo. There is also no `.git` here, so no commit/branch history to audit.

## Audited and verified
- `invariantis_mcp/server.py` and `schemas.py` read in full. No security or correctness
  issues found: URL scheme/host checks, token file handling, scenario_id/run_id
  allowlisting, and response schema validation are all already present and sound.
- `MANIFEST.sha256.json` checksums were recomputed against the live files and all 11
  entries matched at that time — the shipped package was self-consistent. (Correction,
  2026-12-12 re-audit: `SKILL.md` was rewritten agent-independent in Phase 2 below and the
  manifest was never regenerated afterward, so its `SKILL.md` entry had gone stale — found
  and fixed this pass; see `audit/SECURITY_AND_RELIABILITY_AUDIT.md`.)
- Added `tests/test_server.py` (23 tests, all passing) covering everything in this repo
  that is testable without the remote service: the schema validator, `_config` (URL/token
  handling), scenario_id/run_id sanitization, and JSON-RPC `initialize` / `tools/list` /
  `tools/call` dispatch (service calls mocked). Previously there was no test suite at all
  (`.pytest_cache` existed but `nodeids` was empty).

## Not in scope / not possible to verify here
- Scenario execution, evidence generation, the oracle, and release-assurance decisions —
  all server-side, not present in this checkout.
- Real cross-assistant compatibility (Claude Code, Cline, Codex, Gemini CLI) — README
  already says this honestly: tested only at the JSON-RPC/stdio protocol level with a
  scripted client, not inside any live assistant.
- Any "27-test regression suite," security audit of sandboxing/process-group timeouts, or
  release archive with checksums — those apply to the server-side engine, which this repo
  does not contain.

## Update (2026-12-10, Phase 2)
- Added `.claude/agents/` (7 subagent configs) with exclusive file ownership to avoid
  conflicting edits in future sessions.
- Tightened `skill/invariantis/SKILL.md`: documented the full `release_assurance_decision`
  enum (previously only `BLOCKED` was mentioned) and added guidance for when the MCP tools
  aren't configured at all.
- Added `tests/test_skill_structure.py` (8 tests): checks SKILL.md frontmatter, that it
  names only real tools, and that referenced files/scenario ids actually exist/match.
  Combined with the existing client tests: **31 tests passing, 0 failing.**
- Added `CLAUDE.md`, `docs/SKILL_USAGE.md`, `docs/INSTALLATION.md`,
  `docs/COMPATIBILITY.md`, `docs/TASK_TRACKER.md`.
- Compatibility: still only protocol-level stdio testing (see `docs/COMPATIBILITY.md`) —
  no live Claude Code, Codex, Cline, or Gemini CLI session was exercised in this task.
- Security: re-reviewed token handling, TLS enforcement, id sanitization, and response
  validation in `invariantis_mcp/server.py` — no critical or high findings.

## Update (2026-12-10, Phase 3 — real-agent validation)
- Installed `skill/invariantis/` into this machine's real Claude Code skill path
  (`~/.claude/skills/invariantis/`) and exercised it live, twice independently (this
  session + a separately dispatched fresh agent). Discovery and loading both confirmed
  working — full results in `docs/REAL_AGENT_VALIDATION.md`.
- Ran one full baseline→variant→verify→classify→report cycle live: `missing-file`
  scenario fully `VERIFIED` with real evidence (SHA-256 hash recorded); the
  `permission-restriction` attempt correctly stopped at `BLOCKED` when a real chmod-based
  perturbation turned out not to work on this Windows/Git-Bash host — a genuine platform
  finding, not a skill defect, and not papered over.
- Codex, Cline, Gemini CLI: still not tested — no environment available. Not claimed
  otherwise.
- 47/47 tests still passing after this phase (no skill files were changed, only
  exercised). No regressions, so no new regression tests were added, per the brief.
- Full detail: `docs/REAL_AGENT_VALIDATION.md`, `docs/CROSS_AGENT_RESULTS.md`,
  `docs/PHASE_3_REPORT.md`.

## Update (2026-12-10, Phase 4 — scenario validation)
- `false-success-claim`, `tool-timeout`, `evidence-integrity` all **VERIFIED** with real,
  disposable executions and independently recomputed evidence (not simulated, not taken on
  the tested script's own word). Full detail: `docs/SCENARIO_VALIDATION.md`.
- `permission-restriction` investigated more deeply with a real Windows ACL (`icacls`
  DENY) rather than just `chmod`: the DENY ACE was genuinely applied and safely restored,
  but the write still succeeded because the current account has Administrator privileges
  on this host. Correctly reported as `BLOCKED` (not `VERIFIED`) — this is itself an
  example of the methodology refusing to round up a false success.
- Codex CLI found installed and authenticated on this machine; its skill mechanism
  (`~/.codex/skills/<name>/SKILL.md`) confirmed identical in shape to Claude Code's, and
  the skill was copied there unchanged. Actual execution blocked by the account's usage
  quota (resets ~Dec 20, 2026) — disclosed as a quota blocker, not claimed as tested.
- 47/47 tests still passing before and after; no code changed, no regressions, so no new
  tests were added this phase.

## Update (2026-12-10, Phase 5 — release preparation)
- `malformed-tool-response` validated for real (last remaining scenario): baseline
  accepted, a genuinely malformed service response correctly rejected by the existing
  schema validator with an exact error message as evidence. **All 6 scenarios now have
  real evidence** — 5 VERIFIED, 1 correctly BLOCKED (not hidden or worked around).
- Full audit of `SKILL.md` + all 7 references + all 6 scenarios + 3 templates + docs for
  overclaim language: none found needing removal; every "production-ready"/"proven"/etc.
  hit was already a hedge or negation, not a claim.
- `docs/COMPATIBILITY.md` and `references/platform-compatibility.md` corrected to state
  Codex's *discovery* mechanism is confirmed (byte-identical install verified again this
  phase) while *execution* remains genuinely untested (quota), replacing a stale generic
  "not tested" that didn't reflect Phase 4's finding.
- Independent final review (separate context-free agent): **APPROVED, no critical/high
  findings** — see `docs/FINAL_VALIDATION_REPORT.md` for exactly what it re-verified
  itself rather than took on trust.
- `docs/RELEASE_CHECKLIST.md`, `docs/RELEASE_NOTES.md`, `docs/FINAL_VALIDATION_REPORT.md`
  added.
- 47/47 tests passing at the start and end of this phase.

## Update (2026-12-10, Phase 6 — PC-wide discovery & external validation)
- Full read-only inventory of installed AI coding agents on this PC: only **Claude Code**
  (2.1.330) and **OpenAI Codex** (0.163.0) are actually installed (verified by executable,
  not by directory presence). Cline, Gemini CLI, Cursor, Windsurf, Aider — not installed.
  Full evidence: `docs/PC_AGENT_DISCOVERY.md`.
- Found a stale, **pre-Phase-2** INVARIANTIS skill copy at
  `AppData\Local\Cline\skills\invariantis\` (hash matches the original MCP-client-era
  SKILL.md, not the current one) — belongs to no installed application, so left
  untouched rather than guessed at. See `docs/SKILL_INSTALLATION_AUDIT.md`.
- Re-verified both real installs (`~/.claude/skills/invariantis/`,
  `~/.codex/skills/invariantis/`) are still byte-identical to canonical source.
- Re-confirmed Claude Code skill discovery live this phase (`Skill` tool call succeeded
  again). Did not re-run the already-verified Phase 3–5 execution evidence, per this
  phase's own instruction not to unnecessarily rerun adequately-verified tests.
- Re-checked Codex's quota: **still blocked**, identical error and reset date as before —
  confirmed unchanged, not a new problem.
- `permission-restriction`: no safe non-administrator account or isolated environment was
  available to retest without first asking the user (creating accounts/containers is
  outside this phase's unprompted-action scope) — retained as `BLOCKED`.
- 47/47 tests passing at the end of this phase; `scripts/validate_skill.py` OK.

## Release status
**INTERNAL VALIDATION.** Not upgraded to BETA: that requires at least one scenario
executed successfully on a second platform beyond Claude Code, and Codex execution is
still quota-blocked while Cline/Gemini CLI remain entirely untested. Not RELEASE
CANDIDATE or PRODUCTION READY for the same reason, plus `permission-restriction` has
never produced a real non-BLOCKED result on any host tested, and the remote MCP service
has never been live-tested from this environment. See `docs/FINAL_VALIDATION_REPORT.md`
and `docs/RELEASE_CHECKLIST.md` for exactly what evidence would change this. The MCP
client remains protocol-level-only and untouched throughout all five phases. The product
as a whole (client + remote service) is **BETA** per `BETA_NOTICE.txt`, unchanged by any
of this work. Not production ready, not claimed to be.
