# Phase 3 Validation Sweep (Skill Finalization / GitHub Publication mission)

Four independent review agents ran in parallel, each writing to its own file (no two
touched the same files):

| Reviewer | Scope | Verdict | Report |
|---|---|---|---|
| Architecture & spec compliance | SKILL.md frontmatter, dangling references, vocabulary consistency, tools/mcp boundary, manifest accuracy | **PASS** | `PHASE3_ARCHITECTURE_SPEC_REVIEW.md` |
| Security sweep | Secrets/credentials, personal-data leaks, token handling, `.gitignore` need | **2 must-fix items found** | `PHASE3_PRE_PUBLICATION_SECURITY_SWEEP.md` |
| Benchmark/test accuracy | Re-derive every numeric claim in README/CHANGELOG independently | **1 critical contradiction found** | `PHASE3_BENCHMARK_ACCURACY_REVIEW.md` |
| Documentation/GitHub readiness | Cross-doc consistency, broken links, public-reader sanity check | **Same privacy leak + 2 broken links + missing .gitignore** | `PHASE3_DOCUMENTATION_GITHUB_READINESS_REVIEW.md` |

## Findings and resolution
1. **Privacy leak (security + docs reviewers, independently)**: six root-level personal
   investigation files (`GITHUB_CONTRIBUTION_RECOVERY_PLAN.md`,
   `PROJECT_GIT_RECOVERY_REPORT.md`, `MASTER_PROJECT_HISTORICAL_INVESTIGATION.md`,
   `PROJECT_EVIDENCE_MATRIX.md`, `JUNE_2024_DECEMBER_2026_ENGINEERING_TIMELINE.md`,
   `INVARIANTIS_PHASE_2_AUDIT_REPORT.md`) contained the maintainer's real email, GitHub
   username, and unrelated private-project details. **Fixed**: moved out of the repository
   entirely to `../_private_investigation_notes/` (one level above the publish root), not
   deleted.
2. **Missing `.gitignore`**: added, covering `__pycache__/`, `.pytest_cache/`, venvs, and
   token files.
3. **Benchmark results did not reproduce**: a fresh run gave invariantis accuracy 0.9
   instead of the claimed 1.0, with every `valid_evidence` case misclassified
   `INSUFFICIENT`. Root cause: the dataset generator's "fresh" timestamp was a hardcoded
   constant that had itself gone stale as real time passed since the dataset was first
   built. **Fixed**: `generate_dataset.py` now computes that timestamp at generation time;
   dataset regenerated, benchmark re-run, numbers confirmed to match the original claims
   (1.0 / 0 false accept / 0 false reject / 150/150 exact match). Disclosed in
   `BENCHMARK_RESULTS.md` and `PHASE3_FINAL_STATUS.md`.
4. **Two broken README references** (`templates/execution-report.md` missing its
   `skill/invariantis/` prefix; a citation of `audit/INDEPENDENT_REPLICATION.md`, which
   does not exist because that workstream never completed). **Fixed**: path corrected;
   the replication citation removed and replaced with an honest "did not complete" note.
5. **Two minor stale cross-references in `CLAUDE.md`** (old test count, pre-relicensing
   language) found by the architecture reviewer. **Fixed.**

## Not yet resolved (carried forward, not hidden)
- The independent-replication workstream itself (Phase 3 of the earlier benchmark
  mission) remains incomplete — see `PHASE3_FINAL_STATUS.md`.

All fixes were re-verified: `python -m pytest tests/ -q` → 89 passed;
`python scripts/validate_skill.py` → OK; benchmark re-run → numbers match claims.
