# Changelog

Dates below are grounded in file timestamps and the audit trail in `docs/` and `audit/`;
no earlier history exists or is claimed (see `docs/STATUS.md`, which documents this
directly).

## [Unreleased] — Public release preparation (2026-12-15)
- Relicensed under MIT (previously a private-beta notice forbidding redistribution); see
  `LICENSE` and the updated `BETA_NOTICE.txt`.
- Added `CONTRIBUTING.md`, `SECURITY.md`, this `CHANGELOG.md`, and rewrote `README.md` for
  a public, skill-first audience (previously framed around the private MCP connector
  only).
- `SKILL.md`: added explicit sections on evidence pairing/provenance, malformed/incomplete
  evidence handling, adversarial verification, tool-response validation, protected-path
  restrictions, failure handling/escalation, reproducibility, and a consolidated
  limitations section. Clarified that "pass/fail" language maps onto the existing
  `VERIFIED`/`FAILED` vocabulary rather than introducing a third status vocabulary.

## 2026-12-12 — Phase 3: operational demonstration and benchmark validation
- Built a realistic, isolated demonstration application (`audit/phase3_demo_app/`) with
  real source, tests, config, a real PyPI dependency, build artifacts, and execution
  logs; ran the full INVARIANTIS evidence workflow against it, including a real
  tampering-detection case.
- Built a controlled, 150-case benchmark dataset with independently-established ground
  truth across 10 categories (`audit/benchmark_dataset/`), compared the full pipeline
  against two baseline methods (hash-only, structural-only), and had an independent agent
  replicate the benchmark from scratch.
- Fixed a real regression found while building the dataset: an incomplete evidence record
  (missing field) was being misclassified `INADMISSIBLE` instead of the intended
  `INSUFFICIENT`, because the pairing-consistency check (below) ran before the
  completeness check. The pairing check now only runs once both records are complete.

## 2026-12-12 — Phase 2: operational completion and adversarial testing
- Added `skill/invariantis/tools/` (`evidence.py`, `experiment.py`, `decision.py`,
  `benchmark.py`, `cli.py`): an optional, stdlib-only local accelerator for the
  evidence → verify → classify stages, with its own `ADMISSIBLE`/`INADMISSIBLE`/
  `INSUFFICIENT`/`BLOCKED`/`INCONCLUSIVE` vocabulary, deliberately scoped apart from the
  skill's core `execution_status` table and the MCP adapter's `release_assurance_decision`.
- Found and fixed, via 6 parallel specialist audits plus an independent end-to-end
  tester: unrelated evidence records could be compared as a valid pair (critical fix:
  `run_id`/`scenario_id`/stage pairing check); a string `"false"` value for
  `protected_path_touched` was truthy and produced a wrong decision; several unhandled
  tracebacks instead of the documented clean exit-2 CLI errors; missing CLI help text;
  a cosmetic duplicate-reason bug in `decide()`'s output.
- Test suite grew from 78 to 89 passing tests across this and the following phase.

## 2026-12-10/11 — Phase 1: multi-agent audit and release review
- First full architecture/security/methodology/testing/compatibility audit pass (7
  parallel agents); fixed a stale `MANIFEST.sha256.json` entry and a non-recursive
  scenario glob in `scripts/validate_skill.py`; classified the skill as **INTERNAL
  VALIDATION** (not production-ready — no live remote-engine run had been exercised).

## 1.0.0-beta.1 — Initial private beta
- Thin, stdlib-only MCP client (`invariantis_mcp/`) for three demo scenarios against a
  private reference service, plus the first version of the agent skill
  (`skill/invariantis/`).
