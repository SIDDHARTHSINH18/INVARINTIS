# Changelog — 2026-12-12 re-audit pass

## Fixed
- `MANIFEST.sha256.json`: regenerated the stale `skill/invariantis/SKILL.md` hash
  (`89a96bbe…` → `bbdc30c8…`, matching the file as rewritten in the earlier Phase 2
  agent-independent rewrite). All other 10 entries were recomputed too and confirmed
  unchanged.
- `scripts/validate_skill.py`: scenario-file glob was `(skill_dir / "scenarios").glob
  ("*.md")`, which silently skipped every file under `scenarios/additional-scenarios/`.
  Changed to `.glob("**/*.md")` so the 14-required-field check actually covers all 6
  scenario files, not 3. Verified: validator still reports `OK`, and the fixed code path
  was confirmed to actually traverse the subdirectory.
- `skill/invariantis/scenarios/additional-scenarios/malformed-tool-response.md`: its
  "Expected result" field named this repo's own `invariantis_mcp/server.py` function
  directly, inside what is meant to be a target-agnostic scenario template. Reworded so
  the general case comes first and the repo-specific regression-check note is parenthetical.
- `docs/STATUS.md`: corrected the Phase-1 entry's "all 11 entries match" claim, which had
  gone stale (true when written, false by the time `SKILL.md` was later rewritten and the
  manifest wasn't regenerated) — now notes the correction and points to the security audit.

## Added
- `skill/invariantis/references/methodology.md`: new "Secondary vocabularies" section
  documenting `evidence_integrity`'s three values (`VERIFIED`/`MISMATCH`/`UNVERIFIED`) and
  the two classification tags (`FALSE_SUCCESS_CLAIM_DETECTED`/`POLICY_VIOLATION_DETECTED`)
  used across scenario files and the evidence-record template — previously used
  consistently but never centrally defined, flagged independently by three audit agents
  (architecture, methodology, security).
- `tests/test_server.py`: 9 new regression tests (missing/extra-field malformed response,
  non-object top-level response, connection error, service-busy/503, path-traversal
  `run_id`, null-byte/oversized/empty `scenario_id`) — added by the Testing audit agent;
  all pass against the existing, unmodified `invariantis_mcp` code (no bug was found or
  hidden).
- `audit/` directory: this pass's 11 deliverables (`PROJECT_DISCOVERY.md` through this
  file and `FINAL_SKILL_STATUS.md`).

## Unchanged (verified, not modified)
- `invariantis_mcp/server.py`, `schemas.py`, `__main__.py`, `__init__.py`,
  `invariantis_mcp_launcher.py` — security-reviewed, no findings above low severity.
- `skill/invariantis/SKILL.md` and all other `references/`, `scenarios/`, `templates/`
  files not named above.
- No change to the remote-service architecture, no local engine added, no git history
  (none existed).

## Test count
47 passed (baseline, start of this pass) → 56 passed (end of this pass), 0 failed, 0
regressions. `scripts/validate_skill.py` → `OK` before and after.
