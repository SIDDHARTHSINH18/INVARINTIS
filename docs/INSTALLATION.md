# Installing the INVARIANTIS client

Only Claude Code has been exercised against this package (protocol-level, not inside a
live Claude Code session — see `docs/COMPATIBILITY.md`). Steps below are the general MCP
mechanism; adapt the config location to your assistant.

## Requirements
Python 3.9+ on PATH. No `pip install` — the client is standard-library only.

## Steps
1. Unzip the package, e.g. to `C:\invariantis-v1.0.0-beta.1`.
2. Save your access token to a file only you can read, e.g.
   `C:\Users\<you>\.invariantis\token.txt`. Never paste it into chat or a shared config.
3. Point your assistant's MCP config at the launcher, following
   `mcp_config.example.json`:
   ```json
   {
     "mcpServers": {
       "invariantis": {
         "command": "python",
         "args": ["-I", "C:\\invariantis-v1.0.0-beta.1\\invariantis_mcp_launcher.py"],
         "env": {
           "INVARIANTIS_URL": "https://<service-url-from-administrator>",
           "INVARIANTIS_TOKEN_FILE": "C:\\Users\\<you>\\.invariantis\\token.txt"
         }
       }
     }
   }
   ```
4. Restart the assistant so it picks up the new MCP server.
5. Optional: install the skill by copying `skill/invariantis/` into the assistant's skills
   folder (`~/.claude/skills/invariantis/` for Claude Code). The tools work without it; the
   skill just teaches the assistant how to use and explain them well. `tools/` itself needs
   only Python 3.7+; `scripts/validate_skill.py` is a repo-dev convenience and lives outside
   `skill/invariantis/`, so a copied-out installed skill can't self-validate its own
   structure with it — that's expected, not a bug.

## Verifying it worked
Ask the assistant to "list the INVARIANTIS scenarios". If the tool isn't found, re-check
step 3's config path and restart again. If you get `No access token` or `Access denied`,
re-check step 2 and your token's validity with your administrator.

## Platform-specific configuration
See `docs/COMPATIBILITY.md` for where each supported assistant's MCP config file actually
lives — this document only shows the portable `mcpServers` shape.
