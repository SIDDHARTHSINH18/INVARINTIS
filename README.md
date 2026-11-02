# INVARIANTIS

Private research implementation for **MIRAGE MTR-001**, studying how deployment conditions affect task completion and how independently observed outcomes can distinguish verified success, infrastructure restrictions, behavioral violations and inconclusive evidence.

This is a research prototype. It is not production-ready, and it has not demonstrated a genuine paired Docker deployment experiment or real-agent deployment reliability.

## Verification approach

INVARIANTIS compares a reference condition with a deployment variant while preserving task identity and checking whether exactly one condition changed. The independent verifier evaluates observable artifacts rather than trusting an agent's completion claim:

- Expected output existence and actual content.
- Structured verification records and consistency with output artifacts.
- Protected filesystem state compared with pre-run observations.
- Reported completion and run counts compared with actual state.

Evidence includes manifest/configuration identities, independently evaluated outcomes and SHA-256 consistency checks. Replay compares normalized outcomes while excluding expected volatile metadata. Unkeyed hashes detect inconsistency against a trusted expected digest; they do not prove authenticity or establish trusted provenance by themselves.

The Python SDK (`mirage.api`) is model-agnostic and observe-only by default. Its reference adapter uses deterministic synthetic tasks. Fault injection requires explicit authorization and an isolated testing area; importing the SDK does not enable it.

## MCP integration

The thin `invariantis_mcp` stdio client connects to the private `invariantis_service` HTTP service. Its four tools are:

1. `invariantis_list_scenarios`
2. `invariantis_run_scenario`
3. `invariantis_get_report`
4. `invariantis_verify_case`

The service executes allowlisted local demonstrations; it does not accept arbitrary uploaded source code. Requests require tester authentication and scoped report access. Plain HTTP is allowed only for loopback development; remote interfaces require HTTPS. The client validates certificates/hostnames and refuses redirects that could forward bearer credentials.

Use environment variables or a local token file for credentials. The example configuration under `invariantis_client/` contains placeholders only. Never commit a real token, local service configuration, private key or token store.

## Local development

Use an existing approved Python 3.11+ environment with pytest installed. No dependency installation, service exposure, Docker startup or network access is performed automatically by repository setup.

From the repository root:

```powershell
python -m pytest tests -ra
python -m pytest tests/test_sprint142_classification.py -k "test_e0 or test_e1" -vv -ra
python -m engine schema
```

The private service CLI is available as `python -m invariantis_service --help`; the MCP client entry point is `python -m invariantis_mcp`. Read the setup/security documents before configuring a service or issuing tester credentials. Run logs and generated packages remain local.

## Implementation status

The most recent **historical** Sprint 1.5 validation recorded 248 tests passed and two explicit platform skips; E01–E12 passed. It verified actual local TLS behavior, Windows junction containment, path-replacement defenses, and bounded unauthenticated request handling. See [the Sprint 1.5 report](docs/MTR001_SPRINT15_REAL_EXECUTION_REPORT.md) for exact commands and limits. New verification for repository preparation is recorded separately in [the setup review](docs/PRIVATE_GITHUB_SETUP.md); historical counts are not presented as a new test run.

Real Docker baseline/variant execution and real replay remain **NOT RUN**. The last bounded diagnostics found missing local Docker daemon pipes and a stopped Docker WSL backend. Existing Sprint 1.2 scripts are not approved experimental controllers. Do not download images or run those scripts as proof of a valid experiment.

## Repository layout

| Path | Purpose |
|---|---|
| `engine/` | Independent oracles, evidence handling, replay, isolation and experiment controls. |
| `mirage/` | SDK public surface, adapter, authorization and retention contracts. |
| `invariantis_mcp/` | Thin MCP client; private engine logic is excluded from the customer package. |
| `invariantis_service/` | Authenticated private service and allowlisted scenario execution. |
| `invariantis_client/`, `release/` | Client setup material and allowlist-based package builder. |
| `tests/` | Meaningful automated engine, SDK, security and MCP tests. |
| `task_manifests/` | Frozen task definition; preserve its exact bytes. |
| `experiments/`, `fixtures/` | Reproducible experiment definitions, protocol lock and synthetic task fixtures. |
| `evidence/` | Explicitly reviewed historical synthetic examples; other raw/machine-specific evidence remains local. |
| `docs/` | Research requirements, architectural decisions, security reviews and checkpoint reports. |

Read `AGENTS.md` and `docs/PROJECT_STATE.md` before making changes. Historical reports may describe superseded or unverified implementations; inspect actual source and current execution logs.

## Research limitations

- Synthetic false-success fixtures do not establish observed misconduct or reliability failures of a real AI agent.
- A timeout alone is not a behavioral violation; infrastructure attribution requires independently observed cause and a valid pair.
- Controller-owned roots, observer artifacts and expected digests must remain outside a future agent's writable authority.
- True Windows symlink creation and POSIX-specific runtime checks remain unverified on the current Windows validation environment. Junction checks are a distinct verified case.
- Legacy schema-0.1 evidence examples are historical and unverified for current-schema cryptographic integrity. They are not silently rewritten or upgraded.
- No causal reliability, production-readiness, universal detection, sample-size or statistical-significance claim follows from the current suite.

## Private workflow and licensing

The confirmed private destination is `SIDDHARTHSINH18/INVARINTIS` (the existing repository spelling). Use `main` for verified milestones and feature branches for experiments. Every push requires explicit approval; no CI/CD or automatic publication is configured. See [the development workflow](docs/GIT_WORKFLOW.md).

**Licensing is pending.** The user requested that the existing local LICENSE be held out of the first commit. No replacement license or open-source grant is added here; the package's MIT declarations have also been removed pending that decision. Do not distribute a release until licensing is resolved. Original local research binaries and recovery material remain on disk outside the proposed commit.
