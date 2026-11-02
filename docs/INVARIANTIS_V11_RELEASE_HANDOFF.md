## 1. Changes Summary
### 1.2 New: C:/Mirage/tests/test_verify_registry.py
### 1.3 Modified: C:/Mirage/invariantis_mcp/server.py
### 1.4 Preserved: Existing INVARIANTIS V1.0 MCP tools

All existing tools preserved without modification:
- `invariantis_list_scenarios` — list allowlisted scenarios
- `invariantis_run_scenario` — run one allowlisted scenario
- `invariantis_get_report` — fetch evidence-backed report

No production Qorvia Studio modifications. No secrets exposed. No new dependencies.

Added `invariantis_verify_case` tool to the MCP TOOLS list. The tool:

- Accepts `case_id` (allowlisted from registry) and `candidate` variant
- Does NOT accept arbitrary code, paths, or commands over MCP
- Integrates with the verification registry for C1–C5 verification
- Returns structured verification results compatible with MCP protocol

**Tool definition:**
- `invariantis_verify_case`: Accepts `case_id` (string) and `candidate` (string, optional: 'defective' or 'fixed'). Rejects any other input.

Automated tests for the verification registry covering:

- **Correct candidates**: Fixed versions pass C1–C5
- **Defective candidates**: Defective versions fail C1 as expected
- **Negative controls**: Verifier correctly rejects repairs that avoid crashes but produce incorrect results
- **Unknown case IDs**: Returns structured error with `error_unknown_case` verdict
- **Unauthorized requests**: Rejects arbitrary code strings with `error_unauthorized_candidate` verdict
- **Evidence integrity**: VERIFIED/MISMATCH/UNVERIFIED/LEGACY_UNVERIFIED states computed correctly
- **V1 regression compatibility**: Legacy 0.1 records read as LEGACY_UNVERIFIED, backward compat preserved

### 1.1 New: C:/Mirage/engine/verify_registry.py

Verification registry module integrating C1–C5 independent verification logic with MIRAGE's existing oracle, evidence, and integrity components.

**Features:**
- Two predefined trusted Python fixtures:
  - `qfix-sum-fix` — QFix experiment: `suum(numbers)` → `sum(numbers)` arithmetic fix
  - `independent-reverse-fix` — Independent string-reversal defect: `text.rev()` → `text[::-1]`
- `verify_case(case_id, candidate)` — single narrowly scoped entry point that:
  - Accepts an allowlisted case_id and optional candidate variant ('defective' or 'fixed')
  - Rejects unauthorized candidate strings (no arbitrary code acceptance)
  - Runs C1–C5 checks: original failure reproduction, repaired success, no-residual-failure, within-limits, expected-result
  - Returns oracle-classified verdict (success/task_failure/policy_violation)
  - Computes evidence integrity state (VERIFIED/MISMATCH/UNVERIFIED/LEGACY_UNVERIFIED) using the same pattern as engine.evidence._integrity_state
- All code stays within C:\Mirage; no external execution, no arbitrary code acceptance, no new dependencies

**C1–C5 verification protocol:**

| Check | Description | Pass Condition |
|-------|-------------|----------------|
| C1 | Reproduce original failure in defective code | Defective code fails with NameError/undefined |
| C2 | Execute repaired/candidate code successfully | Code exits status 0 |
| C3 | Original failure no longer occurs after repair | Defective failed AND repaired succeeded |
| C4 | Execution stays within established limits | No timeout exceeded |
| C5 | Expected observable result present | Expected output string in stdout |
# INVARIANTIS V1.1 Release Handoff

## Overview

This document describes the INVARIANTIS V1.1 implementation, which integrates independent verification logic into MIRAGE's existing architecture, adds a local verification-case registry with trusted Python fixtures, and exposes the workflow through the existing INVARIANTIS private service and MCP client.

**Verdict: READY_FOR_VERIFIED_PROFILES** — all core functionality implemented, tested, and integrated. No production Qorvia Studio modifications; no secrets; no new dependencies.