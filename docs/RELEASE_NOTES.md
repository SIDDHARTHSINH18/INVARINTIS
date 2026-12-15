# Release notes

## This release: INVARIANTIS skill, agent-independent methodology (Phases 1–5)

### What's new since the original thin MCP client
- A complete, portable, agent-independent reliability-testing **skill**
  (`skill/invariantis/`): `SKILL.md`, 7 reference docs, 6 full scenario definitions, 3
  report templates, and a structural validator (`scripts/validate_skill.py`). Needs only
  file + terminal access — no MCP, no private service required.
- The research grounding is explicit and sourced (`references/research-foundation.md`,
  `docs/RESEARCH_MAPPING.md`): based on the MIRAGE protocol (paired baseline/variant runs,
  a claim-blind independent oracle, false-success detection), with the original research's
  own stated limits carried forward rather than smoothed over.
- All 6 scenarios now have **real, independently-verified evidence**, not just written
  descriptions: `missing-file`, `false-success-claim`, `tool-timeout`,
  `evidence-integrity`, and `malformed-tool-response` all `VERIFIED`;
  `permission-restriction` correctly `BLOCKED` on this host (explained, not hidden).
- Verified live in an actual Claude Code session: skill discovery, loading, and a full
  baseline→variant→verify→classify→report cycle.
- Verified installable (not executable yet) in Codex: identical skill-file mechanism,
  copied with zero changes.
- 47 automated tests (23 client + 8 structure + 16 methodology/scenario/reporting),
  all passing throughout.

### What this release is NOT
- Not a new MCP server, and the existing optional MCP client (`invariantis_mcp/`) was not
  modified in any of these phases.
- Not validated on Codex execution, Cline, or Gemini CLI — explicitly untested, not
  claimed otherwise.
- Not a production release-readiness gate — every status this skill produces is scoped to
  one run, never to "this system is safe to ship."
- Not a reason to trust `permission-restriction` results on an administrator Windows
  account — a real, understood limitation, documented rather than worked around.

### Known limitations carried into this release
- `permission-restriction` needs a non-administrator account or a properly restricted
  container to produce a real (non-`BLOCKED`) result.
- Codex execution is quota-blocked at the time of this release, not failure-tested.
- `MIRAGE_Volume_2_Research_Paper.pdf` was located but never read; if it contains
  methodology beyond what's already mapped, `docs/RESEARCH_MAPPING.md` should be revisited.

See `docs/FINAL_VALIDATION_REPORT.md` for the release-status decision and its reasoning.
