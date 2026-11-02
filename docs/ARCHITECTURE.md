# MIRAGE Architecture — SDK-first, provider-agnostic

**Shape:** one installable Python SDK whose verification engine is independent of any model provider, agent framework, web dashboard, or desktop application. Optional CLI, CI/CD and dashboard surfaces are thin clients over the same engine.

```text
+--------------------------------------------------------------+
|  Integrations (optional, non-core)                           |
|  CLI  |  CI/CD action  |  local dashboard                     |
+-----------------------------+--------------------------------+
                              |  (consume public SDK API only)
+-----------------------------v--------------------------------+
|  mirage.api  -  stable, semver-versioned SDK surface         |
+-----------------------------+--------------------------------+
                              |
  Agent system ------->  +----v-------------------------------+
  (any framework)         |  Adapter boundary (versioned)      |
                         |  describe / build_task_spec /        |
                         |  execute / reset / capabilities      |
                         +-----------------+-------------------+
                                           |
+-----------------------------+-----------v--------------------+
|  Verification engine (provider-independent)                  |
|                                                              |
|  manifest -> validator -> orchestrator                       |
|                 |              |                              |
|                 |        isolation / reset                   |
|                 |              |                              |
|                 |        adapter invocation                   |
|                 |              |                              |
|                 |    safe perturbation layer                  |
|                 |    (authorization-gated)                    |
|                 |              |                              |
|                 |    independent oracle engine                |
|                 |              |                              |
|                 |    trace + redaction + digests               |
|                 |              |                              |
|                 |    paired / divergence analysis             |
|                 |    replay + sham control                     |
|                 +--------------+------------------------------+
|                                |                              |
|                       +--------v-------------+                |
|                       |  evidence bundle     |                |
|                       +----------------------+                |
+-----------------------------+--------------------------------+
                              |
+-----------------------------v--------------------------------+
|  Local-only storage: evidence dir, retention & purge policy  |
|  No network egress, no telemetry                            |
+--------------------------------------------------------------+
```

## Layers

### 1. Adapter boundary (the only integration point)
Third-party agent frameworks plug in through a versioned adapter contract. The engine never imports a provider SDK, never wraps tool calls implicitly, and never modifies model weights. The adapter is responsible for invoking the agent and returning the agent's claim, emitted events, and artifacts. It is **not** responsible for scoring. Adapters declare capability flags; an adapter that cannot honour fault conditions is restricted to observe-only conditions.

### 2. Verification engine (core, provider-independent)
- `manifest`: parse/validate contracts and pin configurations.
- `orchestrator`: order matched conditions and repetitions; owns deadlines, isolation and reset.
- `protocol`: validate a preregistered protocol, canonicalize its bytes, lock/verify a SHA-256 digest (Checkpoint 003, implemented).
- `perturbations`: allowlisted timeout and permission denial, **authorization-gated** and confined to the isolated testing root.
- `oracles`: independent final-state and policy assertions; never reachable by a perturbation.
- `tracing`: ordered, bounded events with provenance and redaction.
- `analysis`: paired differences, transitions, missingness, exact numerators/denominators; no significance claims.
- `replay`: reproduce recorded conditions; quantify fidelity; include sham control.
- `reporting`: machine-readable reports with limitations and hashes.
- `cp003`: checkpoint-003 orchestration, criteria evaluation and replay checks (implemented).

### 3. Evidence and retention
Evidence is a local, append-only artifact: manifest hash, protocol hash, run records, events (redacted), digests, and analysis. Schema is currently `0.2`; `0.1` records stay readable and are never rewritten. Retention, redaction depth and purge are operator-configurable. No data leaves the host unless the operator configures an export.

## Module map (current repository)
`engine/manifest.py`, `engine/protocol.py`, `engine/tasks.py`, `engine/runner.py`, `engine/child.py`, `engine/isolated.py`, `engine/fixture.py`, `engine/controls.py`, `engine/oracle.py`, `engine/evidence.py`, `engine/analysis.py`, `engine/replay.py`, `engine/intervention.py`, `engine/intervention_analysis.py`, `engine/cp003.py`, `engine/suite.py`, `engine/cli.py`.
These are **internal** modules today. A future `mirage` package will expose a curated public API over them; the modules themselves are not a compatibility promise.

## Architectural invariants
No agent can modify its own scoring oracle. No perturbation can target the host outside the isolated fixture. No inference of intention from behavioral divergence. No causal certainty from a single successful replay. **No core module imports a model provider or agent framework.** Fault injection never occurs without explicit authorization. Observe-only is the default posture. No network egress from the engine.

## Architectural risks and mitigations
| Risk | Mitigation |
|---|---|
| Adapter contract leaks provider specifics into the core | Core imports restricted to the standard library; adapters live outside the core package and are validated by a conformance suite |
| Evidence leaks sensitive payloads | Redaction before persistence; digests not raw values; configurable retention and purge |
| Users run fault injection against production | Authorization artifact + authorized-root containment check; fail closed |
| Public API churn breaks integrators | Semver policy on a narrow `mirage.api` surface; internal modules explicitly unstable |
| Local-only operation blocks team workflows | Optional export/reporting surfaces built on the same local evidence, never on a required cloud dependency |

