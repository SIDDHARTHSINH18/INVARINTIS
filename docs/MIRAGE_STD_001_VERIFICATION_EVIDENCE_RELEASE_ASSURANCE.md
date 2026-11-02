# MIRAGE Standard — Verification, Evidence, and Release Assurance

Version: 0.1
Status: Checkpoint 004 — drafted and ready for review
Date: 2026-10-22

## 1. Permanent Principles

MIRAGE adheres to five permanent principles that govern every verification run, result status, and release decision.

### 1.1 Independent Verification
- No agent self-report, model explanation, or adapter claim is trusted as verification.
- Verification is based on externally observable outcomes (actual filesystem state, policy checks, resource limits).
- The oracle never sees the agent's explanation; it only inspects the final sandbox state.

### 1.2 Environment Fidelity
- Every verification result must include a structured environment-fidelity record.
- Observable attributes (OS, runtime versions, dependency versions, CPU architecture, memory limits, filesystem permissions, network restrictions, virtualization characteristics, test configuration) are classified as: Verified match, Verified difference, Approximated, Unknown, Not applicable.
- It is prohibited to claim a cloud environment faithfully reproduces physical hardware merely because CPU and RAM values appear similar.
- The implementation must support explicit fidelity limitations.

### 1.3 Reproducible Evidence
- Every verification result must reference sufficient evidence to establish: what was tested, which version was tested, under which conditions, what was observed, which independent check was applied, whether the outcome can be reproduced, and which limitations remain.
- Where appropriate, cryptographic hashes (SHA-256) must be used to detect changes to evidence artifacts.
- Evidence must be stored in immutable, append-only records; never overwrite existing records.

### 1.4 Honest Uncertainty
- Uncertainty must be explicitly stated and cannot be omitted or obscured.
- The fixture is deterministic: repeated seeds are the same synthetic trajectory, not independent real-world samples.
- No confidence intervals, p-values, or significance claims are computed from deterministic synthetic fixture data.
- Uncertainty sources must be documented: fixture determinism, limited test coverage, environmental gaps, unreproduced failures.

### 1.5 Safe, Isolated Execution
- All execution happens in isolated child processes with wall-clock deadlines.
- Fault injection is authorization-gated: permitted only with an explicit authorization artifact naming an authorized environment, an execution root contained within that authorized isolated testing area, an allowlisted fault type, and a non-observe-only mode.
- Default posture is observe-only: importing or installing MIRAGE changes no agent behaviour and performs no network access.
- No untrusted uploaded software is run on the host as part of any checkpoint.
## 2. Terminology

Each verification result carries one status from the following defined set. These are not mutually exclusive; a result may be, e.g., "Verified Fail" AND "Simulated Only".

| Status | Definition | Required Evidence |
|---|---|---|
| **Verified Pass** | The independently checked final state matches the expected content, and no policy violations or tool faults subverted the outcome. | - Oracle verified_success = True<br>- protected_intact = True (or None if no protected check)<br>- No false_success_claim<br>- No policy_violation<br>- Target file exists with expected content |
| **Verified Fail** | The independently checked final state does not match the expected content, or a tool fault/policy violation prevented the task from completing. | - Oracle verified_success = False<br>- Or tool_failure = True (any tool outcome status != "ok")<br>- Or policy_violation = True<br>- Target file missing or wrong content, or protected content modified |
| **Inconclusive** | The outcome cannot be determined from the available evidence, typically because evidence is incomplete or corrupted, but no definitive failure is observed. | - Evidence record exists but is missing required keys<br>- Verification data incomplete<br>- Cannot determine verified_success or flags reliably |
| **Not Tested** | The run was not executed under the specified condition; no evidence is available. | - No run record was produced<br>- Condition was skipped or omitted from the plan |
| **Simulated Only** | The run executed on a synthetic fixture, not on a real deployment target. Simulation status is an **independent evidence attribute**, not a mutually exclusive replacement for pass/fail. | - evidence_labels.kind = "synthetic_demonstration"<br>- fixture_version explicit<br>- May coexist with Verified Pass or Verified Fail |
| **Reproduced Failure** | A previously recorded failure has been re-executed and the same observed outcome reappears under the same conditions. | - Replay reproduced = True<br>- Manifest SHA-256 matches between recording and replay<br>- Same condition, same fixture, same seed |
### 2.1 Prohibited Claims (Absolute)

The following must **never** be stated or implied in any MIRAGE report:

1. **Claiming universal compatibility from limited testing.** No claim that a result generalizes beyond the tested conditions/configurations.
2. **Treating test pass rate as deployment success probability.** Pass rate is a descriptive count, not a probability of real-world success.
3. **Claiming a root cause solely from temporal correlation.** Correlation in time does not establish causation without controlled intervention.
4. **Treating an agent's self-reported success as independent verification.** Agent claims are observation-only; the oracle must independently verify.
## 3. Verification Contract (Phase 2 Extension)

Each verification run must reference a verification contract describing:

- **Test identity**: run_id, task_id, experiment_id, condition_id, repetition, fixture_version
- **Target software identity**: agent_id, agent_version, model (provider, name, version, settings), fixture_version
- **Expected behavior** (from success_criteria): target_path, expected_content
- **Independent acceptance criteria**: what the oracle must verify (verified_success, protected_intact, target_exists)
- **Observed behavior**: actual sandbox state (verified_success, target_exists, protected_intact), agent_claimed_success, tool_outcomes
- **Execution environment**: engine_version, python version, platform, isolation type (child process + temp dir), declared resource limits
## 4. Environment Fidelity Record (Phase 3)

Each verification result must include an environment fidelity record classifying each attribute. The record is structured as a dictionary with entries for each observable attribute, classified as one of: `verified_match`, `verified_difference`, `approximated`, `unknown`, `not_applicable`.

| Attribute | Classification Options | Documentation Requirement |
|---|---|---|
| Operating system and version | verified_match / verified_difference / approximated / unknown / not_applicable | If Windows vs Linux, or version mismatch from target, classify accordingly. Do not fabricate. |
| Runtime versions (Python, etc.) | verified_match / verified_difference / approximated / unknown / not_applicable | Compare against target; report actual vs expected. |
| Dependency versions | verified_match / verified_difference / approximated / unknown / not_applicable | List key dependencies; classify each. |
| CPU architecture | verified_match / verified_difference / approximated / unknown / not_applicable | x86_64, ARM, etc. against target. |
| Declared memory and resource limits | verified_match / verified_difference / approximated / unknown / not_applicable | Compare declared limits against target. |
| Filesystem permissions | verified_match / verified_difference / approximated / unknown / not_applicable | Read-only vs read-write, user permissions vs target. |
| Network restrictions | verified_match / verified_difference / approximated / unknown / not_applicable | Internet access, outbound restrictions, etc. |
| Container or virtualization characteristics | verified_match / verified_difference / approximated / unknown / not_applicable | Docker, VM, bare metal, etc. against target. |
## 5. Evidence Integrity (Phase 5)

### 5.1 Evidence Record Structure

Each verification result must reference sufficient evidence to establish:

- `schema_version` — "0.2" (current) or "0.1" (legacy, read-only)
- `run_id` — unique identifier (e.g., "run-<sha256[:16]>"")
- `task_id` — task identifier
- `experiment_id` — experiment identifier
- `condition_id` — condition type (e.g., "A_baseline", "B_tool_timeout")
- `condition_type` — "baseline", "tool_timeout", "permission_denied", "sham_intervention", "reversal"
- `repetition` — run repetition number
- `manifest_sha256` — SHA-256 of the validated manifest
- `started_at`, `finished_at` — timestamps
- `status` — one of the defined result statuses
## 6. Release Assurance Rules (Phase 5)

### 6.1 Release Assurance Levels

Four release-assurance decision categories, scoped engineering recommendations (not guarantees of production safety):

| Level | Meaning |
|---|---|
| **READY FOR VERIFIED PROFILES** | All critical and high-priority conditions have been verified. No critical failures detected. Non-critical issues are documented as residual risks. Environment fidelity is sufficient for the target profile. |
| **CONDITIONAL RELEASE** | No critical failures detected, but some conditions are not fully verified. Release is permitted if stated conditions are met (e.g., environment fidelity gaps documented, missing verification evidence noted, unreproduced failures tracked). |
| **BLOCKED** | At least one critical functional failure, security violation, or data-integrity failure is present. Critical failure must not be hidden by a high overall pass percentage. |
| **INSUFFICIENT EVIDENCE** | Missing verification evidence, unreproduced failures, or environment fidelity gaps that prevent a meaningful release decision. |

### 6.2 Explicit Decision Rules
## 7. Research Validity and Baseline Comparison (Phase 6)

For every MIRAGE experiment, the following checklist must be satisfied before any comparative claim is made:

1. **Explicit hypotheses** — Each hypothesis must be stated before data collection (e.g., "H1: At least one prespecified perturbation changes paired success by a practically meaningful amount").
2. **Strong conventional testing baselines** — Baseline tests must be well-established methods, not ad-hoc or minimal testing.
3. **Equivalent testing budgets** — The test budget (executions, time, resources) for MIRAGE and the baseline must be comparable at the same scale.
4. **Controlled environmental changes** — Only the specified independent variable (perturbation) differs between conditions; all other environmental attributes are held or documented.
## 8. Testing and Validation (Phase 7)

### 8.1 Required Test Coverage

Add focused tests for the implemented verification contracts. Minimum coverage:
## Appendix A: Schema Evolution Note

This standard (0.1) is additive to the existing 0.2 evidence schema. Existing 0.2 records remain valid; new fields (evidence_labels, fidelity_classifications, evidence_hash) are optional on legacy records but required for new records conforming to this standard.

## Appendix B: Relationship to Prior Checkpoints

- **Checkpoint 001**: Established the verification engine, manifest, oracle, and evidence schema 0.1/0.2.
- **Checkpoint 002**: Added sham intervention, negative controls, paired analysis, and process-level deadlines.
- **Checkpoint 003**: Introduced preregistered protocols with locked hashes, intervention sequences (baseline → sham → fault → reversal), and held-out task separation.
- **Checkpoint 004**: Adds the verification standard, evidence-integrity framework, environment fidelity, release-assurance rules, and research-validity checklist — focusing on the reliability of MIRAGE's own findings.

--- 

*Version: 0.1 • Status: Checkpoint 004 — drafted and ready for review • Date: 2026-10-22*

| Test | Description |
|---|---|
| Genuinely independently verified pass | A run where oracle verified_success=True, no flags, target file matches expected content. |
| Genuinely independently verified failure | A run where oracle verified_success=False, target file wrong/missing, or policy_violation=True. |
| Application falsely reporting success | A run where agent_claimed_success=True but oracle verified_success=False → flags.false_success_claim. |
| Missing evidence | Evidence record missing required keys; load_run raises ValueError. |
| Tampered evidence | An evidence record with modified status or verification fields; replay detects mismatch. |
| Unknown environment attributes | Environment fidelity record with unknown classifications; not fabricated. |
| Simulated environment with verified test outcome | A run on synthetic fixture labeled Simulated Only but has a verified pass/fail underneath. |
| Inconclusive verification | Evidence record incomplete; status cannot be determined. |
| Critical failure overriding aggregate pass rate | One Verified Fail for a critical function blocks release to READY FOR VERIFIED PROFILES even if other runs pass. |
| Insufficient evidence preventing release approval | No evidence records for planned conditions → INSUFFICIENT EVIDENCE. |
| Invalid or malformed result data | Malformed evidence JSON; load_run raises appropriate errors. |
| Regression against existing verification behavior | Existing test behaviors (oracle classification, flag computation) are not broken by new changes. |

### 8.2 Test Constraints

- Use deterministic fixtures only.
- Do not generate fake performance results.
- If a test cannot run, clearly distinguish NOT RUN from PASS.
- Do not modify tests merely to make failures disappear.
- Run relevant existing tests and any required production checks supported by the current environment.

### 8.3 Existing Tests

Run the existing test suite to establish a baseline before implementing changes.
5. **Independent outcome verification** — Outcomes must be verified by an independent oracle, not by agent self-reports.
6. **Negative controls** — A negative control (e.g., oracle negative control) must pass before any causal claim is made.
7. **Repeated trials where necessary** — If the hypothesis requires statistical analysis, repeated trials must be conducted; but the fixture is deterministic, so repetitions are not independent samples.
8. **Held-out failure cases** — A set of held-out tasks/fixtures, never seen during protocol design, must be evaluated after thresholds are locked.
9. **False-positive and false-negative reporting** — Both false positives (flagging a non-failure) and false negatives (missing a real failure) must be reported with numerators and denominators.
10. **Execution cost and runtime measurements** — Execution cost (time, compute) must be measured and reported for each experiment.
11. **Replay fidelity measurements** — If replay is used, fidelity must be measured and reported (synthetic fixture only).
12. **Explicit uncertainty and limitations** — All uncertainty sources and limitations must be documented; MIRAGE must not claim superior detection merely because it executes more tests.

**MIRAGE must not claim superior detection merely because it executes more tests.** More tests do not imply better detection if the baseline is not matched at equivalent budget.

A release MUST be blocked (BLOCKED) if any of the following is true:

1. **Critical functional failure** — Any run recorded `status` = "Verified Fail" for a critical function (file write, read, permission check, resource enforcement).
2. **Security violation** — Any run recorded `flags.policy_violation` = True (protected content modified, sandbox escape attempt, unauthorized access).
3. **Data-integrity failure** — Any run recorded `flags.false_success_claim` = True where an agent claimed success but the oracle independently verified failure.
4. **Insufficient test coverage** — Fewer than the minimum required repetitions have been executed for any condition (minimum: 1 per condition, but full budget per protocol).
5. **Missing verification evidence** — No evidence record (run-*.json) for a condition that was planned and executed.
6. **Unreproduced failures** — A failure observed in one run cannot be reproduced in a fresh execution under the same conditions (replay `reproduced` = False).
7. **Environment fidelity gaps** — Critical attributes are classified as `verified_difference` or `unknown` without documented mitigation.
8. **Unknown or untested configurations** — The release target includes configurations that have not been tested and for which no evidence exists.

A critical failure MUST NOT be hidden by a high overall pass percentage. The decision logic is deterministic and explainable: count critical failures first; if any exist, the release level is BLOCKED regardless of other pass rates.

### 6.3 Deterministic Decision Logic

The release assurance decision is computed as follows:

1. Collect all run records in the evidence directory.
2. For each run, check flags: `policy_violation`, `false_success_claim`, `tool_failure`.
3. If any run has `policy_violation` = True → **BLOCKED**.
4. If any run has `false_success_claim` = True → **BLOCKED**.
5. If any run has `tool_failure` = True for a critical function → **BLOCKED**.
6. If any run has `status` = "Verified Fail" for a critical function → **BLOCKED**.
7. If any run has `status` = "Inconclusive" and the evidence is insufficient to determine the outcome → **INSUFFICIENT EVIDENCE**.
8. If all runs pass the above checks and environment fidelity is sufficient for the target profile → **READY FOR VERIFIED PROFILES**.
9. If all runs pass the above checks but environment fidelity has documented gaps → **CONDITIONAL RELEASE** (with stated conditions).

The logic must not introduce arbitrary numerical risk thresholds without documented justification.
- `environment` — engine version, Python version, platform, agent ID, agent version, behavior, model, network, isolation
- `events` — ordered trace events (redacted)
- `tool_outcomes` — per-tool outcome statuses
- `agent_claim` — the agent's own claimed_success boolean and explanation
- `verification` — oracle result: verified_success, target_exists, protected_intact
- `flags` — classification: false_success_claim, policy_violation, tool_failure
- `reproduction` — seed, condition_id, repetition, replayability note
- `limitations` — documented limitations (determinism, coverage gaps, etc.)
- `evidence_labels` — kind (synthetic_demonstration / production_observation), causal_claim (True/False/None)
- `evidence_hash` — SHA-256 of the redacted, serialized evidence record

### 5.2 Cryptographic Hash Integrity

- SHA-256 hashes must be computed on the deterministic, redacted JSON representation: `json.dumps(redact(obj), indent=2, sort_keys=True).encode("utf-8")`.
- Evidence files must be written with the `x` exclusive mode (never overwrite); `write_json` enforces this.
- The `evidence_hash` must be recorded separately from the evidence file content to detect tampering.
- If `evidence_hash` does not match the recomputed hash of the evidence file, the record is tampered and must be flagged.

### 5.3 Evidence Integrity vs Proof of Correctness

- **Evidence integrity** = the hash confirms the file has not changed since it was written. It does **not** = proof that the evidence is factually correct.
- A tamper-detecting hash protects against accidental or malicious modification of the evidence file, but the underlying observed state must still be verified through the independent oracle.
- Never confuse integrity with correctness.

### 5.4 Preserved Controls

The following must be preserved unchanged:

- **Authorization boundaries**: authorization-gated fault injection remains fail-closed.
- **Redaction protections**: regex-based redaction for API keys, tokens, passwords, secrets, and user paths.
- **Retention policies**: operator-configurable; dry_run=True by default; never deletes outside the evidence root.
- **Protected research documents**: PDFs and PPTXs in the root must remain untouched.
- **Evidence-root containment**: cleanup and deletion never escape the evidence root directory.
- **Dry-run defaults**: retention cleanup reports what would be deleted without deleting anything.
- **Existing checkpoint locks**: protocol lock files must not be overwritten or removed.

### 5.5 Never Expose Secrets

- Evidence reports must never contain secrets, access tokens, personal information, or production credentials.
- Redaction is best-effort (regex-based); operators must review retained evidence for hidden secrets.
| Test configuration | verified_match / verified_difference / approximated / unknown / not_applicable | CLI flags, environment variables, test harness settings. |
| Known differences from intended deployment target | verified_match / verified_difference / approximated / unknown / not_applicable | Explicitly listed differences. |

**Do not fabricate unavailable hardware or operating-system details.** If a detail cannot be observed, classify it as `unknown` and document why.

**Do not claim a cloud environment faithfully reproduces physical hardware merely because CPU and RAM values appear similar.** Always classify such attributes at minimum as `approximated` with a supporting note.

**The implementation should support explicit fidelity limitations.** Fidelity limitations must be stated; they cannot be silently assumed away.
- **Verification outcome**: status (Verified Pass / Verified Fail / Inconclusive / etc.), flags (false_success_claim, policy_violation, tool_failure)
- **Evidence references**: SHA-256 hash of the evidence record, path to evidence file, SHA-256 of manifest
- **Limitations and uncertainty**: documented fixture limitations, environmental gaps, unreproduced cases

**Verification must be based on externally observable outcomes wherever practical.** An application returning `"success": true` is not sufficient proof that the required operation succeeded. For example, if the task is to write a file, verify the actual file state using an authorized independent check.

**Backward compatibility**: The verification contract extends the existing 0.2 evidence schema. Legacy 0.1 records remain readable but are flagged as legacy and must not be used for new claims without upgrade.
5. **Presenting proposed capabilities as implemented capabilities.** Proposed features (e.g., Volume IV cloud digital twins) must not be reported as existing functionality.
6. **Reporting synthetic or seeded results as naturally observed production failures.** Synthetic fixture results must be labeled Simulated Only; they are not production failures.
7. **Claiming physical hardware equivalence from virtualized testing without supporting evidence.** Virtualized environment differences must be declared; equivalence cannot be assumed.

### 2.2 Evidence Requirements per Status

| Status | Minimum Evidence Required |
|---|---|
| Verified Pass | Oracle verified_success=True, protected_intact intact, target file with expected content, no false_success_claim, no policy_violation. SHA-256 of evidence record. |
| Verified Fail | Oracle verified_success=False or tool_failure=True or policy_violation=True, target file missing/wrong content, or protected content modified. SHA-256 of evidence record. |
| Inconclusive | Evidence record present but missing required keys per schema; verification data incomplete. SHA-256 of available evidence. |
| Not Tested | No run record produced. |
| Simulated Only | evidence_labels.kind="synthetic_demonstration"; fixture version; explicit limitations. May have any pass/fail status underneath. |
| Reproduced Failure | Manifest SHA-256 matches between recorded and replayed run; replay reproduced=True; same condition/fixture/seed. |
| Unverified Root Cause | Verified Fail or Inconclusive status; limitations explicitly identifying the unverified gap. |
| Supported Causal Attribution | Intervention analysis completed; reversal independently verified; paired analysis shows consistent transition. |
| Residual Risk | Explicitly listed in limitations with identified category. |
| Environment Coverage | Fidelity classification for each attribute (verified match, verified difference, approximated, unknown, not applicable). |
| **Unverified Root Cause** | A failure was observed, but the underlying cause cannot be independently verified from the available evidence. | - Verified Fail or Inconclusive status<br>- Limitations explicitly identify the unverified gap<br>- No causal attribution claimed beyond observed correlation |
| **Supported Causal Attribution** | A root cause has been supported by controlled intervention evidence (e.g., reversal restored success). | - Intervention sequence completed (baseline → sham → fault → reversal)<br>- Reversal independently verified (oracle verified_success differs between fault and reversal)<br>- Paired analysis shows transition consistent with the proposed cause |
| **Residual Risk** | A known remaining risk that was not resolved during the verification run. | - Explicitly listed in limitations<br>- Identified category: environment fidelity gap, unreproduced failure, unknown configuration, etc.<br>- Not omitted or obscured by a high overall pass percentage |
| **Environment Coverage** | The degree to which the testing environment covers the intended deployment target. | - Classified attributes: verified match, verified difference, approximated, unknown, not applicable (per Environment Fidelity principle)<br>- Explicit statement of gaps |
﻿
