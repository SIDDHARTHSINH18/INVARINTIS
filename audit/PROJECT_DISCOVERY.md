# Phase 0 — Project discovery (2026-12-12)

## Repository location and VCS
- Path: `C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1` (nested inside an outer
  `C:\invariantis-v1.0.0-beta.1\` folder that holds a stray top-level `.pytest_cache` and
  nothing else — not part of the product).
- No `.git` anywhere (`git status` → "not a git repository"). No commit history, no
  branches to preserve. This matches `CLAUDE.md` and `docs/STATUS.md`, independently
  confirmed, not assumed.
- No prior backup directory exists. Nothing destructive is planned in this pass, so none
  was created; this file plus the untouched source tree is the preservation record.

## Architecture (confirmed by reading the code, not the docs about it)
- Primary product: `skill/invariantis/` — an agent-independent reliability-testing skill
  (SKILL.md + 7 `references/*.md` + 6 scenario files + 3 templates). Reads/executes with
  only filesystem + terminal; no import of `invariantis_mcp` anywhere under `skill/`
  (confirmed by grep — see `ARCHITECTURE_AUDIT.md`).
- Secondary, optional: `invariantis_mcp/` — a stdlib-only JSON-RPC stdio client
  (`server.py`, `schemas.py`, `__main__.py`, `__init__.py`) that forwards three tools
  (`invariantis_list_scenarios`, `invariantis_run_scenario`, `invariantis_get_report`) to a
  private remote service. No local scenario engine, oracle, or evidence store exists in
  this repo — confirmed by reading `server.py` in full (no engine logic, only request
  building + response validation).
- `.claude/agents/` — 7 role-ownership configs (`lead-orchestrator`, `skill-architect`,
  `mcp-engineer`, `qa-engineer`, `security-reviewer`, `compatibility-engineer`,
  `independent-code-reviewer`) with disjoint file ownership. `docs/TASK_TRACKER.md` already
  disclosed that this harness's `Agent` tool rejects these as `subagent_type` values
  ("Agent type ... not found") — only built-in types are dispatchable here. This pass
  re-confirms the same constraint (the currently available agent types are `claude`,
  `claude-code-guide`, several `claude-security:*` and `coderabbit:*` restricted agents,
  `Explore`, `general-purpose`, `Plan`, `statusline-setup`, `web-fetch` — no custom
  project-defined type). Genuine parallel delegation in this pass therefore uses
  `general-purpose` agents individually briefed with each `.claude/agents/*.md` role's
  scope and rules, run concurrently in one message, each writing exactly one output file
  under `audit/` so no two agents touch the same file.

## Full file inventory (63 files, excluding `.pytest_cache`)
```
.claude/agents/*.md (7)
BETA_NOTICE.txt, CLAUDE.md, FEEDBACK_TEMPLATE.md, MANIFEST.sha256.json, README.md,
SCENARIOS.md
docs/*.md (20)
invariantis_mcp/{__init__,__main__,schemas,server}.py, invariantis_mcp_launcher.py,
mcp_config.example.json
scripts/validate_skill.py
skill/invariantis/SKILL.md, references/*.md (7), scenarios/*.md (6, incl. 3 under
additional-scenarios/), templates/* (3)
tests/test_{methodology,reporting,scenarios,server,skill_structure}.py (5)
```
No file named in `CLAUDE.md`, `docs/STATUS.md`, or `docs/TASK_TRACKER.md` was missing; no
extra untracked scratch files were found.

## Baseline established this pass (before any edit)
- `python -m pytest tests/ -q` → **47 passed, 0 failed** (0.30s). Matches the count every
  prior phase reported — no silent regression between Dec 10 and today.
- `python scripts/validate_skill.py` → `OK`.
- `MANIFEST.sha256.json` (11 entries, dated Oct 22) checked against the live files on disk:
  **10 of 11 match; `skill/invariantis/SKILL.md` does not** — manifest hash
  `89a96bbe70…`, actual file hash `bbdc30c8a2…`. `SKILL.md`'s mtime (Dec 10 20:14) postdates
  the manifest's (Oct 22), so the file was legitimately rewritten in Phase 2 (the
  agent-independent rewrite) and the manifest was simply never regenerated afterward — this
  is a stale-evidence bug, not tampering. `docs/STATUS.md`'s Phase-1 claim that "all 11
  entries match" was true only at the time it was written; no later phase re-checked it, and
  no later phase's claim relied on it being still true, so no reported conclusion is
  invalidated — but the manifest itself is now misleading and is flagged for Phase 4/7
  (security/integrity, release-artifact integrity). Full detail in
  `SECURITY_AND_RELIABILITY_AUDIT.md`.

## Prior audit history (read, not trusted at face value)
`docs/STATUS.md` and `docs/TASK_TRACKER.md` document six prior phases (thin-client audit →
agent-independent skill → real-agent validation → scenario validation → release prep →
PC-wide discovery), ending in a release status of **INTERNAL VALIDATION**. Every phase this
pass re-checked so far (test count, validator, file inventory) matches what was claimed,
with the one exception above (stale manifest, not previously re-verified). This pass treats
those reports as a starting hypothesis to independently re-verify per-phase (Phases 1–8
below), not as settled fact — per this task's explicit instruction not to assume prior
reports reflect the current filesystem.

## Scope boundary (carried forward, not re-derived)
No local reliability engine, oracle, or evidence generator is to be invented. The remote
engine/evidence/oracle services are out of scope (separate project, `C:\Mirage`). This pass
is scoped exclusively to finishing/validating the **skill package and its optional thin
client**, per the task brief — the INVARIANTIS research paper is explicitly not drafted in
this pass.
