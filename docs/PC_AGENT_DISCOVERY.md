# PC-wide AI coding agent discovery (read-only inventory)

Checked 2026-12-10. Method: `command -v`/version checks for real executables, directory
checks only treated as *supporting* evidence, never as proof of installation on their own,
per this phase's own rule.

| Agent | Executable found | Version | Config/skill location | Verdict |
|---|---|---|---|---|
| Claude Code | `/c/Users/SV/.local/bin/claude` | 2.1.330 | `~/.claude/skills/<name>/SKILL.md` | **Installed and running** (this session is Claude Code itself) |
| Claude Code (VS Code ext.) | `anthropic.claude-code` extension present (two versions: 2.1.310, 2.1.330) in VS Code's extensions dir | matches above | same skill path | **Installed** (VS Code integration) |
| OpenAI Codex | `/c/Users/SV/AppData/Roaming/npm/codex` (npm global package `@openai/codex@0.163.0`) | codex-cli 0.163.0 | `~/.codex/skills/<name>/SKILL.md` | **Installed, authenticated, quota-blocked** (unchanged since Phase 4/5) |
| Cline | **No executable found anywhere** (not in PATH, not under `AppData/Local/Programs`, not under `C:\Program Files`, no Start Menu shortcut) — but `C:\Users\SV\AppData\Local\Cline\skills\` **does exist** with a stale `invariantis/SKILL.md` copy (see `docs/SKILL_INSTALLATION_AUDIT.md`) and a VS Code extensions subfolder with nothing in it | n/a | `AppData\Local\Cline\skills\<name>\SKILL.md` (directory format only, app not verified) | **NOT installed** — directory presence alone does not establish this, per this phase's own instruction; treated as leftover/orphaned data, not a live application |
| Gemini CLI | Not found (`command -v gemini` → not found; no npm package; no local-bin entry) | — | — | **Not installed** |
| Cursor | Not found (no executable, no `AppData/Local/Programs/cursor`) | — | — | **Not installed** |
| Windsurf | Not found | — | — | **Not installed** |
| Aider | Not found (`pip show aider-chat` → not found) | — | — | **Not installed** |
| VS Code (host editor, not an AI agent itself) | `/c/Users/SV/AppData/Local/Programs/Microsoft VS Code/bin/code` | 1.147.0 | n/a | Installed; only AI-relevant extension present is Claude Code's own |

## Evidence commands used
```
command -v claude / codex / gemini / cursor / windsurf / aider
claude --version / codex --version / code --version
npm ls -g --depth=0
code --list-extensions
find ... -iname "*cline*" / "*cursor*" / "*gemini*" across Program Files, AppData/Local/Programs, .local/bin, Start Menu
pip show aider-chat
```

## Conclusion
Two agents are genuinely installed and usable on this PC: **Claude Code** and **OpenAI
Codex**. Cline, Gemini CLI, Cursor, Windsurf, and Aider are not installed, despite one
leftover directory (`AppData\Local\Cline\skills\`) that might otherwise look like evidence
of a Cline install — investigated separately in `docs/SKILL_INSTALLATION_AUDIT.md` and not
treated as installation evidence, per this phase's explicit instruction not to assume
installation from a directory's mere existence.
