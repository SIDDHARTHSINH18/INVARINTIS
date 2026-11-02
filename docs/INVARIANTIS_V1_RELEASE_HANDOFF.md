# INVARIANTIS V1 Release Handoff — 1.0.0-beta.1

**Date:** 2026-10-22. **Repository:** `C:\Mirage` (not a Git repo; nothing committed or pushed). **Status:** stopped after V1.0 beta preparation, awaiting review.

## Phase 0 audit summary
- Existing assets reused: `engine.runner.execute` (child process plus deadline), independent oracle, `evidence.write_json`/`load_run` (redaction, bounded, no overwrite), `analysis.release_assurance`, evidence schema 0.2.
- **Defects found in CP004/004.1 code (fixed):**
  1. Every fresh evidence record loaded as integrity `MISMATCH`: the hash was computed over a different dict, and the loader hashed its own `_legacy` key. The documented `VERIFIED` path was unreachable.
  2. `python -m engine run` crashed: `release_assurance` was not imported in `engine/suite.py`.
- **Defects found (open):** POSIX process-group kill in `engine/isolated.py`; `_integrity_flag` treats a missing integrity state as OK; MIT `LICENSE` conflicts with closed-source intent.
- Environment: no Git, and no pytest available in either test environment (no package-index access). The MCP SDK is not installed, so MCP was implemented with the standard library.
- Repo-root scratch files from earlier sessions (`fix_auth.py`, `modify_auth.py`, `phase4_audit.py`, `write_*.py`, `sed_script.py`, `verify.py`, `test_cp004_verify.py`) were left untouched.

## What is implemented
| Item | Path |
|---|---|
| Thin MCP client (stdio, 3 tools, schema-validated, stdlib only) | `invariantis_mcp/` |
| Private service (token auth, revocation, rate limits, allowlisted scenarios, tester-scoped evidence, reports, TLS, health check) | `invariantis_service/` |
| Agent skill | `invariantis_client/skill/invariantis/SKILL.md` |
| Tester docs, example config, beta notice | `invariantis_client/` |
| Package builder and verifier | `release/build_invariantis_beta.py` |
| Integration tests (23) | `tests/test_invariantis.py` |
| Docs | `docs/INVARIANTIS_V1_{ARCHITECTURE,SECURITY_REVIEW,WEBTEK_SETUP,RELEASE_HANDOFF,FEEDBACK_TEMPLATE}.md` |
| Engine fixes (3 files; originals in `build/_invariantis_work/backup/engine/`) | `engine/runner.py`, `engine/evidence.py`, `engine/suite.py` |

## What is tested (exact commands and results)
Real pytest was unavailable, so tests ran with a minimal pytest-compatible shim (`build/_invariantis_work/shim/pytest.py`). It supports `raises`, fixtures, `tmp_path`, `monkeypatch`, `parametrize`, and `skip`.

Command per file (run from `C:\Mirage`):
```
SHIM_DESELECT=test_process_deadline_kills_child_and_cleans_up PYTHONPATH=build/_invariantis_work/shim:.:tests python3 build/_invariantis_work/shim/pytest.py tests/<file>
```
| File | Linux, Python 3.13 (cloud copy) | Linux VM on your PC, Python 3.10 (`C:\Mirage`) |
|---|---|---|
| test_adapter | 17 passed | 17 passed |
| test_checkpoint002 | 18 passed, 1 deselected* | 18 passed, 1 deselected* |
| test_checkpoint003 | 34 passed | 34 passed |
| test_checkpoint004 | 10 passed | 10 passed |
| test_evidence_replay | 8 passed (2 failed before the suite.py fix) | 8 passed |
| test_execution | 27 passed | 27 passed |
| test_sdk | 19 passed | 19 passed |
| test_security | 16 passed | 16 passed |
| **test_invariantis (new)** | **23 passed** | **23 passed** |
| **Total** | **172 passed, 0 failed, 1 deselected** | **172 passed, 0 failed, 1 deselected** |

\* `test_process_deadline_kills_child_and_cleans_up` kills the test runner's own process group on Linux (open engine defect 4). It previously passed on Windows according to `.pytest_full2.log`.

New tests cover all 16 required areas: tool discovery (protocol versions 2025-06-18 and 2024-11-05), listing, all 3 scenarios run end-to-end over MCP stdio, invalid scenarios, report schema, auth failures, cross-tester denial, revocation and rotation, rate limits, input validation, tampered-evidence integrity propagation, missing evidence, release decisions, agent-claim-vs-oracle, simulated labeling, redaction, package isolation plus clean install (`python -I` from the extracted zip; `import engine` fails), engine-failure recovery, service-down errors, TLS end-to-end with certificate rejection, non-loopback-without-TLS refusal, and retention.

Package: `python3 release/build_invariantis_beta.py build` → `PACKAGE VERIFY: PASS (12 entries, allowlist-exact, no engine/secrets)`; sha256 `6a1775c39a3947df49a085324845fa7108aa62a1ff67fc974463bf298160b390`. The build is reproducible: both environments produced the same digest.

**Not tested:** native Windows Python 3.14 with real pytest; any real coding assistant (Claude Code, Claude Desktop, Cline, VS Code); a hosted deployment.

## What remains simulated
All three scenarios. The agent is a deterministic fixture, and permission denial and timeout are simulated tool responses. Environment fidelity is reported as `SIMULATED` on every report.

## What the plugin can / cannot do
**Can:** list 3 scenarios, run one on the private service, fetch an evidence-backed report, and explain it via the skill.
**Cannot:** test or upload customer code, accept custom scenarios, establish compatibility of any real system, or work without a service URL and a token.

## How to start the private service / install / connect
See `docs/INVARIANTIS_V1_WEBTEK_SETUP.md`. In short:
```
python -m invariantis_service --config C:\InvariantisData\config.json issue-token webtek-alice
python -m invariantis_service --config C:\InvariantisData\config.json serve
```
Tester: unzip the package, set `INVARIANTIS_URL` and `INVARIANTIS_TOKEN_FILE` in the MCP config, and restart the assistant.

## Source that remains private
`engine/`, `mirage/`, `invariantis_service/`, tests, experiments, fixtures, evidence, research PDFs/PPTXs, and all docs except the feedback template.

## Release artifact
`C:\Mirage\dist\invariantis-v1.0.0-beta.1.zip` (15,265 bytes, 11 files plus manifest). Built locally for inspection only; **not distributed.**

## Rollback and revocation
Revoke: `python -m invariantis_service --config <cfg> revoke-token <tester_id>` (takes effect on the next request). Rollback: stop the service, revoke all tokens, restore the 3 engine files from `build\_invariantis_work\backup\engine\`, and remove the new directories. Details are in the setup doc.

## Remaining deployment blockers
1. No hosted environment, domain, or CA certificate (none approved).
2. No CPU, memory, or disk quotas; isolation is a child process plus temp dir, not a sandbox or container.
3. POSIX process-group kill defect, if the service host is Linux or macOS.
4. MIT `LICENSE` conflicts with the closed-source beta notice; owner decision needed.
5. Must re-run the full suite with real pytest on Windows Python 3.14.
6. Not yet tried in a real coding assistant.
7. Trademark and domain clearance for "INVARIANTIS" pending.

## Housekeeping
Helper files were left in `build/_invariantis_work/`: source tarballs, a duplicate `placeholder_ignore.tgz` (written by mistake), the test shim, and engine backups. One `invariantis_mcp/__pycache__/` was created by test runs. File deletion was not enabled for this session, so they remain. All are safe to delete except `backup/`, which keep for rollback.

## Verdicts
- **ENGINE VALIDATION: PARTIAL PASS.** The regression suite passes and two integrity/CLI defects were fixed. One POSIX deadline defect is open, and validation used a shim rather than real pytest.
- **PLUGIN PACKAGE: PASS.** Allowlist-exact, engine-free, clean-install verified, reproducible.
- **PRIVATE SERVICE SECURITY: PARTIAL PASS.** Auth, isolation between testers, revocation, rate limits, TLS, and integrity gating are verified. Resource quotas and sandboxing are not enforced.
- **WEBTEK BETA READINESS: CONDITIONAL GO.** Ready for a supervised **local or same-network loopback pilot** on the operator's machine. **NO-GO for remote testers** until blockers 1–5 close.

**Next (one bounded task):** run `python -m pytest -q` on Windows, then connect the package to one real assistant (e.g. Claude Code) on the operator's machine and record the result.
