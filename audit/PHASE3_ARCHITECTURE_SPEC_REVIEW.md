# Phase 3 — Agent Skills Spec Compliance & Architecture Review

Scope: `skill/invariantis/SKILL.md`, its referenced files, `skill/invariantis/tools/*.py`,
`invariantis_mcp/*.py`, `MANIFEST.sha256.json`. Read-only review, no files modified.

## 1. Frontmatter
`skill/invariantis/SKILL.md` lines 1-4:
```
name: invariantis
description: Use when asked to reliability-test an agent, workflow or project — ... (447 chars)
```
- `name` matches the skill directory (`skill/invariantis/`) — valid.
- `description` leads with trigger conditions ("Use when asked to..."), lists concrete
  scenarios (baseline/variant design, independent verification, failure classification,
  environment-divergence explanation), and explicitly scopes out what it is not ("an
  INVARIANTIS MCP connection is an optional add-on, never required"). This is specific
  enough to avoid over-firing on generic "test my code" requests while still covering the
  stated use cases. 447 characters — within normal frontmatter description budgets.
- PASS.

## 2. Referenced-file existence check
All files SKILL.md references were checked against disk:

| Reference | Path | Exists |
|---|---|---|
| research-foundation.md | `skill/invariantis/references/research-foundation.md` | yes |
| execution-workflow.md | `skill/invariantis/references/execution-workflow.md` | yes |
| verification-patterns.md | `skill/invariantis/references/verification-patterns.md` | yes |
| methodology.md | `skill/invariantis/references/methodology.md` | yes |
| evidence-format.md | `skill/invariantis/references/evidence-format.md` | yes |
| scenario-design.md | `skill/invariantis/references/scenario-design.md` | yes |
| platform-compatibility.md | `skill/invariantis/references/platform-compatibility.md` | yes |
| scenarios/permission-restriction.md | yes |
| scenarios/tool-timeout.md | yes |
| scenarios/false-success-claim.md | yes |
| scenarios/additional-scenarios/missing-file.md | yes |
| scenarios/additional-scenarios/malformed-tool-response.md | yes |
| scenarios/additional-scenarios/evidence-integrity.md | yes |
| templates/execution-report.md | yes |
| templates/experiment-manifest.json | yes |
| templates/evidence-record.json | yes |
| tools/ (cli, build-evidence/verify-evidence/compare/decide) | `skill/invariantis/tools/cli.py`, `evidence.py`, `decision.py`, `experiment.py`, `benchmark.py`, `__init__.py` | yes |
| docs/INSTALLATION.md, docs/SKILL_USAGE.md | `docs/INSTALLATION.md`, `docs/SKILL_USAGE.md` | yes |

No dangling references found. All `scenarios/additional-scenarios/*.md` files named in
the text (missing-file, malformed-tool-response, evidence-integrity) are present.

## 3. Internal consistency
- Status vocabularies: SKILL.md carefully keeps three vocabularies distinct and says so
  explicitly — the 7-value `execution_status` table (lines 113-122: VERIFIED, FAILED,
  PARTIALLY_VERIFIED, SIMULATED, BLOCKED, NOT_TESTED, INCONCLUSIVE), the optional
  `tools/` module's evidence-admissibility vocabulary (ADMISSIBLE/INADMISSIBLE/
  INSUFFICIENT/BLOCKED/INCONCLUSIVE), and the MCP adapter's
  `release_assurance_decision` enum. Line 121-122 explicitly forbids introducing a third
  ad hoc vocabulary. `skill/invariantis/tools/decision.py` lines 1-16 mirror this same
  boundary in code comments, and do not actually import or reference
  `invariantis_mcp` — the mention of `invariantis_mcp/schemas.py` there is prose, not an
  import. No contradiction found; the three vocabularies overlap in value names
  (BLOCKED, INCONCLUSIVE appear in two of the three) but the spec is explicit that these
  are deliberately-named-the-same-but-scoped-differently, not a bleed.
- "Required" vs "optional" language: `tools/` (lines 139-154) and the MCP adapter (lines
  156-164) are each introduced as "Optional:" and consistently described as convenience
  accelerators, never gated as required; no section later contradicts this by calling
  either one mandatory. The capability table (lines 40-49) is the only place framed as
  "needs," and it is framed per-capability with graceful degradation ("If missing" column
  for each), not as a blanket requirement.
- No contradiction found between SKILL.md and the project-level `CLAUDE.md` constraint
  that INVARIANTIS "never requires MCP or the private remote service" — SKILL.md repeats
  this in multiple places (lines 3, 160-164, 175-176).

## 4. Architecture boundary (skill `tools/` vs `invariantis_mcp/`)
- `grep -rn "invariantis_mcp" skill/invariantis/tools/` → one hit, a comment in
  `decision.py` lines 6-10 explaining *why* the two vocabularies are different; no
  `import` statement, no runtime dependency.
- `grep -rn "skill.invariantis|skill/invariantis|tools\." invariantis_mcp/*.py` → one
  hit, `invariantis_mcp/server.py:210` (`tools.append(d)`), which is an unrelated local
  variable named `tools` (a list being built for an MCP tool-list response), not a
  reference to `skill/invariantis/tools/`.
- Confirmed by reading both modules: `skill/invariantis/tools/*.py` (cli.py, evidence.py,
  decision.py, experiment.py, benchmark.py) only hash, compare, and classify evidence the
  host agent already produced — none of them execute a task under test or talk to a
  network service. `invariantis_mcp/*.py` only implements an MCP client/server shim
  around the private remote service and does not reimplement any
  evidence/hashing/decision logic of its own (it imports its own `schemas.py`, not
  `skill/invariantis/tools/`).
- No cross-dependency in either direction. Neither module runs the task under test
  itself. Neither invents a competing evidence engine. The MCP adapter is optional code
  path only (SKILL.md lines 156-164, CLAUDE.md). PASS.

## 5. MANIFEST.sha256.json accuracy
Recomputed SHA-256 for all 11 files listed in `MANIFEST.sha256.json` against the files
currently on disk. All 11 hashes matched exactly:
`BETA_NOTICE.txt`, `FEEDBACK_TEMPLATE.md`, `README.md`, `SCENARIOS.md`,
`invariantis_mcp/__init__.py`, `invariantis_mcp/__main__.py`, `invariantis_mcp/schemas.py`,
`invariantis_mcp/server.py`, `invariantis_mcp_launcher.py`, `mcp_config.example.json`,
`skill/invariantis/SKILL.md`. PASS — manifest is currently accurate.

(Note: the manifest only covers these 11 files, not the full `references/`, `scenarios/`,
`templates/`, or `tools/` trees — that's a scope observation, not an inaccuracy.)

## 6. Automated checks
```
$ python scripts/validate_skill.py
OK: C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1\skill\invariantis looks structurally valid.
(exit 0)

$ python -m pytest tests/ -q
........................................................................ [ 80%]
.................                                                        [100%]
89 passed in 0.75s
```
Both commands pass cleanly.

## Minor, non-blocking observations (not defects in SKILL.md itself)
- `CLAUDE.md` states "87 passing as of Phase 2" — the suite currently reports 89 passed.
  Stale count in project memory, not a SKILL.md issue; harmless but worth updating before
  release so reviewers don't think tests regressed.
- `CLAUDE.md` describes `BETA_NOTICE.txt` as "proprietary beta, no
  redistribution/publishing/reverse engineering of the client/service" — but the current
  `BETA_NOTICE.txt` on disk says that restriction "is lifted as of this release" and the
  project is now MIT-licensed (only the private MIRAGE *service* connection remains
  token-gated). This is a stale instruction in `CLAUDE.md` versus the current
  `BETA_NOTICE.txt`, not a conflict inside SKILL.md, but directly relevant to "preparing
  for public GitHub release" — confirm `CLAUDE.md` is updated (or removed from what
  ships) so it doesn't contradict the license the repo is actually released under.

## Verdict
**PASS.** Frontmatter is valid and specific. No dangling file references. No internal
contradictions in SKILL.md's status vocabulary or required/optional framing. The
architecture boundary between `skill/invariantis/tools/` and `invariantis_mcp/` holds —
no cross-dependency, no competing evidence engine, no mandatory remote dependency.
`MANIFEST.sha256.json` is accurate for the 11 files it covers. `validate_skill.py` and
the full `pytest` suite (89 tests) both pass. Two stale-documentation notes above (test
count, beta/license language in `CLAUDE.md`) are worth a cleanup pass before public
release but are not SKILL.md defects.
