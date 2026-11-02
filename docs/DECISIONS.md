# Architecture Decision Record Index

## ADR-001 — Independent repository
**Decision:** Keep MIRAGE rooted at `C:\MIRAGE`, separate from ENMA, MeritOS and Qorvia. **Rationale:** Model-agnostic validation and clean experimental isolation.

## ADR-002 — Documentation-first
**Decision:** Create PRD, TRD, architecture, experimental protocol and agent contract before coding. **Rationale:** Reduce context waste and prevent inconsistent implementation.

## ADR-003 — Synthetic fixture first
**Decision:** Start with deterministic isolated agent fixture and timeout/permission variants. **Rationale:** Validate infrastructure before drawing scientific conclusions.

## ADR-004 — Evidence over narratives
**Decision:** Independent final-state oracles and intervention controls take priority over model self-reports. **Rationale:** Prevent unsupported success and causal claims.

## ADR-005 — No unapproved mutation
**Decision:** Preserve existing research files, no automatic pushes or production actions. **Rationale:** Protect work and maintain review gates.

## ADR-006 — SDK/plugin as the primary delivery model
**Decision:** MIRAGE ships as an installable, model-agnostic reliability verification SDK/plugin integrated into existing agent systems. The verification engine remains independent of any specific model provider, agent framework, web dashboard, or desktop application. CLI, CI/CD and dashboard integrations are optional thin clients over the same engine.
**Rationale:** Integrators already own their agent stack and their data. A library they can embed avoids framework lock-in and keeps the verification core reusable across agents. A dashboard or app would make the product dependent on a specific deployment model and would conflict with local-first operation.
**Status:** Accepted. Supersedes the V0.1 framing of MIRAGE as a standalone toolkit.

## ADR-007 — Adapter-only integration boundary
**Decision:** Third-party agent frameworks integrate exclusively through a documented, versioned adapter contract. The engine never imports a provider or framework SDK, and adapters never score themselves — the engine's oracle remains independent.
**Rationale:** Keeps the core model-agnostic and keeps the oracle beyond the reach of the system under test. A versioned contract makes the integration surface reviewable and stable while internals evolve.
**Status:** Accepted (contract specified; reference adapter and conformance suite not yet implemented).

## ADR-008 — Stable public API surface
**Decision:** Expose a narrow, semver-versioned public API (`mirage.api`) over the internal `engine/*` modules. Internal modules are explicitly not a compatibility promise.
**Rationale:** Packaging a moving internal layout would create an accidental compatibility contract. A curated namespace gives integrators stability without freezing internals.

## ADR-009 — Local-first with configurable retention
**Decision:** All execution, scoring, hashing and analysis run locally. No network egress, no telemetry, no required cloud dependency. Evidence is written to an operator-chosen local directory; retention depth, redaction and purge are operator-configurable.
**Rationale:** Agent traces contain sensitive data. Keeping processing on the customer's host is both a privacy property and a deployment simplification. Retention must be configurable so integrators can meet their own policy obligations.

## ADR-010 — Observe-only by default
**Decision:** Installing or importing MIRAGE changes no agent behaviour. Any behaviour-changing capability is opt-in and explicitly authorized.
**Rationale:** A verification tool that alters behaviour by default is unsafe to install in production paths. Observe-only is the only posture that is safe to ship as a default.

## ADR-011 — Authorization-gated fault injection
**Decision:** Fault injection is permitted only with an explicit authorization artifact naming an authorized environment, an execution root contained within that authorized isolated testing area, an allowlisted fault type, and a non-observe-only mode. Any missing or mismatched condition fails closed.
**Rationale:** Fault injection is the highest-risk capability in the product. Containment plus explicit authorization prevents it from ever reaching a production system, and fail-closed behaviour keeps the guarantee testable.

## ADR-012 — Optional integration surfaces
**Decision:** CLI, CI/CD action and visual dashboard work is deferred and treated as optional. None may become a runtime dependency of the core, and none may be required to use the SDK.
**Rationale:** Keeps the core shippable and provider-agnostic, and prevents UI concerns from leaking into the verification engine.

## ADR-013 — Existing checkpoints preserved
**Decision:** The change of delivery model is documentation-only. Implemented functionality, experiment evidence, protocol locks, evidence schema `0.2`, and all Checkpoint 001–003 acceptance criteria remain unchanged and authoritative.
**Rationale:** Product direction must not silently invalidate experimental records or their acceptance gates. Packaging and integrations are added *around* the verified core, not in place of it.
