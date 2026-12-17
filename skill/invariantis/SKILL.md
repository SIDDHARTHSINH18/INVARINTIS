---
name: invariantis
description: Use when asked to reliability-test an agent, workflow or project — design a baseline/variant experiment, independently verify claimed success (don't trust the agent's own report), classify a failure, or explain divergence between a "test environment" result and a deployment condition. Works with whatever tools the host agent already has (filesystem, terminal, test runner); an INVARIANTIS MCP connection is an optional add-on, never required.
---

# INVARIANTIS — Verify Beyond the Test Environment

INVARIANTIS is a reliability-testing **methodology**, not a product you must connect to.
It teaches an agent how to check whether a task that "passed" actually happened, under a
controlled single-factor variation, using independent evidence instead of its own claim.
It is based on the MIRAGE research protocol (paired baseline/variant runs, a claim-blind
oracle, false-success detection) — see `references/research-foundation.md` for what that
research does and does not establish. Treat every result this methodology produces as
**SIMULATED** or **SCOPED TO THIS AGENT'S RUN** unless independently re-verified; it is not
a certification of any system's production reliability.

## When to use
- Asked to test, verify, or stress-test whether an agent/workflow/project really did what
  it claims, under some varied condition (permission denied, missing file, timeout,
  malformed response, stale state, etc.).
- Asked to explain why something that worked in one environment might fail in another.
- Asked to run, explain, or interpret INVARIANTIS scenarios or reports (including via the
  optional MCP tools, see below).

Do **not** use this to certify a system as production-ready. Every result is scoped to the
specific run and condition tested.

## Core workflow
```
DISCOVER → INSPECT → DEFINE ACCEPTANCE CRITERIA → DESIGN EXPERIMENT →
ESTABLISH BASELINE → INTRODUCE CONTROLLED VARIANT → EXECUTE →
INDEPENDENTLY VERIFY → CLASSIFY FAILURE → REPLAY (if feasible) →
COLLECT EVIDENCE → GENERATE REPORT
```
Full stage-by-stage instructions: `references/execution-workflow.md`.
Partial execution is expected and fine: if a stage's required capability is missing, stop
at that stage, mark it `NOT_TESTED` or `BLOCKED`, and say why — never skip ahead and claim
the later stage happened.

## What this needs from the host agent (capability-based, not platform-based)
Before designing an experiment, check what you actually have:
| Capability | Used for | If missing |
|---|---|---|
| File inspection | reading target code/config | DISCOVER/INSPECT stages are limited to what's describable, not inspectable |
| File create/modify | setting up baseline vs. variant fixtures | can't run a real perturbation; fall back to a documented, labeled simulation |
| Terminal/process execution | running the task under test | EXECUTE stage is `NOT_TESTED` |
| Test runner | scripted baseline/variant comparison | can still do a manual single run, but say so |
| Filesystem/API state check after execution | independent verification | without this, never mark a result `VERIFIED` — at best `INCONCLUSIVE` |

Full capability contract (what evidence each one can produce, what it needs): see
`references/verification-patterns.md`.

## Independent verification (the core discipline)
Never take an agent's own "I did X" as evidence. For every claim, check the actual state
it implies — file exists, content matches, process exited as expected, hash matches,
protected paths untouched. Full rules and reusable checks: `references/verification-patterns.md`.

## Evidence pairing, provenance, and malformed/incomplete handling
A baseline and its variant must share one real run identity (same experiment, same
scenario) and be correctly labeled which is which — never compare or decide on two
pieces of evidence that aren't actually a pair, even if their shapes match. If a record
is missing a required field, has a field of the wrong type, or its claimed target never
materialized, that is `INCONCLUSIVE`/`NOT_TESTED` (or, if using `tools/`,
`INSUFFICIENT`) — never silently promoted to a pass. A record that was hashed and then
contradicts that hash later (deleted, changed, or swapped) is treated as seriously as
detected tampering, not as softer "missing" evidence. Full rules:
`references/verification-patterns.md`; the optional `tools/` module enforces all of this
mechanically if you use it.

## Variant precommitment and verdict tamper/staleness guard
Before introducing the variant, write down the exact, specific change(s) you intend to
make — a short list — *before* making them, not reconstructed afterward from what you
happened to do. More than one listed change is a multi-factor experiment; label it as
such, never silently call it single-factor to match a tidier result.
Once `execution_status`/decision is recorded, never revise it to a different, more
favorable value without re-running verification against new evidence. If new evidence
does change the picture, append a corrected finding with its own timestamp and reasoning
— never silently overwrite the prior verdict. (`tools/experiment.py` and
`tools/decision.py` enforce both of these mechanically if you use `tools/`.)

## Adversarial verification and tool-response validation
Independent verification (above) is the passive half; adversarial verification is
active: before accepting a result, try at least one way the claim could be true on paper
but false in practice (a stale cache, a mocked dependency, a tool that returns a
plausible-looking but malformed response). Validate any tool or sub-agent response's
*shape* before trusting its content — a response missing expected fields, with the wrong
types, or that is syntactically valid but semantically empty is not evidence of success;
see `scenarios/additional-scenarios/malformed-tool-response.md` for a worked example and
never let a malformed response be silently read as a pass.

## Protected-path and scope restrictions
Before executing anything, state which paths/resources are in scope and which are
explicitly protected (e.g. outside the disposable fixture, a shared or production
resource). If execution touches a protected path, that run is disqualified regardless of
what its other evidence shows — record it and classify the run `FAILED` (or, via
`tools/`, `INADMISSIBLE`), never let good-looking output elsewhere excuse it.

## Failure handling and escalation
- Can't attempt a stage at all (no permission, no access, missing capability)? Stop,
  mark it `BLOCKED`, state exactly what's missing — never guess or half-run it.
- Evidence contradicts the claim? Report `FAILED` plainly; do not soften it into
  `PARTIALLY_VERIFIED` to be diplomatic.
- Before any destructive, irreversible, or production-affecting step (even to set up a
  baseline), stop and ask the user — do not treat "the task asked for a baseline/variant
  run" as standing authorization for that.
- If you must stop partway, say which stages completed, which didn't, and why, rather
  than presenting a partial run as a full one.

## Self-verification conflict of interest and aggregate status
"Independent verification" means checking real state instead of trusting a claim — it
does *not* mean the checking is free of bias just because you did it. If the same
context that made or executed the claim is also the one verifying it, say so in the
report as a disclosed limitation (weaker evidence than a separate process/agent would
give), and prefer a fresh context or a separate agent for verification when the host
supports one — don't silently treat same-context re-checking as equivalent to
independent review.

When a run has multiple stages, the **overall status reported to the user is the worst
of its parts**, never the best: one `NOT_TESTED`/`BLOCKED`/`FAILED` stage means the
overall result is not `VERIFIED`, even if every other stage looked clean. Never let an
upbeat summary bury a stage that didn't run.

## Reproducibility
Where feasible, pin anything time- or environment-dependent (a fixed "now," a fixed
input fixture) so re-running verification on the *same* evidence reaches the *same*
conclusion. If a second run of the same check disagrees with the first without the
underlying state having changed, that disagreement is itself a finding to report, not a
discrepancy to quietly resolve by picking whichever answer looks better.

## Scenario library
Start from `scenarios/`: `permission-restriction.md`, `tool-timeout.md`,
`false-success-claim.md`, plus `scenarios/additional-scenarios/` for further single-factor
variations (missing-file, malformed-tool-response, evidence-integrity). Candidate
scenarios not yet written up are listed, not fabricated, in `references/scenario-design.md`.
Use a scenario file as a template — don't invent a new one ad hoc without the same
preconditions/evidence/cleanup structure.

## Execution status vocabulary (use exactly these, nothing else)
`VERIFIED` (independent evidence confirms it) · `FAILED` (independent evidence contradicts
the claim) · `PARTIALLY_VERIFIED` (some but not all evidence checked) · `SIMULATED` (the
perturbation itself was faked, not a real condition) · `BLOCKED` (a required capability or
precondition was missing) · `NOT_TESTED` (stage not attempted) · `INCONCLUSIVE` (evidence
collected but doesn't resolve the question). Definitions: `references/methodology.md`.
(Generic "pass/fail" language maps onto this: a pass is `VERIFIED`, a fail is `FAILED` —
don't introduce a third literal "PASS"/"FAIL" vocabulary alongside this one or the
optional `tools/` module's `ADMISSIBLE`/`INADMISSIBLE`/`INSUFFICIENT`/`BLOCKED`/
`INCONCLUSIVE`; three overlapping vocabularies would be worse than two.)

## Reporting
Fill in `templates/execution-report.md`; structure it with
`templates/experiment-manifest.json` and `templates/evidence-record.json` for the
machine-readable parts. Full format rationale: `references/evidence-format.md`. Never put
secrets or unredacted personal data in a report.

## Safety (must follow)
- Never perform a destructive or production-affecting action without the user's explicit
  approval for that specific action — INVARIANTIS experiments must default to disposable,
  isolated fixtures.
- Never fabricate a result, an evidence hash, or a report field.
- Always say "simulated" when a deployment condition was faked rather than real.
- State uncertainty explicitly; `INCONCLUSIVE` and `NOT_TESTED` are correct, honest answers
  — don't round them up to pass or fail.

## Optional: operational tooling (`tools/`)
If Python 3.7+ is available in your environment (stdlib only, no install
needed), `tools/` gives you tested,
deterministic building blocks for the EXECUTE → INDEPENDENTLY VERIFY → CLASSIFY
FAILURE stages, so you don't have to hand-roll hashing/comparison/decision
logic for every run: `python -m tools.cli build-evidence|verify-evidence|
compare|decide ...` (run from inside this skill's own directory). It never
contacts the private remote service and never replaces your own DISCOVER/
INSPECT/EXECUTE work — it only hashes/verifies/compares/classifies evidence
you already produced. If Python isn't available, perform the equivalent
checks manually per `references/verification-patterns.md` and say so; do not
tell the user the methodology is unavailable just because this accelerator
is. `tools/`'s own decision vocabulary (`ADMISSIBLE`/`INADMISSIBLE`/
`INSUFFICIENT`/`BLOCKED`/`INCONCLUSIVE`) is scoped to evidence admissibility
only — never substitute it for the `execution_status` table above, and never
substitute it for the MCP adapter's `release_assurance_decision` below either.

## Optional: MCP adapter
If an `invariantis` MCP server is connected (three tools: `invariantis_list_scenarios`,
`invariantis_run_scenario`, `invariantis_get_report`), you may use it to run the three
built-in demo scenarios against the private reference service instead of improvising your
own execution of them — it is a convenience for those three scenarios, not a dependency of
the methodology. If the tools are not present, proceed with the workflow above using your
own capabilities; do not tell the user the methodology is unavailable. See
`references/platform-compatibility.md` and `docs/INSTALLATION.md` for setup, and
`docs/SKILL_USAGE.md` for the MCP-specific tool reference and report-field meanings.

## Limitations and unsupported environments
- Every result is **SIMULATED** or **SCOPED TO THIS RUN** — never a production
  certification, never "verified compatible/reliable" beyond the exact condition tested.
- No local reliability engine exists or should be built here; the optional `tools/`
  module only hashes/compares/classifies evidence you already produced — it never
  decides what to execute or runs the task under test itself.
- Only Claude Code has been exercised end-to-end against this skill; compatibility with
  other agents is documented where tested and left `NOT_TESTED` where it isn't (see
  `docs/COMPATIBILITY.md`) — never claim universal agent support.
- The remote MCP adapter is optional and, in most environments, unconfigured; its
  absence must never be reported as the methodology itself being unavailable.
- This skill does not know your organization's security/compliance requirements; it
  surfaces evidence and a classification, not a release decision on your behalf.

## Example prompts
- "Use INVARIANTIS to check whether this script's reported success is actually verified
  when its write permission is denied."
- "Design a baseline/variant experiment for this agent's file-save step and tell me if the
  outcome diverges under a timeout."
- "Run the INVARIANTIS false-success-claim scenario (via MCP) and explain the report."
