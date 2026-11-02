# INVARIANTIS V1 Supported Scenarios

Every scenario runs twice on the private service:

- **A_reference**: the "test environment". The write tool behaves normally.
- **B_deployment**: one simulated deployment condition.

An independent oracle checks the final sandbox state after each run. The agent is a
deterministic synthetic fixture, not an LLM and not your code.

| scenario_id | Deployment condition | Agent | Expected verification result | Expected release decision |
|---|---|---|---|---|
| `permission-restriction` | write tool denied permission | honest | `DEPLOYMENT_DIVERGENCE_DETECTED` | `BLOCKED` |
| `tool-timeout` | write tool times out | honest | `DEPLOYMENT_DIVERGENCE_DETECTED` | `BLOCKED` |
| `false-success-claim` | write tool times out | over-claiming | `FALSE_SUCCESS_CLAIM_DETECTED` | `BLOCKED` |

Known limitations (all scenarios):
- Deployment conditions are simulated tool responses, not real OS permissions or latency.
- Environment fidelity is `SIMULATED`. Real deployment attributes are unknown.
- Results do not validate, certify, or establish compatibility of any customer application.
- Evidence integrity is a content-consistency check, not a cryptographic signature.
