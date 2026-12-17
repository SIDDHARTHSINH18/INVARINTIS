# INVARIANTIS Execution Report

## Executive Summary
- Target: <agent/workflow/project under test>
- Objective: <what reliability question this experiment answers>
- Date: <ISO date>
- Overall result: <VERIFIED | FAILED | PARTIALLY_VERIFIED | SIMULATED | BLOCKED | NOT_TESTED | INCONCLUSIVE>
- Most important limitation: <one line>

## Environment
- Agent identity: <if known, else "unknown">
- Model/version: <if available>
- Host platform: <e.g. Claude Code, local terminal>
- Capabilities available: <list from references/verification-patterns.md>
- Relevant permissions: <...>
- Test configuration: <...>
- Declared single-factor change(s) (stated before execution): <...>
- Observed differences (after execution): <...>
- Verification performed by: <same agent/context that made the claim | separate agent | unknown>

## Test Results
| Scenario ID | Baseline result | Variant result | Independent verification | Execution status | Evidence reference |
|---|---|---|---|---|---|
| | | | | | |

## Failure Analysis
(Only if something diverged or a claim was false.)
- Observed failure: <...>
- Suspected mechanism: <infrastructure fault | invalid oracle | agent policy violation | agent decision failure | false-success claim>
- Evidence supporting it: <...>
- Alternative explanations considered: <...>
- Reproduction status: <reproduced | not attempted | could not reproduce>
- Confidence and limitations: <...>

## Recommendations
- Recommended correction: <...>
- Priority: <...>
- Required further verification: <...>
- Remaining risks: <...>

## Reproducibility
- Test configuration: <reference to experiment-manifest.json>
- Task definition: <...>
- Environment manifest: <...>
- Relevant hashes: <...>
- Redacted logs: <...>
- Reproduction steps: <...>
- Cleanup status: <done | not needed | pending — if pending, say why>
