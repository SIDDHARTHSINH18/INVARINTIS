# Platform compatibility (honest status)

Two separate things to track: the **skill** (agent-independent, needs only file+terminal)
and the **MCP adapter** (optional, needs an MCP-capable host). No platform below has been
exercised beyond what's stated. Checked 2026-12-10, updated same date (Phase 2).

| Platform | Skill status | MCP adapter status | Notes |
|---|---|---|---|
| Claude Code | **Not tested in a live session.** Structural validation only (`scripts/validate_skill.py`, `tests/test_skill_structure.py`). This harness could not invoke this project's own `.claude/agents/*` configs as real subagents when tested directly (`Agent type 'skill-architect' not found`) — that's a harness limitation, not a claim about real Claude Code CLI, which does support project subagents; unverified here. | **Tested at protocol level only** (stdio JSON-RPC, not a live session). | Skills load from `~/.claude/skills/<name>/SKILL.md`. MCP config in `~/.claude.json` or project `.claude/settings.json` (`mcpServers` block). |
| OpenAI Codex | **Discovery mechanism confirmed, execution not tested.** `codex-cli 0.163.0` was found installed; its skill path (`~/.codex/skills/<name>/SKILL.md`) was confirmed by direct inspection (it already held two unrelated user skills) and `skill/invariantis/` was copied there with zero changes. `codex exec` runs were attempted twice but failed before any model call completed, due to the account's usage quota (resets ~Dec 20, 2026) — an account limit, not a compatibility finding. **Do not read this as "Codex execution works"** — it is genuinely untested. | Not applicable — Codex has no need for the MCP adapter; the skill is what was tested. |
| Cline | **Not installed on this PC** (Phase 6 PC-wide scan: no executable, no Program Files/Start Menu entry). | n/a | A stale, pre-Phase-2 INVARIANTIS skill copy exists at `AppData\Local\Cline\skills\invariantis\` but belongs to no installed application — see `docs/SKILL_INSTALLATION_AUDIT.md`. Not touched. |
| Gemini CLI | **Not installed on this PC** (Phase 6 scan: no executable anywhere). | n/a | — |

## What "tested at protocol level" means
A scripted stdio JSON-RPC client exercised `initialize`, `tools/list`, and `tools/call`
against protocol versions `2025-06-18`, `2025-03-26`, and `2024-11-05` (see
`tests/test_server.py`, `Session.handle`). That confirms the server speaks correct MCP —
it does not confirm any specific assistant's launcher, config discovery, or skill-loading
behaves as expected with it.

## Updating this table
Only move a row to "Tested successfully" after actually running the connector inside that
assistant and recording what you observed (which version, what command/config worked).
Don't upgrade a row on the strength of reading that platform's docs alone — keep it at
"mechanism exists but not tested" until it's been run.
