# Phase 3: Documentation & GitHub Publication Readiness Review

Read-only review. No files were created/modified except this report.

## 1. Internal consistency of the 6 core docs
README.md, CONTRIBUTING.md, SECURITY.md, LICENSE, CHANGELOG.md, BETA_NOTICE.txt are
internally consistent:
- All agree: MIT-licensed, skill-first, MCP adapter optional and talks to a private
  "MIRAGE" reference service that stays access-gated (BETA_NOTICE.txt correctly states the
  client code itself is open and the restriction lifted; only the *service* stays private).
- CHANGELOG.md's "[Unreleased]" entry accurately describes the relicensing and rewrite that
  BETA_NOTICE.txt and LICENSE reflect.
- No leftover "no redistribution" or "proprietary beta" language survives outside
  BETA_NOTICE.txt's own historical note ("Prior versions... that restriction is lifted").
- Tone is appropriate for a public repo; mentions of the still-private MIRAGE service are
  fine per the task brief.

No contradictions found among these 6 files.

## 2. Broken references found in the 6 core files
- **README.md** links `templates/execution-report.md` — this file does **not** exist at
  that path. The real file is at `skill/invariantis/templates/execution-report.md`. Broken
  link for a public reader.
- **README.md** cites `audit/INDEPENDENT_REPLICATION.md` as containing "an independent
  replication of this exact benchmark" — **this file does not exist anywhere in the repo**
  (confirmed via recursive search). This is a factual claim pointing to a nonexistent
  artifact, not just a bad relative path.

All other paths/links checked in the 6 files resolve correctly: `docs/INSTALLATION.md`,
`audit/OPERATIONAL_DEMONSTRATION.md`, `audit/demo_project/REPRODUCTION.md`, `SCENARIOS.md`,
`skill/invariantis/scenarios/`, `FEEDBACK_TEMPLATE.md`, `audit/BENCHMARK_PROTOCOL.md`,
`audit/BENCHMARK_DATASET.md`, `audit/BENCHMARK_RESULTS.md`, `audit/STATISTICAL_ANALYSIS.md`,
`docs/COMPATIBILITY.md`, `docs/STATUS.md`, `audit/FINAL_PHASE2_STATUS.md`,
`docs/ARCHITECTURE.md`, `scripts/validate_skill.py`, `invariantis_mcp/`,
`mcp_config.example.json`, `docs/RESEARCH_MAPPING.md`, `audit/SECURITY_TEST_REPORT.md`,
`skill/invariantis/tools/experiment.py`, `skill/invariantis/references/research-foundation.md`,
`CLAUDE.md`, `docs/ARCHITECTURE.md` (from CONTRIBUTING.md), `audit/` generally.

## 3. README claims vs. docs/COMPATIBILITY.md and docs/STATUS.md
Consistent, not overstated:
- README "Supported agents": "Only Claude Code has been exercised end-to-end... this
  project does not claim universal agent support." COMPATIBILITY.md confirms Claude Code
  skill status is actually "**Not tested in a live session**" at the protocol/structural
  level per that file's own table header date (2026-12-10) — but STATUS.md's later Phase 3
  update says the skill *was* installed and exercised live in a real Claude Code session
  with a real VERIFIED scenario run. These two docs/ files are slightly out of sync with
  each other (COMPATIBILITY.md's table looks stale relative to STATUS.md's later phases),
  but README's own wording ("exercised end-to-end") matches the more complete and more
  recent STATUS.md account, so README itself is not contradicted or overstated — if
  anything README undersells vs. the newest internal status. Not a public-facing bug, but
  worth noting docs/COMPATIBILITY.md's table has not been refreshed to match STATUS.md's
  later phases.
- README "Known limitations" (private service mostly BLOCKED without credentials, other
  agents untested, synthetic benchmark) is fully consistent with and a fair compression of
  STATUS.md's much longer "Release status" section (INTERNAL VALIDATION, not BETA/RELEASE
  CANDIDATE/PRODUCTION READY).

No overstatement found; README is, if anything, conservative relative to the full STATUS.md.

## 4. First-time-reader ("public GitHub visitor") test of README.md
Mostly passes. Specific friction points for someone with no prior context:
- The project's own internal release-status label (STATUS.md's "INTERNAL VALIDATION", not
  BETA, not RELEASE CANDIDATE) is never surfaced in README at all, even though the repo
  name/tag is literally `v1.0.0-beta.1`. A new visitor has no way to know from README alone
  that the maintainer's own audit classifies this below "beta" maturity internally. Minor,
  but it's the kind of gap a careful outside reader would notice and could read as
  inconsistent versioning.
- The two broken links in Section 2 above (`templates/execution-report.md`,
  `audit/INDEPENDENT_REPLICATION.md`) are exactly the kind of thing that breaks trust for a
  first-time visitor who clicks through.
- Otherwise the README is honest, appropriately hedged ("not a production performance
  claim", "do not quote this number outside that context"), explains what the project
  actually is up front, and does not oversell. The private MIRAGE service is explained
  clearly enough that a newcomer understands what is and isn't included.

## 5. Git / remote state
Ran `git status` and `git remote -v` from the repository root:
```
fatal: not a git repository (or any of the parent directories): .git
```
for both commands. **Confirmed: no `.git` directory exists, and consequently no remote is
configured.** This matches CLAUDE.md's own statement ("No git repository exists here.
Don't assume commit history.") This project has genuinely never been `git init`'d; the
upcoming init/first-push will be the real first commit.

## 6. Missing for a professional public release (not created, just listed)
- **`.gitignore`** — none exists (confirmed, no `.gitignore` at repo root). Needed before
  first commit, at minimum for `__pycache__/`, `.pytest_cache/`, `*.pyc`, and any local
  `INVARIANTIS_TOKEN_FILE` / `.env`-style secret file the MCP client's docs mention.
- **Fix the two broken README references** (Section 2) before publishing.
- **Root-level documents that look like private investigation/audit material, not public
  project docs**, currently sitting at the repository root where they'll be the first
  things a GitHub visitor sees in the file listing:
  - `GITHUB_CONTRIBUTION_RECOVERY_PLAN.md` and `PROJECT_GIT_RECOVERY_REPORT.md` — contain
    the maintainer's **personal email address** (`siddharthsinhjvaghela@gmail.com`), GitHub
    username, and a table of **unrelated personal/other projects** (MeritOS, QResolve,
    ENMA-LM, WhitePolar, Qfix, Qorvia, TrackVerse, Druvie) with their local file-system
    paths. This is private operational material, not INVARIANTIS documentation, and
    exposes personal/contact info plus unrelated project details that have no place in a
    public open-source repo. **Recommend removing or relocating out of the published repo
    before going public**, not just leaving it be.
  - `INVARIANTIS_PHASE_2_AUDIT_REPORT.md`, `JUNE_2024_DECEMBER_2026_ENGINEERING_TIMELINE.md`,
    `MASTER_PROJECT_HISTORICAL_INVESTIGATION.md`, `PROJECT_EVIDENCE_MATRIX.md` — these read
    as internal audit-trail/history documents (consistent with the audit trail CHANGELOG.md
    references as living "in `docs/` and `audit/`"), yet they sit at the **repo root**
    rather than under `audit/` or `docs/` where CHANGELOG.md and CLAUDE.md say the audit
    trail lives. Worth moving into `audit/` for a clean root listing, and worth a pass to
    confirm none of them also leak personal details the way the two recovery files above
    do (not fully content-audited here; flagged for the same treatment).
- **No repository description / topics** — can't be set until the GitHub repo is created;
  flag for whoever does the `gh repo create` / web UI step.
- **No CI / status badge** — `tests/` exists with a real pytest suite but there's no GitHub
  Actions workflow (`.github/workflows/`) and no badge in README. Not required, but
  conventional for a public repo with a real test suite.
- **No `CODE_OF_CONDUCT.md`** — conventional for public open-source repos, absent here;
  optional but commonly expected.
- **No issue/PR templates** (`.github/ISSUE_TEMPLATE/`, `.github/PULL_REQUEST_TEMPLATE.md`)
  — CONTRIBUTING.md references "open an issue" / "open a pull request" without any
  template scaffolding.

## Verdict
Core 6 docs are internally consistent, honestly hedged, and not overselling — good shape.
Before publishing: fix the 2 broken README links, add a `.gitignore`, and — most
importantly — remove/relocate the root-level files that leak a personal email address and
unrelated personal-project details (`GITHUB_CONTRIBUTION_RECOVERY_PLAN.md`,
`PROJECT_GIT_RECOVERY_REPORT.md`, and review the other root-level history docs the same
way). Everything else listed in Section 6 is conventional polish, not a blocker.
