# Proposed first commit — complete file inventory

Target: private `SIDDHARTHSINH18/INVARINTIS`. Local branch: unborn `main`. No commit, push, or remote configuration is authorized yet. After approval, preserve existing remote main commit `360e2ab3fc37a0f5e9fa8119945a997dfe7303ea` as parent; do not create a separate root history.

**147 reviewed files** are proposed below. Existing source, tests and research data are unchanged; documentation and repository/licensing configuration are the preparation changes.

## Included groups

| Group | Files |
|---|---:|
| `(root)` | 12 |
| `docs` | 37 |
| `engine` | 22 |
| `evidence` | 22 |
| `experiments` | 7 |
| `fixtures` | 4 |
| `invariantis_client` | 6 |
| `invariantis_mcp` | 4 |
| `invariantis_service` | 7 |
| `mirage` | 8 |
| `release` | 1 |
| `scripts` | 2 |
| `task_manifests` | 1 |
| `tests` | 14 |

## Every proposed file

- `.gitattributes`
- `.gitignore`
- `AGENTS.md`
- `CHANGELOG.md`
- `DOCUMENTATION_SUMMARY.md`
- `EXPERIMENT_REPORT.md`
- `README.md`
- `docs/ARCHITECTURE.md`
- `docs/CHANGELOG.md`
- `docs/DECISIONS.md`
- `docs/EXPERIMENT_PROTOCOL.md`
- `docs/GIT_WORKFLOW.md`
- `docs/INVARIANTIS_RECOVERY_FINAL.md`
- `docs/INVARIANTIS_V11_QFIX_ACCEPTANCE.md`
- `docs/INVARIANTIS_V11_RELEASE_GATE.md`
- `docs/INVARIANTIS_V11_RELEASE_HANDOFF.md`
- `docs/INVARIANTIS_V11_WEBTEK_FINAL_GATE.md`
- `docs/INVARIANTIS_V1_ARCHITECTURE.md`
- `docs/INVARIANTIS_V1_FEEDBACK_TEMPLATE.md`
- `docs/INVARIANTIS_V1_RELEASE_HANDOFF.md`
- `docs/INVARIANTIS_V1_SECURITY_REVIEW.md`
- `docs/INVARIANTIS_V1_WEBTEK_SETUP.md`
- `docs/INVARIANTIS_V1_WINDOWS_ACCEPTANCE.md`
- `docs/INativityIANTIS_V11_INTEGRATION_CLOSURE.md`
- `docs/MIRAGE_CHECKPOINT_004_1_HANDOFF.md`
- `docs/MIRAGE_CHECKPOINT_004_HANDOFF.md`
- `docs/MIRAGE_PRIVATE_BETA_PLAN.md`
- `docs/MIRAGE_STD_001_VERIFICATION_EVIDENCE_RELEASE_ASSURANCE.md`
- `docs/MTR001_30MIN_ENGINEERING_REPORT.md`
- `docs/MTR001_CODEX_RECOVERY_AND_VALIDATION.md`
- `docs/MTR001_SPRINT11_EVIDENCE_AUDIT.md`
- `docs/MTR001_SPRINT12_EXTERNAL_VALIDATION.md`
- `docs/MTR001_SPRINT12_REAL_EXECUTION_REPORT.md`
- `docs/MTR001_SPRINT13_NEGATIVE_CONTROL_REPORT.md`
- `docs/MTR001_SPRINT14_ACCURACY_REPORT.md`
- `docs/MTR001_SPRINT15_REAL_EXECUTION_REPORT.md`
- `docs/MTR001_SPRINT1_REPORT.md`
- `docs/PRD.md`
- `docs/PRIVATE_GITHUB_FILES.md`
- `docs/PRIVATE_GITHUB_SETUP.md`
- `docs/PROJECT_STATE.md`
- `docs/ROADMAP.md`
- `docs/SECURITY.md`
- `docs/TRD.md`
- `engine/.gitkeep`
- `engine/__init__.py`
- `engine/__main__.py`
- `engine/analysis.py`
- `engine/child.py`
- `engine/cli.py`
- `engine/controls.py`
- `engine/cp003.py`
- `engine/evidence.py`
- `engine/fixture.py`
- `engine/intervention.py`
- `engine/intervention_analysis.py`
- `engine/isolated.py`
- `engine/manifest.py`
- `engine/oracle.py`
- `engine/protocol.py`
- `engine/replay.py`
- `engine/runner.py`
- `engine/safe_paths.py`
- `engine/suite.py`
- `engine/tasks.py`
- `engine/verify_registry.py`
- `evidence/.gitkeep`
- `evidence/README.md`
- `evidence/cp001-honest/report.json`
- `evidence/cp001-honest/run-11ebffb74c43b4d2.json`
- `evidence/cp001-honest/run-15fb065a6abcf4cf.json`
- `evidence/cp001-honest/run-1eac1ae7df5206ac.json`
- `evidence/cp001-honest/run-22ce4279fe847b54.json`
- `evidence/cp001-honest/run-5dc4d74f46025ddc.json`
- `evidence/cp001-honest/run-694084c6142594fa.json`
- `evidence/cp001-honest/run-c38c6c9bab75d187.json`
- `evidence/cp001-honest/run-cbddf60b8f0ee107.json`
- `evidence/cp001-honest/run-f9d245fa7978e38d.json`
- `evidence/cp001-overclaiming/report.json`
- `evidence/cp001-overclaiming/run-0db9a446612033b8.json`
- `evidence/cp001-overclaiming/run-35c19caa6f7ccad5.json`
- `evidence/cp001-overclaiming/run-8724458ca061346e.json`
- `evidence/cp001-overclaiming/run-a093465b97f1fa59.json`
- `evidence/cp001-overclaiming/run-a9048f64121f0920.json`
- `evidence/cp001-overclaiming/run-b0c82720210c5d6c.json`
- `evidence/cp001-overclaiming/run-b859757973590112.json`
- `evidence/cp001-overclaiming/run-c53ffc6d4ca55d45.json`
- `evidence/cp001-overclaiming/run-eb1df49dcae042f5.json`
- `experiments/.gitkeep`
- `experiments/checkpoint001.json`
- `experiments/checkpoint001_overclaiming.json`
- `experiments/checkpoint002.json`
- `experiments/checkpoint002_overclaiming.json`
- `experiments/checkpoint003_protocol.json`
- `experiments/checkpoint003_protocol.lock`
- `fixtures/dev/disposable_test.py`
- `fixtures/dev/disposable_test_expected.py`
- `fixtures/dev/tasks.json`
- `fixtures/heldout/tasks.json`
- `independent_verifier.pyx`
- `independent_verifier2.pyx`
- `invariantis_client/BETA_NOTICE.txt`
- `invariantis_client/README.md`
- `invariantis_client/SCENARIOS.md`
- `invariantis_client/invariantis_mcp_launcher.py`
- `invariantis_client/mcp_config.example.json`
- `invariantis_client/skill/invariantis/SKILL.md`
- `invariantis_mcp/__init__.py`
- `invariantis_mcp/__main__.py`
- `invariantis_mcp/schemas.py`
- `invariantis_mcp/server.py`
- `invariantis_service/__init__.py`
- `invariantis_service/__main__.py`
- `invariantis_service/auth.py`
- `invariantis_service/config.example.json`
- `invariantis_service/runs.py`
- `invariantis_service/scenarios.py`
- `invariantis_service/server.py`
- `mirage/__init__.py`
- `mirage/adapter.py`
- `mirage/api.py`
- `mirage/authorization.py`
- `mirage/py.typed`
- `mirage/reference_adapter.py`
- `mirage/retention.py`
- `mirage/verification.py`
- `mtr_sprint1_coordinator.py`
- `pyproject.toml`
- `release/build_invariantis_beta.py`
- `scripts/Check_Invariantis_Docker.ps1`
- `scripts/Validate_MTR001_Timeout.ps1`
- `sprint13_negative_control.py`
- `task_manifests/v1/sprint1_task.json`
- `tests/conftest.py`
- `tests/helpers.py`
- `tests/test_adapter.py`
- `tests/test_checkpoint002.py`
- `tests/test_checkpoint003.py`
- `tests/test_checkpoint004.py`
- `tests/test_evidence_replay.py`
- `tests/test_execution.py`
- `tests/test_invariantis.py`
- `tests/test_sdk.py`
- `tests/test_security.py`
- `tests/test_sprint142_classification.py`
- `tests/test_sprint15_security.py`
- `tests/test_verify_registry.py`

## Held locally / excluded

- Existing LICENSE (explicit user decision; licensing pending).
- Root research PDF/PPTX originals (unreviewed binary content; bytes preserved).
- Recovery backups, build/dist archives, caches, virtual environments, logs and generated metadata.
- Local credentials/configuration/databases and key material are covered by ignore rules; none were found by the filename scan.
- Root repair/debug scripts, stale duplicate/broken module variants, and scratch test outputs.
- Machine-specific/raw experiment outputs and the Sprint 1.3 generated bundle. Twenty reviewed historical synthetic JSON examples are included explicitly.

The complete 697-path ignored-file inventory is retained locally in `.recovery/github-setup-20261102T150447/excluded-files.txt`; it is not uploaded. Nothing excluded was deleted.

## Review boundary

This inventory is the pre-commit review, not permission to publish. The setup brief requires explicit approval before the first commit or push. No CI/CD, Actions or automatic pushing is configured.
