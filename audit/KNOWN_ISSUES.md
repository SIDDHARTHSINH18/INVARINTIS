# Known issues (2026-12-12 re-audit)

Fixed this pass (see `CHANGELOG.md` for the diff-level detail):
- Stale `MANIFEST.sha256.json` entry for `skill/invariantis/SKILL.md`.
- `scripts/validate_skill.py`'s scenario glob missed `scenarios/additional-scenarios/`.
- Repo-specific sentence leaked into the target-agnostic `malformed-tool-response.md`.
- Undocumented secondary vocabulary (`evidence_integrity` values, classification tags).
- `docs/STATUS.md`'s now-false "all 11 entries match" claim.

Open — deliberately not fixed this pass (judged lower value/higher risk than the items
above, or requiring a decision this pass isn't authorized to make unprompted):

1. **`false-success-claim.md` reproducibility** (Methodology audit, principle 5) — its
   preconditions/cleanup are thinner than the other 5 scenario files; a different agent on
   a different machine would need to infer more than the file states. Low severity: the
   scenario was exercised successfully in this pass's workflow audit. Recommended fix:
   tighten preconditions/cleanup to match the other scenarios' specificity.
2. **`evidence-record.json` has no per-run timestamp/command field** (Methodology audit,
   principle 6) — provenance timing lives only in `experiment-manifest.json`'s single
   experiment-level `created_at`. Recommended fix: add a `timestamp` (and optionally
   `command`) field to the evidence-record template; left undone because it would change
   a template consumers may already parse by fixed shape, and no test currently enumerates
   its required fields the way `test_scenarios.py` does for scenario files — that should be
   added first.
3. **`invariantis_mcp/schemas.py`'s `INTEGRITY` enum is declared but never wired into any
   OUTPUT_SCHEMA** (Security audit, low; Testing audit, independently noticed the same
   gap) — `GET_REPORT_OUTPUT.evidence_integrity_state` currently accepts an unconstrained
   `{"type": "object"}` for several fields (`evidence_integrity`,
   `environment_fidelity.classification`, `execution_conditions`, `reproduction`,
   `test_identity`), so a structurally-valid remote response could assert arbitrary
   content there. Not exploitable locally (there is no local engine to attack), and the
   remote service's actual output shape was never observed from this environment, so
   tightening the schema without that reference risks rejecting a legitimate future
   response. Recommended fix: capture one real response from the remote service (requires
   working credentials, which this environment doesn't have) before constraining the enum.
4. **Codex live execution** — this pass's compatibility audit found a different blocker
   (`model_not_found`) than the previous phase's documented quota block; neither was
   resolved. Codex discovery/install remains byte-identical and confirmed; execution
   remains genuinely untested end-to-end.
5. **Cline and Gemini CLI** — still not installed on this machine; compatibility remains
   "Not tested," not claimed otherwise.
6. **The remote INVARIANTIS/MIRAGE engine itself** — never contacted from this
   environment in any phase, this pass included. Out of scope per this task's own brief
   (separate project, `C:\Mirage`) and no credentials are available here regardless.
7. **`permission-restriction` scenario** — has never produced a real non-`BLOCKED` result
   on any host tested across any phase (current account has Administrator rights, which
   bypasses both `chmod` and Windows ACL DENY tests). Not retested this pass per the same
   constraint; a non-administrator account or isolated container would be required and
   creating one is outside this task's unprompted-action scope.
