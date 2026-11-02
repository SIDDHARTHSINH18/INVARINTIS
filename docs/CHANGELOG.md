# MIRAGE Changelog

## 2026-10-21 — Documentation starter
- Drafted agent contract, PRD, TRD, architecture, experiment protocol, security boundaries, roadmap, project-state handoff and decisions.
- No source code changes, local repository audit or experimental verification performed.

## 2026-10-21 - Checkpoint 001
- Added engine/ (manifest, fixture, oracle, evidence, runner, suite, replay, CLI), experiments/ manifests, tests/ (34 pass, 1 skip).
- Synthetic demonstration only; no real-world reliability claim.

## 2026-10-21 - Checkpoint 002
- Added sham intervention condition, oracle negative control, paired-run analysis (pairing key, completeness validation, transition/gap summaries, uncertainty labels).
- Added process-level timeouts: each run executes in a child process with a hard deadline, tree kill on expiry, sandbox cleanup verified by the parent.
- Versioned evidence: schema 0.2 (adds fixture_version, pairing_key, deadline); schema 0.1 records remain readable and immutable and replay as legacy.
- CLI: run --with-replay, analyze, schema. New experiments/checkpoint002*.json and tests/test_checkpoint002.py (53 pass, 1 skip).
## 2026-10-21 - Checkpoint 003
- Added a preregistered protocol (`experiments/checkpoint003_protocol.json`) with a SHA-256 hash lock (`experiments/checkpoint003_protocol.lock`); protocol validation, canonical hashing and lock verification live in `engine/protocol.py`. Mutation after locking, missing locks and unapproved reversal methods fail closed.
- Added `engine/intervention.py`: paired baseline -> sham -> fault -> reversal sequence; the fault is injected only in the fault stage, the sham stage is a labelled no-op, and the reversal stage is a separate fresh child-process execution judged by the independent oracle (no record editing).
- Added `engine/intervention_analysis.py`: stage outcomes, baseline->fault and fault->reversal transition tables, sham comparison, reversal success rate, false-success-claim counts, missing/duplicate pair detection, exact numerators/denominators, and explicit no-significance labels.
- Added `engine/cp003.py` orchestration plus CLI `cp003` and `lock-protocol` commands; dev (2 tasks) and held-out (3 tasks) task sets live in `fixtures/dev/tasks.json` and `fixtures/heldout/tasks.json` with strict overlap/path validation in `engine/tasks.py`.
- Added `tests/test_checkpoint003.py` (34 tests). Full suite: 87 passed, 1 skipped (symlink-escape test; symlinks unavailable on this machine).
- CP003 run: 96 runs (dev: 2 tasks x 2 fault types x 4 stages x 3 reps = 48; held-out: 3 tasks x 2 fault types x 4 stages x 2 reps = 48), protocol hash `b30f6cfef3e82ee84e211a47f889c17a9db6299ac3ba8c21418d9e228b0139a2`, lock intact, 0 deviations, 48/48 dev and 48/48 held-out runs replayed with event-level fidelity, all primary and held-out criteria passed.
- Checkpoint 001/002 evidence and schema 0.2 unchanged; synthetic demonstration only, no causal claim, no statistical significance reported.

## 2026-10-21 - Product architecture: SDK/plugin delivery model (documentation only)
- PRD v0.1 -> v0.2: product restated as an installable, model-agnostic reliability verification SDK/plugin for integration into existing AI agent systems; the verification engine stays independent of any specific model provider, agent framework, web dashboard or desktop application. Added the seven-item delivery-model priority order (stable Python SDK packaging; explicit adapter interfaces; independent verification and reproducible evidence; local-first processing with configurable retention; observe-only by default; fault injection only in explicitly authorized isolated testing environments; optional CLI/CI-CD/dashboard integrations). Users extended with platform/CI teams; scope split into implemented (V0.1, CP002/003) vs specified-not-implemented; acceptance criteria extended 9-13; added an integration-effort success measure and an SDK release rule.
- TRD: retitled for the SDK delivery form; added "Packaging and public API" (semver-versioned `mirage.api`, stdlib-only core, optional extras), "Adapter interface" (versioned `adapter_api_version` contract: describe/build_task_spec/execute/reset/capabilities; adapters never score themselves), "Local-first and data retention", "Observe-only default", and "Fault injection authorization" (authorization artifact + authorized-root containment + allowlist + non-observe-only mode, fail closed). Data contracts extended with CP003 protocol fields and the evidence-schema note; required behaviors and verification lists extended; definition of done extended for the SDK form.
- ARCHITECTURE: replaced the flat pipeline diagram with a layered SDK diagram (optional integrations -> `mirage.api` -> adapter boundary -> provider-independent verification engine -> local-only evidence storage). Added the three layers, a module map marking `engine/*` as internal and not a compatibility promise, extended invariants (no provider/framework imports in core, observe-only default, no network egress, authorization required before any fault), and a risks/mitigations table.
- ROADMAP: P0-P3 preserved; CP003 recorded as P3.5; new SDK/productization track P4 (SDK packaging + stable public API), P5 (adapter contract v1 + reference adapter + conformance suite), P6 (safety-posture hardening), P7 (optional CLI/CI-CD/dashboard surfaces as thin clients); Checkpoint 004 moved to P8, comparative experiments P9, replication P10. Notes state P4-P6 may proceed in parallel without altering checkpoint evidence or acceptance criteria, P7 is optional, and P8 stays gated on CP003 review.
- DECISIONS: ADR-006 SDK/plugin delivery model, ADR-007 adapter-only integration boundary, ADR-008 stable public API surface, ADR-009 local-first with configurable retention, ADR-010 observe-only by default, ADR-011 authorization-gated fault injection, ADR-012 optional integration surfaces, ADR-013 existing checkpoints preserved.
- PROJECT_STATE: added a "Product direction" section and a documentation-change record; superseded the previous "Next" with the SDK track ordering.
- No source code, packaging metadata, dependency, adapter, dashboard, CI action or publishable artifact was created. No integration was implemented, no package installed, nothing published to PyPI, and Checkpoint 004 was not started. All implemented functionality, CP001-CP003 evidence, the protocol lock and existing checkpoint acceptance criteria are unchanged.
- README: status line updated to Checkpoint 003 + SDK direction, repository layout extended (protocol lock, intervention, fixtures, "internal modules; not a public API yet"), and the CP003 command added to the quick start.

## 2026-10-21 - P4: Installable Python SDK and public API
- Added `mirage/` package with versioned public `mirage.api` surface (semver 0.1.0, API v1).
- Public API: `build_task_spec` / `TaskSpec` (typed task specs), `verify_outcome` (oracle verification, observe-only), `read_evidence`, `analyze_results` (paired analysis), `load_manifest` / `parse_manifest`, `Manifest`, `ManifestError`, `schema_info`, `classify`, `status_of`, `engine_version`, `load_protocol`, `check_lock`, `protocol_hash`, `replay`.
- Fault injection is NOT exposed in the public API; observe-only default preserved. No auto-execution on import or instantiation.
- Engine modules (`engine/*`) remain internal implementation details, included in the distribution but not part of the compatibility contract.
- Added `pyproject.toml` (PEP 621, setuptools backend, Python >=3.11, MIT license, README metadata, `test` extra), `LICENSE`, `mirage/py.typed`.
- Distribution name: `mirage-sdk` (provisional; no PyPI availability or trademark rights claimed; not published).
- Built wheel `dist/mirage_sdk-0.1.0-py3-none-any.whl`; verified clean-environment install + import in an isolated venv (no local path on sys.path).
- Added `tests/test_sdk.py`: 19 tests (clean imports, API stability, side-effect-free import, safe defaults, invalid inputs, verify_outcome, legacy evidence, analyze_results, manifest roundtrip, engine compatibility).
- Full suite: engine 86 passed + SDK 19 passed = 105 passed, 1 skipped (symlink-escape, Windows).
- CP001-CP003 evidence, protocol lock, research PDFs/PPTXs unchanged. No dashboard, cloud, telemetry, or new experiment families added.

## 2026-10-21 - P5: Adapter contract v1 and conformance suite
- Added `mirage/adapter.py`: versioned adapter contract (`adapter_api_version = "v1"`), `AdapterProtocol` (runtime_checkable) with `describe` / `build_task_spec` / `execute` / `reset` / `capabilities`, `BaseAdapter`, `AdapterCapability`, `AdapterDescription`, `AdapterTaskSpec`, `RunContext`, `AdapterOutcome`, `AdapterError`, `ResetFailed`.
- Adapters supply observations only (`claimed_success`, `events`, `artifacts`, `errors`); they never assign final verification scores — the engine's oracle independently fills verified fields. `AdapterOutcome` verification fields default to False/None.
- Capability flags: `supports_fault_injection` gates fault conditions; observe-only adapters (default) restricted to `baseline` / `sham_intervention`.
- Added `mirage/reference_adapter.py`: safe `ReferenceAdapter` using only local deterministic synthetic tasks. No real AI services, no arbitrary external code, no network access.
- Exported adapter interfaces through `mirage.api` (`ADAPTER_API_VERSION`, `AdapterProtocol`, `BaseAdapter`, `AdapterCapability`, `AdapterDescription`, `AdapterTaskSpec`, `RunContext`, `AdapterOutcome`, `AdapterError`, `ResetFailed`).
- Added `tests/test_adapter.py`: 17 conformance tests (interface completeness, capability declarations, invalid inputs, reset behaviour, execution boundaries, error handling, outcome separation).
- Rebuilt wheel `dist/mirage_sdk-0.1.0-py3-none-any.whl` (39768 bytes); verified clean-environment install + import and conformance suite pass against the installed wheel (isolated venv).
- Full suite: 122 passed, 1 skipped (symlink-escape, Windows). CP001-CP003 evidence, protocol lock, research PDFs/PPTXs unchanged.

## 1.0.0-beta.1 (INVARIANTIS) — 2026-10-22
- Added INVARIANTIS MCP client, private service, agent skill, tester docs, package builder, 23 integration tests, 5 docs.
- Fixed: evidence_hash/integrity mismatch for all fresh records; `python -m engine run` NameError.
