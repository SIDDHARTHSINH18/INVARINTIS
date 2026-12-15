# Release checklist

| Item | Status | Evidence |
|---|---|---|
| Core skill is agent-independent (no mandatory MCP) | [x] | `SKILL.md` core workflow precedes and doesn't gate on the MCP section; `invariantis_mcp` not imported by anything under `skill/invariantis/` |
| All 6 scenarios have real, independently-verified evidence | [x] | `docs/SCENARIO_VALIDATION.md`, this phase's `malformed-tool-response` run |
| Research claims traced to source, no overclaim | [x] | `docs/RESEARCH_MAPPING.md`; grep audit this phase found no unhedged overclaim |
| Full test suite passing | [x] | 47/47, re-run at start and end of every phase |
| `scripts/validate_skill.py` passing | [x] | re-run this phase |
| Claude Code installation verified | [x] | `~/.claude/skills/invariantis/` exists, byte-identical to repo source |
| Codex installation verified | [x] | `~/.codex/skills/invariantis/` exists, byte-identical to repo source |
| Codex execution verified | [ ] | blocked by account quota (resets ~Dec 20, 2026) — **not** claimed working |
| Cline / Gemini CLI | [ ] | no environment available — marked untested, not claimed supported |
| Live remote-service (MCP) integration test | [ ] | no credentials/service reachable from this environment |
| Independent final review, all critical/high findings resolved | see `docs/TASK_TRACKER.md` for verdict | dispatched to a separate context-free agent |
| Proprietary/beta restrictions respected | [x] | `BETA_NOTICE.txt` unchanged; no archive created or distributed this phase; `invariantis_mcp/` and its service remain private, undisclosed beyond what was already public in this repo |
| No destructive git operations | [x] (n/a) | no `.git` exists in this repo |

## What would need to be true to go further than INTERNAL VALIDATION
- **BETA** (cross-platform validated): at least one scenario actually executed successfully
  inside Codex (not just discovery), and at least a basic check in Cline or Gemini CLI.
- **RELEASE CANDIDATE**: the above, plus the `permission-restriction` scenario actually
  achievable on at least one real host (a non-administrator account or container), plus a
  second independent reviewer pass after any fixes from this one.
- **PRODUCTION READY**: live remote-service integration test passing, explicit legal/owner
  sign-off on the proprietary terms for any distribution, and real usage feedback via
  `FEEDBACK_TEMPLATE.md` from more than this one development session.

None of these are satisfied as of this release. See `docs/FINAL_VALIDATION_REPORT.md` for
the decision and its reasoning.
