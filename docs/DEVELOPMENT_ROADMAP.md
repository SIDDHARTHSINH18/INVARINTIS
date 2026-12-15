# Development roadmap

## Done (this phase)
Agent-independent skill (`skill/invariantis/SKILL.md` + `references/` + `scenarios/` +
`templates/`), research grounding (`research-foundation.md`, `RESEARCH_MAPPING.md`), 16 new
tests (47 total passing), `scripts/validate_skill.py`.

## Next (not started, needs real access this task didn't have)
1. Run the skill inside at least one live coding-assistant session (Claude Code first) and
   update `docs/COMPATIBILITY.md` from "not tested" to a real result.
2. Pick up one candidate scenario from `scenario-design.md`'s "not yet written up" list,
   against a real target, with a real capability set — don't write it speculatively.
3. If `MIRAGE_Volume_2_Research_Paper.pdf` adds methodology not already captured, extend
   `RESEARCH_MAPPING.md`.
4. Re-run `independent-code-reviewer`'s checklist after any of the above lands.

## Explicitly out of scope
Building a new MCP server; making the remote INVARIANTIS service mandatory; auditing or
modifying the actual MIRAGE engine at `C:\Mirage` (different project, not this repo).
