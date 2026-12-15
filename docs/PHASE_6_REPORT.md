# Phase 6 report — PC-wide discovery & external validation

## 1. Which AI agents are installed on this PC
**Claude Code** (2.1.330, CLI + VS Code extension) and **OpenAI Codex** (codex-cli
0.163.0, npm global). Cline, Gemini CLI, Cursor, Windsurf, and Aider are **not
installed** — verified by executable/PATH/Program-Files/Start-Menu checks, not by
directory presence alone. Full evidence: `docs/PC_AGENT_DISCOVERY.md`.

## 2. Where INVARIANTIS is installed for each agent
- Claude Code: `~/.claude/skills/invariantis/` — byte-identical to canonical (re-verified
  this phase).
- Codex: `~/.codex/skills/invariantis/` — byte-identical to canonical (re-verified this
  phase).
- A stale, pre-Phase-2 copy exists at `AppData\Local\Cline\skills\invariantis\` but
  belongs to no installed application — not touched. Full detail:
  `docs/SKILL_INSTALLATION_AUDIT.md`.

## 3. Whether each agent can discover the skill
- Claude Code: **Yes** — re-confirmed live this phase via the `Skill` tool.
- Codex: **Yes**, by mechanism (same `~/.codex/skills/<name>/SKILL.md` convention,
  confirmed present and correct); not re-confirmed via an actual `codex` discovery command
  this phase since the quota block prevents any model-backed interaction, including
  discovery through a live prompt — the file-level confirmation from Phase 4/5 stands.
- Cline / Gemini CLI: not applicable — not installed.

## 4. Whether each agent can actually execute it
- Claude Code: **Yes** — demonstrated with real evidence across Phases 3–5 (5 of 6
  scenarios VERIFIED, 1 correctly BLOCKED).
- Codex: **Still untested** — quota-blocked, re-confirmed this phase with an identical
  error and the same reset date as before (not a new or worsening issue).
- Cline / Gemini CLI: not applicable.

## 5. Which scenarios work in real environments
On Claude Code (the only platform with execution evidence):
`missing-file`, `false-success-claim`, `tool-timeout`, `evidence-integrity`,
`malformed-tool-response` — all VERIFIED with real, independently-checked evidence.

## 6. What remains blocked
- `permission-restriction` — blocked on every host/account tested so far (standard
  `chmod` ineffective on this Windows/Git-Bash host; a real `icacls` DENY ACE was applied
  and safely restored but didn't actually prevent the write, because the account is a
  local Administrator). No safe non-administrator account or isolated environment was
  available to retest this phase without creating new system-level accounts or
  containers, which needs the user's go-ahead first per this phase's own safety rules.
- Codex execution — blocked by account usage quota (resets ~Dec 20, 2026).
- Cline, Gemini CLI — not installed on this PC; cannot be tested here at all without the
  user installing one (which this phase's safety rules also reserve for asking first).
- Live remote INVARIANTIS service integration — still never tested from this environment.

## 7. What is needed to reach BETA status
Per `docs/RELEASE_CHECKLIST.md` (unchanged from Phase 5): at least one scenario actually
**executed** successfully on a second platform beyond Claude Code. Concretely, the single
nearest path is: wait for the Codex quota to reset (~Dec 20, 2026) and re-run the same
`missing-file` or `false-success-claim` test that already worked on Claude Code. A Cline
or Gemini CLI install would need the user's explicit go-ahead first (new application
installation is listed as something this phase must ask before doing).

## Tests
`python -m pytest tests/ -q` → 47 passed, 0 failed (re-run at the end of this phase).
`python scripts/validate_skill.py` → OK.
Both installed skill copies re-verified byte-identical to canonical via `diff -rq`.

## Release status
**Unchanged: INTERNAL VALIDATION.** Nothing in this phase's findings changes the Phase 5
decision — no new platform executed a scenario, and `permission-restriction` is still
blocked everywhere tested.
