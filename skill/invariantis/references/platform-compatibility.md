# Platform compatibility (skill vs. MCP adapter)

The core skill (`SKILL.md` + `references/` + `scenarios/` + `templates/`) needs only:
file read, file write to a disposable location, and (for EXECUTE) some way to run a
command or test. Every mainstream coding-agent platform offers at least file read; most
offer terminal execution. This skill does not hardcode a platform-specific tool name —
it describes capabilities, and you map them to whatever tools you actually have.

The MCP adapter (`invariantis_mcp/`) is optional and separate. It requires an MCP-capable
host and a configured `invariantis` MCP server (see `docs/INSTALLATION.md`).

| Platform | Skill (core methodology) | MCP adapter |
|---|---|---|
| Claude Code | Loads skills from `~/.claude/skills/<name>/SKILL.md`; has file + terminal tools natively. Not tested end-to-end in a live session in this task — protocol-level only (see `docs/COMPATIBILITY.md`). | Supported via `.claude.json`/project `mcpServers` config; not live-tested either. |
| OpenAI Codex | Discovery mechanism confirmed by direct inspection (`~/.codex/skills/<name>/SKILL.md`, same shape as Claude Code's); skill copied there with zero changes. Execution untested — blocked by account quota, not a compatibility failure. See `docs/COMPATIBILITY.md` for detail. | Not tested. |
| Cline | Not tested. Cline has its own custom-instructions and MCP settings mechanism; check its current docs before claiming support. | Not tested. |
| Gemini CLI | Not tested. | Not tested. |

Do not upgrade any row above without actually running the skill in that platform and
recording what you observed — see `docs/COMPATIBILITY.md` for the authoritative version of
this table and the rule for updating it.
