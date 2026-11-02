# Product Requirements Document — MIRAGE
**Version:** 0.2 | **Status:** Proposed | **Product type:** Model-agnostic agent reliability verification SDK/plugin

## Product statement
MIRAGE ships as an installable, model-agnostic **reliability verification SDK/plugin** that is integrated into existing AI agent systems. The verification engine is independent of any specific model provider, agent framework, web dashboard, or desktop application: it consumes an adapter contract, verifies outcomes with an independent oracle, and emits a reproducible evidence package.

MIRAGE is a library first. CLI, CI/CD and dashboard integrations are optional consumers of the same engine, never part of the core.

## Problem
A tool-using AI agent can pass a controlled evaluation but fail when runtime, permissions, tools, or state differ. Ordinary success reports and model explanations are insufficient evidence of real-world task completion or failure cause. Teams integrating an agent into a product need a way to *verify* claimed task completion, and to *localize* a failure to an intervention — without adopting a specific provider, framework, or hosted service.

## Users
- Primary: AI reliability researchers and agent developers embedding MIRAGE into their agent stack.
- Secondary: engineering teams testing local or sandboxed agent deployments.
- Secondary: platform/CI teams that want a verification step in an existing pipeline.

## Core outcome
Given a declared task, independent acceptance oracle, controlled baseline, and allowlisted environment variant, MIRAGE outputs comparable outcomes, event traces, and a reproducible, privacy-reviewed evidence package — from any conforming adapter, on the customer's own machine, with no data leaving the environment unless the operator configures it.

## Delivery model (priority order)
1. **Stable Python SDK packaging.** A single installable distribution with a narrow, stable public API surface. Semantic versioning for the public API; internal modules may change freely.
2. **Explicit adapter interfaces.** Third-party agent frameworks integrate through a documented, versioned adapter contract. The engine never imports a provider SDK directly.
3. **Independent verification and reproducible evidence.** Oracle-based scoring, immutable evidence files, deterministic replay reporting.
4. **Local-first processing and configurable data retention.** All execution and scoring happen locally. Retention, redaction and purge are operator-configurable; the SDK never phones home.
5. **Observe-only operation by default.** Installing MIRAGE changes no agent behaviour. Mutations (including fault injection) are opt-in.
6. **Fault injection exclusively in explicitly authorized, isolated testing environments.** Injected faults require an explicit authorization record naming an authorized environment and an isolated execution root; the default posture forbids them.
7. **Optional CLI, CI/CD, and visual dashboard integrations.** Each is a thin client over the SDK and is not required for core use.

## V0.1 in scope (implemented, synthetic)
- Machine-readable manifest with task ID, configuration, condition, repetition, expected outcomes, and safety limits.
- Deterministic synthetic agent fixture and two perturbations: tool timeout and permission denial.
- Independent checks of actual final state and permission policy.
- Run isolation and reset between repetitions.
- Structured events and redacted, bounded evidence.
- Paired baseline/variant outcome table with clear denominators.
- Replay of synthetic failures with recorded fidelity and limitations.
- CLI execution, JSON report, automated unit/integration tests.

## Checkpoint 002/003 scope (implemented, synthetic)
- Sham intervention and oracle negative control; process-level deadlines with child-process isolation and sandbox cleanup.
- Preregistered protocol with a locked SHA-256 hash; fail-closed validation.
- Paired baseline→sham→fault→reversal intervention with a fresh, independently verified reversal execution.
- Held-out task set with strict separation checks, and exact numerator/denominator reporting with no significance claims.

## Next scope (specified, not implemented)
- Installable SDK distribution and a stable public API surface.
- Published adapter contract (versioned) with at least one reference third-party adapter.
- Operator-configurable retention/redaction policies.
- Authorization-gated fault injection in isolated test environments.
- Optional CLI re-packaging, CI action, and local dashboard as thin clients.

## Explicitly out of scope
- Foundation-model training or fine-tuning.
- Universal failure detection, universal causal diagnosis, autonomous production repair.
- Any provider-specific model API baked into the core engine.
- Hosted SaaS dependency, mandatory telemetry, or a required cloud component.
- Browser/desktop application as the primary product form.
- Any live integration with a specific external agent system (e.g. ENMA) until the independent fixture engine passes acceptance gates and a conforming adapter exists.
- Publication claims, patents, or novelty claims without a systematic comparison.

## Acceptance criteria
1. Re-running a fixed fixture under fixed conditions yields the same externally scored result.
2. Timeout and permission denial are applied only to declared, sandboxed operations.
3. A false self-reported success is flagged when final-state oracle fails.
4. Missing/incomplete trace is surfaced, never silently treated as success.
5. Each run records manifest version, task ID, condition ID, run ID, timestamps, outcome and evidence hashes.
6. Replay distinguishes reproduction success from exact event-level fidelity.
7. A negative-control intervention is available before making any causal attribution claim.
8. Tests and command output are recorded in the project state; no unverified performance claims.
9. The engine is provider- and framework-agnostic: no provider SDK is imported by core modules, and all third-party integration is confined to the adapter boundary.
10. Default posture is observe-only: importing or installing MIRAGE changes no agent behaviour and performs no network access.
11. The SDK is installable and importable as a library, with a documented stable public API surface separate from internal modules.
12. Evidence retention and redaction are operator-configurable, and local-first operation holds: no data leaves the host unless the operator configures an export.
13. Fault injection is refused unless an explicit authorization is present and the execution root is an authorized isolated testing environment.

## Success measures (to be measured, not assumed)
- Detection lift over baseline tests at fixed execution budget.
- Reproduction rate and replay fidelity.
- False-positive and missed-failure rates on seeded faults.
- Added runtime/cost per reproducible discovery.
- Attribution precision with blinded or independently known ground truth.
- Integration effort for a new agent framework: time and lines of code to implement a conforming adapter, and adapter conformance-test pass rate.

## Release rule
V0.1 is a research prototype, not a safety guarantee. Release only after passing tests, evidence audit and documented limitations. An SDK release additionally requires that the packaging is reproducible, the public API is versioned, and no optional integration is required for core operation.
