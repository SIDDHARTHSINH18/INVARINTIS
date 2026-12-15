# OPERATIONAL_ARCHITECTURE.md

## Layers (unchanged boundary, one new layer added)
```
Compatible AI agent (Claude Code, Codex, any agent with filesystem+terminal)
        |
        v
skill/invariantis/SKILL.md  — prose contract: DISCOVER..REPORT workflow,
        |                      status vocabulary, scenario library
        |
        +--> skill/invariantis/tools/   [NEW, this pass]
        |      evidence.py / experiment.py / decision.py / benchmark.py / cli.py
        |      Optional accelerator for EXECUTE -> VERIFY -> CLASSIFY.
        |      stdlib-only, no network, no remote dependency.
        |
        +--> invariantis_mcp/   [unchanged]
               Thin, optional JSON-RPC stdio client. Forwards 3 tools to the
               private remote MIRAGE/evidence/oracle service for the 3 built-in
               demo scenarios only. No local engine. BLOCKED here: no
               credentials/URL configured (see REMOTE_INTEGRATION_STATUS.md).
```

## Why `tools/` does not become "a local engine"
The brief that started this pass explicitly forbids inventing a local
replacement for the private MIRAGE engine. The distinction this
implementation draws: MIRAGE/the remote service is an *oracle* — it runs a
scenario end-to-end on its own infrastructure and decides what happened.
`tools/` is not an oracle; it has no scenario runner and no opinion about
what a target system should do. It only answers three narrow, mechanical
questions about evidence the agent *already produced with its own tools*:
"does this hash still match the file," "did baseline/variant change more
than one declared factor," and "given those two answers, is this evidence
admissible." None of that requires knowing anything about the target
system, which is exactly what makes it safe to keep local and generic.

## Data flow for one run
1. Agent (not `tools/`) performs DISCOVER/INSPECT/EXECUTE using its own
   filesystem/terminal access, per `references/execution-workflow.md`.
2. Agent calls `tools.cli build-evidence` once for the baseline output file,
   once for the variant — each call hashes the real file right now and
   stamps a timestamp. Two JSON evidence records are produced.
3. Agent calls `tools.cli compare` with both records plus the declared
   condition dicts for each side.
4. Agent calls `tools.cli decide` (internally re-running verify + compare)
   to get one of the 5 admissibility decisions with reasons.
5. Agent writes the result into `templates/execution-report.md` as before —
   `tools/` does not generate the report itself; it only supplies verified
   inputs for the agent to put into it.

## Decision vocabulary boundary (3 vocabularies, never mixed)
| Vocabulary | Scope | Defined in |
|---|---|---|
| `execution_status` (7 values) | One run's outcome | `references/methodology.md` |
| Secondary vocab (`evidence_integrity`, 2 classification tags) | Per-evidence-item / failure-pattern name | `references/methodology.md` (added in the audit pass) |
| **New**: admissibility decision (5 values) | Whether a *local* evidence set, as a whole, is admissible | `tools/decision.py` |
| `release_assurance_decision` (4 values) | The *remote* MIRAGE engine's own decision about its own simulated runs | `invariantis_mcp/schemas.py` |

## What was deliberately not centralized
Orchestration/state-tracking across multiple runs (e.g. "resume run R1 at
stage 7") was not built. Each `tools.cli` call is stateless and
idempotent — it takes files/JSON in, produces JSON out, and keeps no session
state between calls. This matches the existing skill's own statelessness
(each SKILL.md-guided run is independent) and avoids introducing a new
failure mode (a corrupted state file) that nothing in this architecture had
before.
