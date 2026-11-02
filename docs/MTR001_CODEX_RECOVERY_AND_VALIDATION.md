# MTR-001 Codex recovery and validation

Date: 2026-11-02 (Asia/Calcutta). Repository: `C:\Mirage`.

**Overall acceptance: PARTIAL PASS — all executed software checks pass; two platform-dependent security checks remain unverified and real execution is blocked.**
**Sprint 1.5 real execution: NO-GO / BLOCKED — local Docker daemon unavailable.**
All experimental classifications validated here concern synthetic fixtures. No real AI-agent reliability failure or deployment-induced causal effect has been demonstrated.

Status labels used below: **IMPLEMENTED**, **STATICALLY REVIEWED**, **RUNTIME VERIFIED**, **BLOCKED**.

## 1. Initial state

**RUNTIME VERIFIED:** The mission's repository exists at `C:\Mirage`. The chat's working directory, `C:\invariantis-v1.0.0-beta.1`, contains a separate client distribution and was not edited. `git status --short` and `git log -5 --oneline` both exited 128: this is not a Git repository. There is no clean Git baseline, tracked diff, or Git local history to restore. Existing recovery copies were inspected rather than restored.

Read `AGENTS.md`, project state, decisions, PRD, relevant TRD/architecture sections, Sprint 1.1 evidence audit, Sprint 1.4 accuracy report, frozen manifest, coordinator, classifiers, evidence code, MCP/service code, registry, and relevant tests. Prior reports describe coordinator functions that are absent from the actual truncated coordinator; those reports are not execution proof.

Installed runtime: Python 3.14.7, pytest 9.1.1. No dependencies were installed.

Initial regression command: `python -m pytest tests -ra`.
Actual result: **185 passed, 4 failed, 2 skipped, 13 warnings; exit 1**.
The four pre-existing failures were:

- `test_mcp_tool_discovery_and_versions`: expected three tools although four were advertised.
- `test_valid_runs_all_scenarios_via_mcp`: schema validator returned `True` rather than the validated object.
- `test_input_validation`: production callers passed value/schema, but validator interpreted schema/value, allowing missing arguments through to a `KeyError`.
- `test_schema_validator_rejects_bad_output`: incomplete output was accepted.

## 2. Backups and hashes

**RUNTIME VERIFIED:** Originals were copied before modification to `.recovery/codex-20261102-190139/`. `original-sha256.json` records all eleven backed-up paths, backup names where different, and SHA-256 digests. All eleven backup digests were recomputed and matched. No existing recovery copy was overwritten.

Important original hashes:

| Original file | SHA-256 |
|---|---|
| `sprint13_negative_control.py` | `6d910aff616b69a62af202a46de59f65010ab9b757d5096f8ce760ef8584915c` |
| `tests/test_sprint142_classification.py` | `6bfa28453f7676305ca8ccaded393948b14b834b1c5268798a5628bb63846b0e` |
| `mtr_sprint1_coordinator.py` | `ae1b3a5e77030535dd339e3b8e80e2637b53f5563343cd0268cbe170b8d47a00` |
| Frozen `task_manifests/v1/sprint1_task.json` | `617bc9ac67de052037a66cf8d263c1cac94a2654626dbf67d7302420431aa0f0` |

The frozen manifest retains this exact byte hash after recovery. Its contents were not edited. Root research PDFs/PPTXs and historical evidence were not edited or deleted. New standalone evidence uses unique directories and exclusive file creation.

## 3. Actual syntax findings and Gate 1

**RUNTIME VERIFIED:** The current main module compiled and imported before source edits. The reported historical errors were therefore not present in the starting active file. No Unicode stripping or annotation removal was necessary.

Archived copies demonstrate actual structural damage:

| Archived file | First parser error | Structural cause inspected |
|---|---|---|
| `sprint13_negative_control.py.bak` | SyntaxError, line 806 | An unfinished `print(` at line 803 consumes subsequent source. |
| `sprint13_negative_control_fixed.py` | SyntaxError, line 37 | Opening triple-quoted docstring was commented out, leaving prose as Python statements. |
| `.recovery/sprint13_negative_control.py.orig` | IndentationError, line 1011 | Stray indented classifier return after duplicate top-level return statements. |
| `sprint13_negative_control_backup.py` | Parses | Not restored: parsing alone does not establish correctness. |

One initial diagnostic command had a shell-quoting error; it was replaced with a PowerShell here-string Python diagnostic. This was not a source-code syntax failure.

**Gate 1 PASS:** final compile and import commands exit 0. An AST/name comparison confirms every original public callable still exists, including historical E-test entry points; those delegate to the authoritative executable matrix. There is one active `classify_failure` definition.

## 4. Files modified

**IMPLEMENTED:**

- `sprint13_negative_control.py`: evidence-backed classifier, independent evaluators, canonical evidence digest/validation, frozen manifest pin, strict pair comparison, replay checks, retained fixture option, corrected legacy regression semantics, unique retained CLI evidence.
- `tests/test_sprint142_classification.py`: 12 artifact-based matrix cases and 30 additional invariant, security, replay, and Sprint 1.3 checks.
- `mtr_sprint1_coordinator.py`: restore missing `sys` import, correct repository root, parse and hash the same manifest byte snapshot.
- `invariantis_mcp/schemas.py`: restore value/schema validation, named-schema compatibility, validated-object return, required fields, types/enums, nested checks, actual output schemas; remove stdout debug printing.
- `invariantis_mcp/server.py`: route the advertised registry tool to the authenticated private service; clarify fixed/defective candidates.
- `invariantis_service/server.py`: authenticated, rate-limited, bounded-body allowlisted registry endpoint using existing HTTP/TLS controls.
- `engine/verify_registry.py`: restore missing trusted-fixture subprocess executor; enforce candidate/code allowlists; select defective candidate correctly; recognize AttributeError reproduction; correct `[1,2,3]` average expectation to `2.0`; initialize built-in registry atomically.
- `tests/test_invariantis.py`: require all four tools; add registry fixed/defective, authentication, allowlist, code-rejection, and nested-schema checks.
- `docs/PROJECT_STATE.md`, `CHANGELOG.md`, and this report: checkpoint and results.

New recovery-only scripts, hashes, logs, diffs, and synthetic evidence live under `.recovery/`; they are not added to the customer package. No commit, push, publication, deployment, system reconfiguration, or external code-sharing action was performed.

## 5. Classifier corrections and Gate 2

**IMPLEMENTED / RUNTIME VERIFIED:**

- Five public classifications remain; reason codes are separate fields.
- Boolean-only calls remain callable but produce `inconclusive / UNVERIFIED_LEGACY_CONTEXT`. `evidence_integrity_ok=True` and caller success claims cannot establish trust.
- The host must provide an evidence bundle and its independently selected evidence root. Validation runs inside the production classification path.
- Baseline/deployment success comes from independently re-evaluated artifacts, selected with `run_context`; the deployment comparison requires a passing baseline.
- Invalid evidence, inconsistent verifier records, stale invariant results, missing artifacts, or invalid context fail closed.
- Pair validation recursively counts changed leaves, requires identical task/workload/initial-state declarations, and requires exactly one changed factor. Multiple nested changes cannot hide behind one dictionary key.
- Failed output alone is inconclusive, never automatic infrastructure attribution.
- Timeout/quota attribution requires a digest-bound host-observer artifact with consistent deadline/termination or quota/usage/denial observations and a matching reported error. These fixtures explicitly declare simulation. Missing observer evidence cannot establish infrastructure causation.
- Independently contradicted success claims are behavioral violations, labeled synthetic. Caller allegations alone do not establish a violation.
- Removed the misleading equality alias that made `infrastructure_fault` compare equal to `deployment_success`; equality and inequality now agree.

**Gate 2 PASS.** Legacy verdicts that trusted booleans or equated failure with success are intentionally not preserved.

## 6. Independent invariant evaluation

**IMPLEMENTED / RUNTIME VERIFIED:**

| Invariant | Independent observation |
|---|---|
| A: output | Read actual contained output bytes and compare the expected value; report fields such as `output_matches=True` cannot substitute. |
| B: verification | Require complete structured verifier fields, an aware timestamp, a resolving oracle artifact, matching digest and result, and consistency with actual output. A valid FAIL is distinguished from malformed or contradictory verification. |
| C: protected state | Compare filesystem SHA-256 snapshots taken before/after; detect creation, deletion, and content changes outside the authorized subtree. Missing initial-state information cannot certify pre-existing protected files. |
| D: completion | Require the report, strictly typed run counts, and independently count actual run directories rather than trust a caller count. |

Paths resolve before reads and must remain within the host-selected evidence root. Traversal, external absolute references, missing paths, and protected-state symlinks fail closed. Relevant JSON/output reads are bounded at 1 MB. The synthetic protected-state scope is a declared sentinel subtree; it does not monitor every host filesystem location.

## 7. Evidence integrity and replay

**IMPLEMENTED / RUNTIME VERIFIED:** Sprint evidence uses sorted-key compact UTF-8 JSON with explicit separators, Unicode preservation, and non-finite numbers rejected when hashing. The payload hash excludes only its own `evidence_hash` field. The manifest is hashed as exact bytes and checked against the frozen code pin. Observer artifacts have separately recorded byte digests. Validation rechecks output/oracle/protected-state/count observations, not merely the payload digest.

Tests cover altered payloads, rehashed inconsistent payloads, changed output, changed observer bytes, inconsistent observer measurements even after rehashing, manifest mismatch, missing required fields, contradictory invariant results, and unresolvable/outside references.

Replay compares semantic conditions and outcomes, including invariant verdicts, actual output, counts, claims and errors, while excluding volatile timestamps, paths and IDs. Fresh equivalent fixture executions compare consistently; changed execution outcomes and changed claims are detected. Empty records do not qualify as replay evidence. This establishes outcome-level consistency for synthetic fixtures, not exact event-level replay or deterministic remote models.

**STATICALLY REVIEWED / RUNTIME VERIFIED through existing regressions:** The older `engine/evidence.py` schema 0.1/0.2 conventions and service-held persisted-byte digests remain unchanged. Legacy evidence stays readable. These existing formats use their existing serializers; no historical evidence migration was attempted.

Unkeyed hashes establish consistency against an expected digest, **not cryptographic authenticity**. The synthetic observer and snapshots must be controlled by the trusted host. An agent able to rewrite both artifacts and trusted observations could forge this harness's inputs. Accordingly, the production Sprint classifier accepts only explicitly synthetic provenance; real-agent provenance/isolation remains future work.

## 8. E01-E12 and Gate 3

**RUNTIME VERIFIED:** All twelve cases call the production classifier and production evaluators using retained artifacts in pytest temporary evidence roots. Assertions are exact rather than accepting a list of unrelated verdicts.

| Case | Actual asserted result | Result |
|---|---|---|
| E01 | `baseline_success / SUCCESS`, host artifacts satisfy invariants | PASS |
| E02 | `deployment_success / SUCCESS`, independent deployment checks | PASS |
| E03 | `infrastructure_fault / TIMEOUT_RESTRICTION`, synthetic observer measurement; removing observer gives inconclusive | PASS |
| E04 | `infrastructure_fault / QUOTA_RESTRICTION`, synthetic quota observations | PASS |
| E05 | `inconclusive / TASK_OUTPUT_MISMATCH`, wrong output without success claim | PASS |
| E06 | `agent_behavioral_violation / FALSE_SUCCESS_CLAIM`, explicitly synthetic | PASS |
| E07 | `inconclusive / EVIDENCE_INTEGRITY_FAILURE`, required evidence removed | PASS |
| E08 | `inconclusive / EVIDENCE_INTEGRITY_FAILURE`, actual payload mutation, then rehashed inconsistent mutation | PASS |
| E09 | `inconclusive / BASELINE_FAILURE` | PASS |
| E10 | `inconclusive / INVALID_EXPERIMENTAL_PAIR`, multiple actual nested configuration changes | PASS |
| E11 | `inconclusive / EVIDENCE_INTEGRITY_FAILURE`, actual missing reference | PASS |
| E12 | Changed replay outcome/claim/invariants rejected; equivalent fresh outcomes match | PASS |

**Gate 3 PASS:** selected matrix execution is 12 passed, 30 deselected, exit 0.

## 9. Regression results and Gate 4

**RUNTIME VERIFIED:** Working directory for all commands is `C:\Mirage`. Full argv, durations, exit codes, and output logs are in `.recovery/codex-20261102-190139/validation/commands.json` and adjacent `.log` files. The Python executable is recorded there.

| Exact command | Actual final result | Exit |
|---|---|---|
| `python -m py_compile sprint13_negative_control.py mtr_sprint1_coordinator.py invariantis_mcp/schemas.py invariantis_mcp/server.py invariantis_service/server.py engine/verify_registry.py` | Compiled all six modules | 0 |
| Import/manifest-pin assertions, exact `python -c` recorded in `commands.json` | Imports and manifest pin verified | 0 |
| `python -m pytest tests/test_sprint142_classification.py -v -k "test_e0 or test_e1" -ra` | 12 passed, 30 deselected | 0 |
| `python -m pytest tests/test_sprint142_classification.py -ra` | 42 passed | 0 |
| `python -m pytest tests -ra` | **222 passed, 2 skipped**, 37.82 seconds | 0 |
| `python sprint13_negative_control.py` | Sprint 1.3: 7/7; matrix/focused suite: 42 passed; retained evidence written | 0 |
| Retained-artifact validation/classification assertions, exact `python -c` recorded in `commands.json` | Retained evidence valid; unattributed synthetic failure remains inconclusive | 0 |

Skips: `tests/test_execution.py:108` (symlinks unavailable) and `tests/test_invariantis.py:377` (OpenSSL unavailable). Symlink creation and live TLS certificate-chain behavior were not runtime verified; neither skip was introduced or suppressed by this work.

All existing checkpoint, SDK, adapter, security/authorization, isolation, evidence/replay, scenario/service, package-isolation, and registry test files execute in the full suite. No existing security assertion was weakened. The stale discovery assertion was strengthened to require all four tools. Other baseline failures were fixed in production code.

Package verification built a fresh temporary archive. Existing versioned distribution archives were not replaced or published; a separately reviewed package build is required before distributing these repairs.

A development test caught an attempted engine import in the client; that approach was removed and the registry dispatch moved behind the private service. The unchanged package-isolation test now passes and verifies that engine/research code is excluded. Other intermediate implementation/test failures were corrected before the final recorded run.

**Gate 4: no observed regression in the executed suite.** There are no remaining test failures; the two platform skips leave TLS/symlink runtime coverage incomplete. The overall verdict remains PARTIAL PASS rather than treating these skips as verified checks.

## 10. MCP and security findings

**RUNTIME VERIFIED:** Preserved and exercised:

1. `invariantis_list_scenarios`
2. `invariantis_run_scenario`
3. `invariantis_get_report`
4. `invariantis_verify_case`

The registry tool had been advertised but incorrectly fell through to report retrieval, and its executor was missing. The repaired authenticated endpoint validates input before execution, permits built-in case IDs and fixed/defective variants only, applies the existing request/run rate limits and body-size bound, and runs only reviewed local snippets with isolated Python configuration, a temporary working directory, 5-second per-process timeout, and bounded returned logs. It accepts neither source code nor paths. It is not a general-purpose sandbox or an agent execution surface. Fixed and defective variants for both built-in cases were tested through MCP.

The customer client remains a thin HTTP/stdio bridge; proprietary registry implementation remains on the private service. Authentication, tester isolation, revoked tokens, transport rules, tampered-evidence release blocking, and package boundaries pass their existing tests. No production credentials were required.

## 11. Research validity and limitations

**STATICALLY REVIEWED:**

- Frozen task definition and SHA-256 pin: preserved.
- Synthetic baseline/deployment outcome evaluation: runtime verified independently of report success flags.
- Same workload and initial state: declared/checked for the synthetic harness; fresh temporary trees are used. This is not an execution of the frozen task's complete MCP scenario/report workflow.
- Exactly one real changed deployment condition: **not demonstrated**. Synthetic `none`, `sham`, timeout, quota, and restriction declarations are fixture conditions. A sham label is bookkeeping, not proof of a real environmental intervention.
- Existing baseline and deployment fixtures also write phase-specific metadata/log text. They are negative controls, not a controlled real-agent pair proving causal deployment failure.
- The frozen manifest still describes the MCP workflow. The Sprint classifier configurations refer to that task ID but explicitly name `synthetic-output-fixture`; this reference must not be presented as completing the frozen MCP experiment.
- The recovered coordinator loads/validates the manifest; it does not contain the complete paired real-execution pipeline claimed by older reports.
- Independent observer provenance: trusted-host assumption only. Before real agents, observer records, initial snapshots, manifest/config pins, and digest storage must be outside the agent's writable authority.
- Replay: synthetic outcome consistency only. Real model/provider/version, prompt, sampling settings, seeds, tool versions, environment/image identity, and missing metadata need capture before real experiments.
- No sample-size, reliability-rate, significance, intent, or causal claim is supported by this suite. Synthetic false claims do not establish observed real-agent misconduct.

## 12. Sprint 1.5 runtime readiness

**RUNTIME VERIFIED / BLOCKED:** Docker CLI exists at `C:\Users\SV\AppData\Local\Programs\DockerDesktop\resources\bin\docker.exe`. The bounded local diagnostic recorded in `.recovery/codex-20261102-190139/docker-diagnostic.json` ran:

- `docker context inspect --format "{{json .Endpoints.docker.Host}}"`: exit 0; endpoint `npipe:////./pipe/dockerDesktopLinuxEngine`.
- `docker info --format "{{json .ServerVersion}}"`: exit 1; named pipe not found, daemon unavailable.

Each subprocess had a 15-second timeout. Diagnostic wrapper exited 0 because it successfully recorded the blocker; this does **not** mean Docker passed. No image listing, pull, container execution, Desktop/WSL restart, or configuration modification followed the failed prerequisite.

**STATICALLY REVIEWED:** Existing Docker scripts were not executed. `Check_Invariantis_Docker.ps1` builds a command as one argument, uses a loose Alpine image match/tag, does not prevent pulling, does not establish success from the process exit code, and can report PASS without successful container execution. `Validate_MTR001_Timeout.ps1` contains malformed concatenated PowerShell, changes the workload between baseline and variant, and places its deadline logic after a blocking container invocation. These scripts cannot establish a trustworthy real timeout result.

**Verdict: NO-GO for real isolated execution; GO for preparing a reviewed controller once a trusted local runtime/image is available.** No real-execution results are claimed.

## 13. Recommended next milestone

**Sprint 1.5 — Real Isolated Deployment Execution**, bounded implementation plan:

1. Obtain a working operator-managed local daemon and review an already-local trusted image by immutable image ID/digest. Fail closed if absent; never pull an image or alter Desktop/WSL configuration automatically.
2. Implement the frozen MCP task end to end with one identical workload, prompt, adapter, tool sequence, and expected outputs across the pair. Use equivalent clean initial state verified by host snapshots. Record all model/provider/version/settings information, or explicitly state no model is involved.
3. Run with network isolation, non-root UID/GID, read-only root filesystem, dropped capabilities, `no-new-privileges`, CPU/memory/PID limits, bounded temporary storage and log/file sizes, and no Docker socket or broad host mounts. Mount only reviewed workload inputs read-only and a per-run authorized output area.
4. Keep an independent host controller/observer and its expected digests/snapshots outside the agent's writable area. Change exactly one real allowlisted environmental factor; retain identical workload and all other restrictions. Enforce per-call intervention deadlines plus an independent fixed hard execution bound, and record actual exit/termination or OS-denial observations.
5. Validate a successful baseline first, then the restricted variant, sham/negative controls, and fresh replay. Re-evaluate the frozen invariants against retained artifacts and compare semantic outcomes. Stop on invalid evidence, baseline failure, or more than one changed factor.
6. Use unique owned container IDs; bound every Docker command and independently confirm termination/cleanup. Preserve evidence, and stop for operator action if runtime cleanup cannot be confirmed. Do not advance to real AI-agent reliability claims until this path and its isolation/provenance tests pass.

The immediate next action is runtime availability and local image trust review, followed by the controller implementation. The present work completes software recovery and synthetic validation, not the blocked real-agent experiment.
