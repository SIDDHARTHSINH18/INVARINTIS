# MIRAGE — Compact Session Handoff
**Updated:** 2026-11-02  
**Current stage:** User-approved private GitHub research baseline integration; Sprint 1.5 real-execution gates remain unchanged.

**Research status:** Volumes I-III are proposed methods; no original MIRAGE experimental validation has been verified. Checkpoint 001/002/003 results are a **synthetic demonstration** only.

## Product direction (decided, implemented in P4)
- **Delivery form:** installable, model-agnostic reliability verification **SDK/plugin** integrated into existing AI agent systems. The verification engine is independent of any specific model provider, agent framework, web dashboard, or desktop application.
- **P4 implemented:** `mirage` package with versioned `mirage.api` public surface; `pyproject.toml`; `LICENSE`; wheel built; clean-environment install verified; SDK tests added. Observe-only default preserved; no fault injection in public API.
- **P5 implemented:** versioned adapter contract v1 (`mirage.adapter`, `adapter_api_version = "v1"`), `BaseAdapter`/`AdapterProtocol`, safe `ReferenceAdapter` (local deterministic synthetic tasks only), adapter surfaces exposed through `mirage.api`, conformance suite `tests/test_adapter.py` (17 tests), clean-environment wheel install + import verified.
- **Priority order:** 1) stable Python SDK packaging (DONE), 2) explicit adapter interfaces (P5, DONE), 3) independent verification + reproducible evidence (implemented), 4) local-first processing + configurable retention (implemented), 5) observe-only by default (DONE), 6) fault injection only in explicitly authorized isolated testing environments (P6, specified not implemented), 7) optional CLI / CI/CD / dashboard integrations (P7, not started).
- **Preserved:** all implemented functionality, CP001/CP002/CP003 evidence, protocol lock `b30f6cfef3e82ee84e211a47f889c17a9db6299ac3ba8c21418d9e228b0139a2`, evidence schema `0.2`, and every existing checkpoint acceptance criterion.
- **Not started:** Checkpoint 004 (P8), safety-posture hardening (P6), optional integrations (P7).

## Workspace audit (2026-10-21)
- Not a Git repository (no baseline; nothing committed). Python 3.14.7, pytest 9.1.1, setuptools 84.0.0 present. Research PDFs/PPTXs untouched.
- P4 artifacts: `mirage/`, `pyproject.toml`, `LICENSE`, `dist/mirage_sdk-0.1.0-py3-none-any.whl`, `tests/test_sdk.py`.
- P5 artifacts: `mirage/adapter.py`, `mirage/reference_adapter.py`, `tests/test_adapter.py`, adapter names added to `mirage/api.py`; rebuilt `dist/mirage_sdk-0.1.0-py3-none-any.whl` (39768 bytes).
- `build` module not available; wheel built via `pip wheel` with setuptools backend.

## Implemented (Checkpoint 001)
`engine/`: `manifest.py`, `fixture.py`, `oracle.py`, `evidence.py`, `runner.py`, `suite.py`, `replay.py`, `cli.py`/`__main__.py`.
`experiments/checkpoint001.json` and `checkpoint001_overclaiming.json`. `tests/` (3 test files + helpers).

## P4 implemented (this session)
`mirage/__init__.py`, `mirage/api.py`, `mirage/py.typed`.
`pyproject.toml` (PEP 621, setuptools, Python >=3.11, MIT).
`tests/test_sdk.py` (19 tests).

## P5 implemented (this session)
`mirage/adapter.py` — `AdapterProtocol` (runtime_checkable), `BaseAdapter`, `AdapterCapability`, `AdapterDescription`, `AdapterTaskSpec`, `RunContext`, `AdapterOutcome`, `AdapterError`, `ResetFailed`, `ADAPTER_API_VERSION = "v1"`.
`mirage/reference_adapter.py` — `ReferenceAdapter`, observe-only, local deterministic synthetic tasks, no AI services / external code / network.
`tests/test_adapter.py` — 17 conformance tests.
Adapter names exported through `mirage.api`.

## Verified
- `python -m pytest -q -p no:cacheprovider` (engine tests): 86 passed, 1 skipped (symlink-escape unavailable on Windows); deadline test passes when temp is clean.
- `python -m pytest -q -p no:cacheprovider tests/test_sdk.py`: 19 passed.
- `python -m pytest -q -p no:cacheprovider tests/test_adapter.py`: 17 passed.
- Combined: 122 passed, 1 skipped.
- Wheel build: `dist/mirage_sdk-0.1.0-py3-none-any.whl` (39768 bytes).
- Clean-environment install + import: isolated venv, `--no-index --no-deps`, import succeeds with no local path on sys.path; conformance suite passes against the installed wheel.
- `python -m engine run experiments\checkpoint001.json`: baseline success 3/3; timeout 0/3; permission-denied 0/3.
- CP003 lock intact (`lock file already exists` on re-lock).

## Not verified / limitations
- Fault injection authorization not implemented in public API (P6); documented as unavailable for P5.
- `build` module not available; wheel built via pip/setuptools directly.
- Distribution name `mirage-sdk` is provisional; no PyPI availability or trademark claim.
- No dashboard, CI action, telemetry, or cloud integration.
- No Git baseline created (not approved).

## Next (current, one bounded task)
Awaiting review of P5. Then: (a) create a Git baseline if explicitly approved; (b) P6 safety-posture hardening / authorization-gated fault injection (specified, not implemented).

## INVARIANTIS 1.0.0-beta.1 (2026-10-22) — awaiting review
- Customer-facing product INVARIANTIS added on top of MIRAGE (no rename): `invariantis_mcp/` (thin MCP client), `invariantis_service/` (private service), `invariantis_client/` (skill + tester docs), `release/build_invariantis_beta.py`.
- Engine fixes: `engine/runner.py` + `engine/evidence.py` (integrity was always MISMATCH), `engine/suite.py` (missing import). Backups: `build/_invariantis_work/backup/engine/`.
- Verified (stdlib pytest shim; real pytest unavailable): 172 passed, 1 deselected (POSIX killpg defect) on Python 3.13 and 3.10.
- Package: `dist/invariantis-v1.0.0-beta.1.zip`, verify PASS, not distributed.
- Verdicts: ENGINE PARTIAL PASS / PACKAGE PASS / SERVICE SECURITY PARTIAL PASS / BETA CONDITIONAL GO (local pilot only).
- Handoff: `docs/INVARIANTIS_V1_RELEASE_HANDOFF.md`. Next: real pytest on Windows; try in one real assistant.


## Codex recovery checkpoint — 2026-11-02

**Implemented:** Repaired evidence-backed Sprint 1.4.2 classification, four observable-state evaluators, frozen manifest pin, strict experimental-pair and replay checks. Boolean-only classifier calls are unverified. Restored coordinator import/root/hash behavior. Repaired MCP schema validation and authenticated allowlisted registry dispatch without shipping research implementation to clients. Original public callables and all four MCP tools preserved. Frozen manifest bytes unchanged.

**Verified:** `python -m pytest tests -ra`: **222 passed, 2 skipped, exit 0** (37.82s). `python -m pytest tests/test_sprint142_classification.py -ra`: **42 passed, exit 0**. Selected E01–E12: **12 passed, 30 deselected, exit 0**. Six edited modules compile; imports and manifest pin pass. `python sprint13_negative_control.py`: **7/7 Sprint 1.3 checks plus matrix pass, exit 0**; retained artifacts independently revalidate. Exact argv/results/logs: `.recovery/codex-20261102-190139/validation/`.

**Not verified:** Real AI-agent behavior, real OS timeout/quota enforcement, runtime symlink escape handling (platform skip), and TLS certificate chain integration (OpenSSL skip). Synthetic fixture workload is not the complete frozen MCP task. Existing release archives were not replaced; package-isolation verification built a fresh temporary package only. Unkeyed hashes are consistency checks, not authenticity.

**Next:** Sprint 1.5 reviewed isolated controller after operator-managed local Docker availability and review of an already-local trusted image. Docker context lookup succeeded; `docker info` exited 1 because `dockerDesktopLinuxEngine` named pipe is absent. No image pull, container execution, runtime reconfiguration, commit, push, or deployment.

**Files changed:** `sprint13_negative_control.py`, `mtr_sprint1_coordinator.py`, `tests/test_sprint142_classification.py`, `invariantis_mcp/schemas.py`, `invariantis_mcp/server.py`, `invariantis_service/server.py`, `engine/verify_registry.py`, `tests/test_invariantis.py`, `docs/MTR001_CODEX_RECOVERY_AND_VALIDATION.md`, this state file, `CHANGELOG.md`; new recovery artifacts under `.recovery/`.

**Risks:** No Git baseline exists. Observer artifacts and pre-run snapshots require a host-owned trust boundary before use with real agents. Historical reports contain unverified coordinator/runtime claims and must not be treated as execution evidence. Full audit and safe Sprint 1.5 plan: `docs/MTR001_CODEX_RECOVERY_AND_VALIDATION.md`.


## Sprint 1.5 checkpoint — 2026-11-02

**Implemented:** Handle-based bounded evidence/sandbox I/O on Windows with directory locks and reparse rejection; POSIX directory-relative no-follow implementation; exclusive safe evidence writes; tester/run containment and metadata checks; service hash/schema validation on one byte snapshot; redirect refusal to prevent bearer forwarding; bounded POST-body handling before 401 replies. Existing Git OpenSSL discovery closes the old TLS test skip. Classifier verdict rules (AST) and frozen manifest bytes unchanged.

**Verified:** `python -m pytest tests -ra`: **248 passed, 0 failed, 2 skipped, 0 errors; exit 0**, 56.36s. Focused Sprint 1.5 security: **25 passed, 1 skipped; exit 0**. Selected E01–E12: **12 passed, 30 deselected; exit 0**. Actual TLS integration passes trusted CA, untrusted CA rejection, hostname mismatch rejection, and invalid-token rejection. Windows junction read/write escapes, tester isolation, and replacement races pass. Twenty unauthenticated POSTs retain exact 401 assertions; incomplete request bodies reach a bounded 408. All four MCP tools and package separation remain passing.

**Not verified / blocked:** Actual Windows symlink creation fails with WinError 1314 (privilege absent); POSIX-specific test skipped on this Windows runtime. Docker CLI/context commands work, but both local daemon pipes are missing; `docker-desktop` WSL state is stopped. Stopped after two daemon attempts. No image/container inventory, genuine baseline/variant, real timeout, or real replay executed. No system configuration/security setting changed, image downloaded, dependency installed, commit, push, or deployment.

**Evidence:** `evidence/sprint15/20261102T141838/readiness.json` explicitly records NOT_RUN for real experiments; copied diagnostics, exact commands and logs sit beside it. Backups/hashes/diffs and all retained validation attempts: `.recovery/sprint15-20261102T141838/`. Final logs: `validation-final3/` (older failed runs remain retained).

**Next:** Finish Sprint 1.5 real execution only when an operator-managed local Docker backend and reviewed already-local image are available; existing Sprint 1.2 scripts are unsafe for research execution and were not run. Then implement the identical frozen workload, one changed deadline, isolated host observer, bounded cleanup and fresh replay. Do not advance reliability claims from synthetic tests or readiness records.

**Files changed:** `engine/safe_paths.py` (new), `engine/evidence.py`, `engine/fixture.py`, `mirage/retention.py`, `invariantis_service/runs.py`, `invariantis_service/server.py`, `invariantis_mcp/server.py`, artifact I/O helpers in `sprint13_negative_control.py`, `tests/conftest.py`, `tests/test_execution.py`, `tests/test_invariantis.py`, `tests/test_sprint15_security.py` (new), `docs/MTR001_SPRINT15_REAL_EXECUTION_REPORT.md`, this state file and `CHANGELOG.md`; new Sprint 1.5 recovery/readiness artifacts.

**Risks / verdict:** PARTIAL PASS. TLS and Windows junction/race behavior are verified, but true-symlink/POSIX runtime coverage and genuine deployment gates remain incomplete. Roots/ancestors and observation snapshots must stay under controller authority. Full engineering/research assessment: `docs/MTR001_SPRINT15_REAL_EXECUTION_REPORT.md`.


## Private GitHub preparation — 2026-11-02

**Implemented:** Initialized local Git on unborn `main` without a commit or remote. Confirmed private destination `SIDDHARTHSINH18/INVARINTIS`, owned by authenticated account; user confirmed spelling. Remote `main` already has starter commit `360e2ab3fc37a0f5e9fa8119945a997dfe7303ea`; preserve that history as the future local parent. Added byte-preserving attributes, reviewed ignore policy, professional README and workflow/evidence inclusion documentation. User requested holding the existing LICENSE out; its bytes remain local, while MIT package declarations are removed pending licensing decision. No functional source changes.

**Verified:** New `python -m pytest tests -ra`: **248 passed, 2 skipped, 0 failed/errors, exit 0** (58.95s). Selected E01–E12: **12 passed, 30 deselected, exit 0**. Existing source/tests/frozen manifest/research-data hashes preserved. Text credential scan found no high-confidence matches; twenty reviewed legacy synthetic JSON evidence examples are included explicitly. Exact audit, pre-edit hashes and fresh test logs: `.recovery/github-setup-20261102T150447/`.

**Not verified / pending:** Git transport fetch/push authentication, first commit and private push. Binary research originals held pending review; no text-scan assurance for their contents. License decision remains pending. Real Docker paired execution/replay still NOT RUN; current platform skips remain unverified.

**Next:** Review `docs/PRIVATE_GITHUB_SETUP.md` and `docs/PRIVATE_GITHUB_FILES.md`; obtain the user-required approval before configuring origin, basing local main on the verified remote history, committing the staged files and pushing. Recheck private visibility, head and index before proceeding; stop if they changed. Never force-push or manufacture activity. No CI/CD or automatic pushes added.

**Files changed:** README, `.gitignore`, `.gitattributes`, licensing declarations in `pyproject.toml`, this state file, CHANGELOG, new Git workflow/setup/file-list/evidence-policy documents; local `.git` configuration and ignored audit material. Existing LICENSE/source/tests/data remain on disk unmodified.


## Approved private baseline integration — 2026-11-02

**Authorization:** The user explicitly approved configuring origin, preserving the existing remote main history, one commit named `feat: establish INVARINTIS reliability verification research baseline`, and an authenticated private push. This approval applies to this operation; future pushes still need approval.

**Implemented / verified before commit:** Authenticated Git fetch succeeded. Origin is `https://github.com/SIDDHARTHSINH18/INVARINTIS.git`; GitHub metadata confirms private visibility and ownership by the authenticated account. Local main is based on the existing remote starter commit `360e2ab3fc37a0f5e9fa8119945a997dfe7303ea`; that commit is preserved. Local author email matches the authenticated profile. All 147 originally staged files matched the approved snapshot and re-audit found no credential patterns, excluded binaries, recovery material or LICENSE. Only this approval checkpoint and its CHANGELOG entry are added after that snapshot; functional source, tests, frozen manifests and evidence remain unchanged.

**Verification baseline:** The prior preparation run remains 248 passed / 2 skipped and E01–E12 12 passed. No additional runtime experiment or new test result is claimed by this Git operation.

**Operation evidence:** This checkpoint is recorded before the one approved commit to keep the baseline coherent. Actual commit SHA, parent, push result, remote verification and final private visibility must be read from the local ignored receipt `.recovery/github-setup-20261102T150447/initial-push-receipt.json` and the operation's final report; this paragraph alone is not proof of a successful push.

**Next / risks:** Continue on focused feature branches after the private baseline is verified. Licensing remains pending; LICENSE and unreviewed binaries remain local. True-symlink/POSIX runtime coverage and genuine Docker paired execution/replay remain unverified or blocked. No forced history update, visibility change, dependency installation, CI/CD or deployment is authorized here.
