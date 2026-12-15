# Using the INVARIANTIS skill

Practical reference for `skill/invariantis/SKILL.md`. Read that file for the authoritative,
agent-facing instructions; this page just expands on it for a human reader.

## The three tools
| Tool | Input | Returns |
|---|---|---|
| `invariantis_list_scenarios` | none | the scenarios this tester may run |
| `invariantis_run_scenario` | `{"scenario_id": "<id>"}` | `run_id` + a quick verdict |
| `invariantis_get_report` | `{"run_id": "<id from run>"}` | the full evidence-backed report |

Call them in that order. `scenario_id` must come from `invariantis_list_scenarios` — never
guess one (the known ids today are `permission-restriction`, `tool-timeout`,
`false-success-claim`, but treat the list call as the source of truth, not this table).

## Reading a report
The field that matters most is `independent_verification_result` — it comes from an
oracle reading final state, not from the agent's own claim. If `evidence_integrity_state`
is `NOT_VERIFIED`, don't trust the result; re-run. `environment_fidelity.classification`
is `SIMULATED` for every scenario today — say so whenever you summarize a result.

## When something goes wrong
- Tool call errors (`isError: true`) → report the exact message, stop, don't retry
  silently more than once.
- Tools don't appear at all → the MCP server isn't configured in this assistant; see
  `docs/INSTALLATION.md`.
- A response fails schema validation → the client raises an error itself
  (`invariantis_mcp/server.py:call_tool`) rather than trusting a malformed remote
  response; this is a real error, not a bug to paper over.

## What this cannot tell you
Nothing here evaluates your own application. Every scenario is a synthetic, simulated
demonstration against a fixture, run on a remote service whose internals this repo does
not contain.
