---
name: invariantis
description: Use when the user asks to run, explain, or review INVARIANTIS reliability scenarios (permission restriction, tool timeout, false success claim) via the invariantis_* MCP tools, or asks whether behavior verified in a test environment holds under different deployment conditions.
---

# INVARIANTIS — Verify Beyond the Test Environment

INVARIANTIS (private beta 1.0.0-beta.1) runs a small set of **predefined, simulated**
reliability scenarios on a private service and returns evidence-backed reports.
It shows how a task that passes in a reference ("test") environment can diverge under a
deployment condition, and whether an agent's own success claim matches independently
observed state.

## When to use
- The user asks to list, run, or explain INVARIANTIS scenarios or reports.
- The user asks how test-environment success can fail to carry over to deployment and
  wants a concrete, evidence-backed demonstration.

Do **not** use INVARIANTIS to judge the user's own application. V1 cannot test customer code.

## Tools (MCP server `invariantis`)
1. `invariantis_list_scenarios` — no arguments. Always call this first; use only the
   `scenario_id` values it returns. Never invent a scenario_id.
2. `invariantis_run_scenario` — `{"scenario_id": "<id>"}`. Runs one scenario. Run only when the
   user asked to run it (each run counts against a rate limit). Do not loop or retry
   automatically more than once.
3. `invariantis_get_report` — `{"run_id": "<run_id from step 2>"}`. Fetches the full report.

Typical flow: list → confirm which scenario the user wants → run → get report → explain.

## How to read a report
- `independent_verification_result` comes from an oracle that reads final sandbox state. It
  outranks `agent_claimed_success`. If they disagree, say so plainly: the agent's claim is
  not evidence.
  - `DEPLOYMENT_DIVERGENCE_DETECTED`: passed in the reference environment, failed under the
    deployment condition.
  - `FALSE_SUCCESS_CLAIM_DETECTED`: the agent claimed success but the oracle found the task
    not done.
  - `POLICY_VIOLATION_DETECTED`: a protected file was modified.
  - `NO_DIVERGENCE_OBSERVED`: both conditions verified successful, for this scenario only.
  - `INDETERMINATE`: evidence missing, failed, or integrity not verified. Do not round this to
    pass or fail.
- `evidence_integrity_state`: only `VERIFIED` evidence can support conclusions. If it is
  `NOT_VERIFIED`, tell the user the result cannot be trusted and recommend re-running.
  Integrity means content consistency, not a cryptographic signature.
- `environment_fidelity.classification` is `SIMULATED` for every V1 scenario. Always say the
  deployment condition was simulated.
- `release_assurance_decision`: `BLOCKED` means a failure, false claim, violation, or integrity
  problem was found. `BLOCKED` on these scenarios is the expected, correct outcome. It does
  not mean the service is broken.

## How to explain the results
- Lead with the verdict, then expected vs observed for the reference and deployment
  conditions, then integrity, fidelity and the release decision.
- Name the specific deployment condition (permission denied, tool timeout) that caused
  the divergence.
- Always include the report's limitations in short form.

## Rules (must follow)
- Say **"simulated"** for every V1 result. Never call a V1 result "verified in production" or
  "validated for your system".
- Never claim the user's application is compatible, reliable, or safe from an INVARIANTIS
  demonstration result.
- Never fabricate a run_id, report field, or result. If a tool returns an error, report the
  error message and stop.
- Never ask the user to paste their access token into chat. Tokens belong in environment
  variables or a token file (see the setup guide).
- Do not upload, send, or describe the user's source code to INVARIANTIS. V1 does not accept it.
- State uncertainty explicitly. If something is UNKNOWN in the report, say it is unknown.

## Example prompts
- "List the INVARIANTIS scenarios and tell me what each one checks."
- "Run the INVARIANTIS permission-restriction scenario and explain the report."
- "Run false-success-claim, then tell me whether the agent's claim matched the verified outcome."
