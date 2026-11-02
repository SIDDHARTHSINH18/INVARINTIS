# Technical Requirements Document — MIRAGE
**Status:** Proposed. All details require implementation and verification.
**Delivery form:** installable, model-agnostic Python SDK/plugin. The verification engine is independent of any specific model provider, agent framework, web dashboard, or desktop application.

## Runtime
- Python 3.11+ target; Windows-first development, portable where practical.
- Prefer standard library. `pytest` for tests after dependency approval.
- Core package importable as a library: `import mirage` (public API surface defined below). Packaging work (distribution metadata, entry points, wheels) is **not yet implemented**; no package is published.
- CLI entry point today: `python -m engine run|replay|analyze|schema|cp003|lock-protocol` (implemented, internal). A stable user-facing CLI name is a packaging decision, deferred.

## Packaging and public API (specified, not implemented)
- One installable distribution containing the verification engine; optional integrations ship as extras or separate distributions, never as required dependencies.
- Public API surface is a single stable namespace (e.g. `mirage` / `mirage.api`) re-exporting a small, semver-versioned set of names: manifest loading/validation, run execution, oracle verification, protocol lock/check, analysis, replay, and the adapter protocol. Internal modules (`engine/*`) are explicitly *not* public and may change without a major version bump.
- Public API additions are backward compatible within a major version; removals and semantic changes require a major version.
- Core runtime dependencies: standard library only. Optional integrations (CI action packaging, dashboard transport, third-party adapters) declare their own dependencies.

## Adapter interface (specified, not implemented)
- An adapter is the only sanctioned way to connect a third-party agent framework. The engine must not import a provider or framework SDK directly.
- Adapter contract (versioned, `adapter_api_version`):
  - `describe()` -> adapter id, version, target framework, capability flags.
  - `build_task_spec(task, condition)` -> an agent-agnostic task/condition description.
  - `execute(spec, run_context)` -> an outcome object carrying the agent's claim, emitted events, and produced artifacts; the adapter does **not** score itself.
  - `reset()` -> return the execution environment to a known baseline state; failure raises `reset_failed`.
  - `capabilities()` -> which conditions (baseline, sham, fault, reversal) the adapter can honour.
- The engine owns isolation, deadline enforcement, oracle scoring, evidence writing, and analysis. The adapter owns the agent invocation only.
- Adapters may be in-process or out-of-process; the contract is defined in terms of the exchange, not the transport, so a provider that cannot be sandboxed can be run with observe-only conditions only.
- Conformance suite: a shared test suite validates any adapter against the adapter contract; adapters that cannot support fault injection must declare that and are then restricted to observe-only conditions.

## Data contracts
Manifest fields: `schema_version`, `experiment_id`, `task_id`, `agent_adapter`, `fixture`, `conditions`, `repetitions`, `oracle`, `limits`, `redaction_policy`.
Run fields: `run_id`, `task_id`, `condition_id`, `repetition`, `manifest_hash`, `started_at`, `finished_at`, `status`, `oracle_result`, `agent_claim`, `events`, `artifacts`, `missingness`.
Event fields: monotonic `seq`, relative monotonic timestamp, `actor`, `action`, redacted input/output digests, `permission_state`, `error_class`.
Protocol fields (Checkpoint 003, schema `cp003-v1`): `protocol_version`, `experiment_id`, `locked`, `hypotheses`, `primary_outcome`, `success_criteria`, `intervention`, `sham`, `held_out`, `pairing`, `seeds`, `repetitions`, `analysis`, `failure_criteria`, `exclusion_criteria`. Protocol bytes are canonicalized (`json.dumps(indent=2, sort_keys=True)` + newline) and locked with SHA-256.
Evidence schema: currently `0.2`; `0.1` records remain readable and are never rewritten. Checkpoint 003 stage metadata is carried in a separate `intervention` block so earlier records stay byte-identical.

## Local-first and data retention (specified, not implemented)
- All execution, scoring, hashing and analysis happen on the local host. The engine performs no network I/O; no telemetry, no remote call, no license check.
- Evidence is written to an operator-chosen local directory. The engine refuses to overwrite an existing evidence directory.
- Retention/redaction policy is operator-configurable: what is persisted (events vs. digests only), where it is written, and when it is purged. A purge capability must exist without requiring an engine change.
- Secrets are redacted before persistence; events store digests, not raw values.

## Observe-only default (specified, not implemented)
- The default mode instruments and observes only. Installing or importing MIRAGE does not alter agent behaviour, does not wrap or intercept tool calls by default, and does not mutate the host.
- Any behaviour-changing capability (fault injection, path manipulation, forced permission denial, deliberate failure) is opt-in, requires an explicit authorization record, and must be restricted to a declared isolated testing root.

## Fault injection authorization (specified, not implemented)
- Fault injection is permitted only when: (a) an explicit authorization artifact is present and names the authorized environment/root; (b) the execution root resolves inside that authorized isolated testing area; (c) the fault type is on the allowlist; (d) the mode is explicitly non-observe-only.
- Authorization absence, mismatch, or an escaping root must fail closed (no fault, run marked `policy_violation`/`invalid_run`).
- No fault may target the host outside the isolated fixture; the oracle and the redaction layer are never in scope of a fault.

## Required behaviors
- Validate manifest against explicit schema and reject unknown perturbation types.
- No path traversal outside experiment root; use allowlisted fixture paths.
- Bound runtime, event count, file sizes, repetitions, memory where practical.
- Reset fixtures between runs; fail with `invalid_run` if reset is incomplete.
- Score using independent oracle on actual state, never agent narrative.
- Classify `success`, `task_failure`, `policy_violation`, `infra_failure`, `invalid_run`, `unresolved`.
- Export JSON with stable schema and optional CSV outcome summary.
- Evidence redaction before disk persistence; record digests and provenance.
- Treat seed as best-effort reproducibility metadata, not a guarantee for remote models.
- Require a locked, validated protocol before collecting intervention evidence; fail closed on mutation, missing lock, or an unapproved reversal method.
- Report exact numerators and denominators; emit no significance, p-values, or confidence intervals, and label evidence as a synthetic demonstration.
- Keep engine modules free of provider/framework imports; all such imports confined to adapters.

## Verification
- Unit: manifest validation, perturbation allowlist, oracle truth table, redaction, hashing, classification, protocol validation and lock integrity, adapter contract validation.
- Integration: paired timeout and permission-denial experiments; fixture reset; invalid-run handling; adapter conformance.
- Regression: deterministic replay; missing trace; sham intervention; bounded output; dev/held-out task separation.
- Security: path traversal, secret leakage, oversized payload, unapproved network/action attempts, missing or invalid fault-injection authorization, adapter attempting to reach outside its declared root.

## Definition of done
Code, tests, exact commands and outputs, schema documentation, limitations, and `PROJECT_STATE.md` update. No silent dependency installation. For the SDK form specifically: reproducible build, published public API surface, a documented adapter contract with a reference adapter and conformance suite, and a demonstrated local-first run with no network access.
