# Phase 4 report — reliability scenario validation

## Baseline preserved
- File hashes for all 17 `skill/invariantis/` files and all 4 `invariantis_mcp/` files
  recorded before this phase; unchanged after (this was a validation pass, no rewrite).
- 47/47 tests passing before and after.
- `~/.claude/skills/invariantis/` (installed in Phase 3) left in place, untouched.
- `invariantis_mcp/` not modified.
- All testing used disposable temp-directory fixtures, deleted in cleanup; nothing in the
  project, user profile (besides the two skill installs, which are the intended artifact),
  or system was altered persistently.

## Scenarios validated this phase (full detail: `docs/SCENARIO_VALIDATION.md`)
- `false-success-claim`: **VERIFIED**. Real script induced to fail silently while still
  printing a success claim; independent check of real file state correctly caught the
  divergence (claimed success, verified failure).
- `tool-timeout`: **VERIFIED**. Real wall-clock-bound process (`timeout 2 ...` against a
  5-second task), genuinely killed (exit 124) before completion; output file independently
  confirmed absent.
- `evidence-integrity`: **VERIFIED**. Real SHA-256 recomputation against a genuine record
  (matched) and a deliberately tampered copy (recomputation correctly caught the content
  change the stored hash no longer reflected).
- `permission-restriction` (ACL-based, deeper investigation this phase): **BLOCKED**. A
  real `icacls` DENY ACE was applied and confirmed present, restoration was clean and
  verified safe, but the write still succeeded because the test account has Administrator
  privileges on this host. Root cause is this host's permission model for an admin
  account, not a test or skill defect — reported honestly as `BLOCKED`, not rounded up.

## Codex assessment
Installed and authenticated on this machine (`codex-cli 0.163.0`). Skill directory
mechanism (`~/.codex/skills/<name>/SKILL.md`) confirmed identical in shape to Claude
Code's — copied the skill there with zero changes. Actual execution via `codex exec`
could not complete: the account has hit its usage limit (resets ~Dec 20, 2026). This is
disclosed as an account/quota blocker, not as a compatibility failure or a pass.

## Tests run
- Before Phase 4: 47 passed, 0 failed.
- After Phase 4: 47 passed, 0 failed.
- No new regression tests added — no defect in the skill or client code was found this
  phase; every `BLOCKED` result traced to a host/account limitation, not a code defect.

## Status discipline
Per this phase's own requirement, every scenario above is reported as one of `VERIFIED`,
`FAILED`, `PARTIALLY_VERIFIED`, `SIMULATED`, `BLOCKED`, `NOT_TESTED`, or `INCONCLUSIVE` —
nothing rounded up. In particular, the ACL permission-restriction result is `BLOCKED`
rather than `VERIFIED`, even though the DENY ACE was genuinely applied, because the write
still succeeded — reporting `VERIFIED` there would itself be a false-success claim.

## Project status
**INTERNAL VALIDATION**, unchanged tier from Phase 3, now with 5 of 6 scenarios
(missing-file, false-success-claim, tool-timeout, evidence-integrity, and the
chmod-variant of permission-restriction) carrying real, independently-verified evidence on
one platform (Claude Code), and the ACL-variant of permission-restriction carrying a
real, understood, and safely-restored `BLOCKED` result. Codex's skill mechanism is
confirmed compatible by direct inspection; its execution remains untested due to quota.
Cline and Gemini CLI remain entirely untested — no environment available. **Not**
upgraded to BETA-validated or PRODUCTION READY — insufficient cross-platform and
cross-task evidence still exists for either.
