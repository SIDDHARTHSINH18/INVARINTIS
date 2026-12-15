# INVARIANTIS

The primary product is an **agent-independent reliability-testing skill**
(`skill/invariantis/SKILL.md` + `references/` + `scenarios/` + `templates/`). It needs only
file + terminal access and never requires MCP or the private remote service.

A thin, **optional** MCP client (`invariantis_mcp/`) also lives here, as one convenience
way to run the three original fixed demo scenarios against a private remote service. It
contains **no verification engine** of its own — don't try to "fix" scenario execution,
the oracle, or evidence generation here; that engine is a different project
(`C:\Mirage`), out of scope for this repo.

- No git repository exists here. Don't assume commit history.
- Skill code: `skill/invariantis/` — see `docs/ARCHITECTURE.md` for why it lives there
  and not at repo root.
- Client code: `invariantis_mcp/` (stdlib only, no dependencies to add) — keep optional.
- Tests: `tests/` — run `python -m pytest tests/ -q` before calling anything done (89
  passing as of the public-release prep phase). All tests here are local/offline; none
  exercises the real remote service or the real MIRAGE engine.
- `python scripts/validate_skill.py` checks the skill package's structure standalone.
- This project is now MIT-licensed and public (see `LICENSE`, `BETA_NOTICE.txt`). Only the
  private MIRAGE reference service connection remains access-gated — its token is
  personal; the client/skill code itself may be freely redistributed/modified.
- Specialist subagents for this project are documented in `.claude/agents/`, but this
  harness does not support invoking them as actual Claude Code subagent types (confirmed
  by testing) — treat those files as role/ownership documentation, not a dispatchable
  team, unless run inside real Claude Code where custom project agents are supported.
- Never claim a platform is "supported," a result is "verified in production," or a
  research claim holds without evidence from actually running it or a specific cited
  source — see `docs/STATUS.md`, `docs/COMPATIBILITY.md`, `docs/RESEARCH_MAPPING.md`.
