# Architecture

## Two independent things in this repo
1. **The skill** (`skill/invariantis/`) — a portable, agent-independent reliability-
   testing methodology. Needs only file + terminal access. This is the primary product
   as of this phase.
2. **The MCP client** (`invariantis_mcp/`) — a thin, optional adapter to a private remote
   demo service for the three original fixed scenarios. Unchanged in this phase; still
   stdlib-only, still has no engine code.

The skill does not import, require, or reference the MCP client as a dependency. SKILL.md
treats it as one optional way to execute the three built-in scenarios, nothing more.

## Deliberate deviation from the literal target tree
The task brief's target tree put `SKILL.md`, `references/`, `scenarios/`, and `templates/`
at the repo root. This repo keeps them at `skill/invariantis/` instead, because that's the
path real skill-loaders actually use (e.g. Claude Code loads
`~/.claude/skills/<name>/SKILL.md` — the directory name is the skill's identity). A root
`SKILL.md` would not be installable by any real mechanism; nesting it under
`skill/invariantis/` preserves one coherent, copyable, installable unit. `scripts/` and
`tests/` stay at repo root since they're development-time, not part of what gets
installed.

## File ownership (also recorded in `.claude/agents/*.md`)
- `skill/invariantis/SKILL.md`, `references/`, `scenarios/` → skill-architect
- `invariantis_mcp/*.py` → mcp-engineer (execution-infrastructure role in this phase —
  see `.claude/agents/mcp-engineer.md`, updated to not build a new MCP server)
- `docs/COMPATIBILITY.md`, `references/platform-compatibility.md` → compatibility-engineer
- `tests/*`, `scripts/validate_skill.py` → qa-engineer
- `docs/STATUS.md`, `docs/TASK_TRACKER.md`, `docs/ARCHITECTURE.md` → lead-orchestrator

## Why the MCP client wasn't touched
The brief for this phase is explicit: do not build a new MCP server, do not make the
remote service mandatory. The existing client already satisfies "optional adapter" — it
was reviewed again for safety (see `docs/STATUS.md`) but not modified, since nothing
required a change and the brief says not to touch it unnecessarily.
