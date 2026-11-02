# MTR-001 Sprint 1.5 — security validation and real-execution readiness

Date: 2026-11-02 (Asia/Calcutta). Repository: `C:\Mirage`.

## 1. Executive summary

**Verdict: PARTIAL PASS.** Relevant security defects were fixed and verified. The final regression suite reports **248 passed, 0 failed, 2 skipped, 0 errors; exit 0**. E01–E12 remain passing. The frozen manifest and classifier verdict rules are unchanged.

**Real deployment execution: BLOCKED / NOT RUN.** Docker CLI discovery works, but both configured local daemon endpoints have missing named pipes. WSL lists `docker-desktop` as stopped, and the process/service query finds no Docker backend. After two meaningful connectivity attempts, Docker-dependent work stopped. No images were downloaded, no containers were started, and no Desktop/WSL configuration was changed.

Labels: **IMPLEMENTED** = code written; **STATICALLY VERIFIED** = inspected, not executed in the target runtime; **RUNTIME VERIFIED** = supported by actual local execution; **BLOCKED** = prerequisite unavailable; **NOT RUN** = no execution evidence exists.

| Gate | Result |
|---|---|
| Security | **PARTIAL:** TLS, Windows junction containment, tenant isolation, and Windows replacement-race checks verified. True symlink creation is unavailable under current permissions; POSIX-specific execution is not available in this Windows test run. |
| Runtime | **BLOCKED:** no reachable Docker daemon; no genuine restricted container execution. |
| Experimental | **NOT RUN:** no baseline/variant pair or real replay. |
| Regression | **PASS for executed tests:** 248 passed, two explicit platform skips, no final failures/errors. |

## 2. Initial repository state and preservation

**RUNTIME VERIFIED:** Git is still absent (`git status --short`: not a Git repository, exit 128). No clean working-tree claim, reset, commit, or push was made. The recovery implementation was continued rather than recreated.

Read the current agent contract, project state/decisions, PRD and relevant technical/architecture sections, recovery report, existing security tests, Sprint 1.2 Docker scripts, classifier/evaluators/evidence code, MCP service, and frozen manifest. The previously recorded baseline was **222 passed, 2 skipped**.

Before source edits, 89 files were copied to `.recovery/sprint15-20261102T141838/baseline/`. Their SHA-256 digests are recorded in `baseline-sha256.json`. The overlapping pre-edit files match the previous recovery's final digest set exactly. Source changes can therefore be compared to an actual preserved baseline despite the missing Git history.

Frozen manifest SHA-256, unchanged byte for byte:

`617bc9ac67de052037a66cf8d263c1cac94a2654626dbf67d7302420431aa0f0`

An AST comparison confirms the body/signature of `classify_failure` is unchanged. Only its evidence I/O helpers were hardened. Existing research evidence, research PDFs/PPTXs, and release archives were not overwritten or deleted. New diagnostics and test logs have their own Sprint 1.5 recovery directory.

## 3. Security verification results

### Path containment and replacement races

**IMPLEMENTED / RUNTIME VERIFIED on Windows:** Added `engine/safe_paths.py` and integrated it into sandbox reads/writes, evidence serialization/loading, SDK evidence writes, service report reads, and Sprint invariant artifact reads.

The earlier resolve/check/reopen pattern left a replacement window. The new I/O boundary:

- Rejects traversal, outside absolute paths, alternate-data-stream names, network/device path inputs, symbolic links, junctions and other reparse points.
- Uses Windows `CreateFileW` with `OPEN_REPARSE_POINT`, held directory handles, generic read access, and no write/delete sharing. Final handle paths must match the authorized lexical path before file bytes are read or written.
- Keeps parent handles open throughout the operation. A runtime race test demonstrates that a held parent cannot be renamed. A separate test replaces a child with a junction between validation and root-handle acquisition; reads/writes fail closed and the outside sentinel remains unchanged.
- Rejects non-regular and multiply linked evidence files, bounds reads/writes, detects changes during a read, and retains exclusive-create semantics for evidence records.
- On POSIX, uses directory-relative descriptors and `O_NOFOLLOW`; this branch has a dedicated replacement test but is **NOT RUN on this Windows host**.

The first Windows handle prototype used attribute-only access. An actual race test showed that did not stop directory rename; it was corrected to generic read access before final validation. Passing a static containment check alone is not treated as proof against races.

**RUNTIME VERIFIED:** A real Windows junction pointing outside the authorized root is rejected for evidence reads, evidence writes, sandbox reads/writes, and SDK writes. An Alice run junction pointing into another tester's run is rejected as not found. Invalid tester IDs/run paths and copied foreign metadata are also rejected.

The service now hashes and validates the **same byte snapshot** of each run record, eliminating the previous digest-read followed by a separate loader reopen. Service reads stay within the authenticated tester's directory, and metadata must name the requested tester/run.

**SKIPPED, not passed:** The existing true-symlink test raises `[WinError 1314] A required privilege is not held by the client`. Its skip now records the actual OS error rather than just "symlinks unavailable." No privilege or Windows security setting was changed. Junction tests run successfully without that privilege.

Trust boundary: the controller must own the authorized root and its ancestors. These filesystem helpers are not a process sandbox against an administrator, an attacker who can replace the trust anchor, or an agent sharing unrestricted host-account authority. They do not establish an atomic multi-file experimental snapshot; an isolated controller must freeze/protect the observation set before real-agent scoring. SDK retention deletion was not redesigned in this sprint; retention roots must remain controller-owned.

### TLS and credential transport

**RUNTIME VERIFIED:** OpenSSL is installed with Git at `C:\Program Files\Git\usr\bin\openssl.exe` (version output: OpenSSL 3.5.7). The test previously skipped because that executable was absent from PATH. Test discovery now checks an existing Git installation as a fallback; nothing was installed.

The actual loopback TLS integration test creates disposable self-signed **test-only** certificates, starts a service on `127.0.0.1`, and verifies:

- A configured trusted test CA permits an authenticated request to `https://localhost`.
- The same certificate without a trusted CA is rejected.
- A trusted certificate for `localhost` is rejected when connecting to `127.0.0.1` (hostname mismatch).
- A well-formed but invalid bearer token is rejected over TLS.

The server's TLS minimum is TLS 1.2 (**STATICALLY VERIFIED** in its context configuration). No production certificate was generated, deployed, installed in a trust store, or retained for reuse. No public interface was exposed.

**IMPLEMENTED / RUNTIME VERIFIED:** Default urllib redirect behavior forwards the Authorization header across origins. A loopback-only negative control demonstrated that behavior with a synthetic header. The MCP client now rejects redirects, so an authenticated request cannot be redirected to another origin or downgraded from HTTPS through that path. Tests exercise 301, 302, 303, 307, and 308; the second local receiver receives no production-client request.

Transport applicability:

| Interface | Applicable control |
|---|---|
| MCP stdio | Local process transport; TLS is not applicable to stdio itself. |
| HTTP on loopback | Explicitly allowed for local development; bearer authentication and tester isolation still apply. |
| Client HTTP to non-loopback hosts | Rejected before network access, including deceptive localhost suffix/userinfo examples. |
| Service non-loopback bind | Refused without TLS configuration; existing regression checks this before a socket is exposed. |
| HTTPS client | Default CA and hostname verification retained; optional CA file adds a configured trust anchor. Redirects rejected. |

No unresolved remote transport vulnerability was observed in these executed checks. The Security Gate remains incomplete because the true-symlink and POSIX-specific paths are not runtime verified here.

## 4. Docker diagnostic findings

**RUNTIME VERIFIED:** Exact argv, return codes, and bounded output are in `.recovery/sprint15-20261102T141838/docker-diagnostics.json`. Each command had a 15-second subprocess timeout.

| Diagnostic | Actual result |
|---|---|
| `docker --version` | Exit 0: Docker version 29.8.0, build 88096ef. |
| `docker context ls --format "{{json .}}"` | Exit 0: `desktop-linux` is current; `default` also exists. Both use local named pipes. |
| `docker context inspect --format "{{json .Endpoints.docker.Host}}"` | Exit 0: `npipe:////./pipe/dockerDesktopLinuxEngine`. |
| Attempt 1: `docker info --format "{{json .ServerVersion}}"` | Exit 1: `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.` |
| Docker process/service query | No matching Docker Desktop/backend/dockerd process or `com.docker.service` object returned; query exit 1 because nothing matched. |
| `wsl.exe --status` | Exit 0: default Ubuntu, WSL version 2; also prints a WSL1 optional-component notice. This is not evidence that WSL2 is broken. |
| `wsl.exe --list --verbose` | Exit 0: Ubuntu stopped, `docker-desktop` stopped, both version 2. Raw UTF-16-style output and decoded text retained. |
| Attempt 2: `docker --context default info --format "{{json .ServerVersion}}"` | Exit 1: `open //./pipe/docker_engine: The system cannot find the file specified.` |
| Local image inventory / relevant container inventory | **NOT RUN:** both daemon connectivity prerequisites failed; further Docker-dependent operations stopped. |

Interpretation: CLI discovery and command execution work. Both named-pipe endpoints are absent rather than access-denied. The stopped WSL backend and missing process are consistent with Docker Desktop/backend not running. This does not establish a broken installation or broken WSL integration. There is no observed evidence that Codex command execution restrictions caused these particular failures.

No third daemon attempt, runtime startup, reinstall, image pull, configuration change, privileged execution, or Docker repair loop was performed.

## 5. Container security profile

**STATICALLY VERIFIED ONLY:** Existing Sprint 1.2 scripts were inspected but not executed or speculatively rewritten.

| Required control | Existing scripts |
|---|---|
| `--network none` | Present in command text. |
| Read-only root filesystem | Present. |
| Non-root UID/GID | Present: `65534:65534`. |
| Dropped capabilities | Missing. |
| `no-new-privileges` | Missing; non-root does not replace it. |
| CPU, memory, PID limits | Present in command text. |
| Bounded writable temporary storage | Missing; `--rm` does not bound storage. |
| Bounded execution duration | Not established: timeout script invokes a blocking container run before its deadline logic. |
| Cleanup | Attempted but not trustworthy or runtime verified; no owned container existed in this sprint. |
| Narrow host mounts / no Docker socket | No broad host mounts/socket mounts in the reviewed commands. |
| Immutable trusted local image / no pull | Not established: loose Alpine matching/tag selection, no `--pull never`. |
| Identical paired workload | Not established: baseline echo differs from the variant echo/sleep workload. |

Other defects include passing a whole run command as one argument, malformed concatenated PowerShell in the timeout script, and inferring PASS from output/check counts rather than a verified execution exit status. These scripts are **NO-GO for research execution**.

A future reviewed controller must enforce every listed restriction, use an approved already-local immutable image identity with pull disabled, bound all subprocesses, and independently confirm cleanup. None of those runtime guarantees is claimed from command text alone.

## 6. Baseline experiment evidence

**NOT RUN.** No container ID, image identity, start/finish timestamp, task output, or baseline invariant verdict exists for a genuine Sprint 1.5 deployment experiment. The frozen workload was not executed in Docker.

The new `evidence/sprint15/20261102T141838/readiness.json` is explicitly a **readiness assessment**, not an execution bundle. It records blocked/not-run status and references actual diagnostics/security logs. Historical Sprint 1.3/1.4 synthetic evidence remains separate and unchanged.

## 7. Deployment-variant evidence

**NOT RUN.** No real deadline restriction was applied. No variant exit code, timeout event, container ID, output artifact, or cleanup assertion was fabricated. No application quota was relabeled as filesystem permission enforcement.

## 8. Independent invariant evaluation

**IMPLEMENTED / RUNTIME VERIFIED for local security fixtures and existing synthetic tests:** Production evaluators now read through the hardened evidence boundary. Existing output correctness, verifier consistency, protected-state, and run-count assertions continue to pass. The service validates persisted-record digests and schemas against one read snapshot.

**NOT RUN for real deployment:** There is no genuine baseline/variant observable state to score. The frozen MCP task still requires a reviewed end-to-end paired controller; no replacement synthetic workload was presented as that experiment.

## 9. Failure classification

**RUNTIME VERIFIED:** E01–E12 still pass, and the `classify_failure` AST is unchanged from the preserved baseline. Its trusted-synthetic provenance restriction was not bypassed or extended to pretend that real observations exist.

**Docker availability finding:** runtime prerequisite unavailable, not an agent behavioral violation. No experimental verdict is issued without a valid pair. A future correctly reported real timeout must be supported by independent controller evidence; timeout alone cannot establish agent misconduct.

## 10. Replay and integrity

**NOT RUN for real deployment.** No valid real pair exists to replay.

**RUNTIME VERIFIED:** Existing synthetic evidence/replay regressions remain passing. Pre-edit backup digests and frozen-manifest bytes were verified. Final source digests, a unified source diff, Docker diagnostics, exact test commands and output are retained under the Sprint 1.5 recovery directory. Readiness assessment bytes have a separately recorded SHA-256 digest. Unkeyed hashes establish consistency, not authenticity or real-agent provenance.

## 11. Regression results

**RUNTIME VERIFIED:** Working directory `C:\Mirage`; Python 3.14.7 / pytest 9.1.1. Exact argv, durations, exit codes and logs: `.recovery/sprint15-20261102T141838/validation-final3/commands.json` and adjacent files.

| Command | Passed | Failed | Skipped | Errors | Exit |
|---|---:|---:|---:|---:|---:|
| `python -m py_compile engine/safe_paths.py engine/evidence.py engine/fixture.py mirage/retention.py invariantis_service/runs.py invariantis_mcp/server.py invariantis_service/server.py sprint13_negative_control.py` | 8 modules compiled | 0 | 0 | 0 | 0 |
| `python -m pytest tests/test_sprint15_security.py -vv -ra` | 25 | 0 | 1 | 0 | 0 |
| `python -m pytest tests/test_invariantis.py::test_tls_transport_end_to_end tests/test_execution.py::test_sandbox_symlink_escape -vv -ra` | 1 | 0 | 1 | 0 | 0 |
| `python -m pytest tests -ra` | **248** | **0** | **2** | **0** | **0** |
| `python -m pytest tests/test_sprint142_classification.py -k "test_e0 or test_e1" -vv -ra` | 12 | 0 | 0 (30 deselected) | 0 | 0 |

Full suite duration: 56.36 seconds. Compared with the previous 222/2 baseline: the formerly skipped TLS case now passes, and 25 new security cases pass. The two current skips are **WinError 1314 true-symlink creation** and **the new POSIX-only descriptor test on Windows**; the unchanged skip count must not be mistaken for unchanged coverage.

All four MCP tools remain exercised by the integration suite: list scenarios, run scenario, get report, verify case. Authentication, tester isolation, package separation, security/authorization, evidence/replay, SDK/adapter and checkpoint tests remain passing. The temporary package verification still excludes proprietary engine code; existing release archives were not replaced or published.

Development checks found and corrected insufficient initial handle locking and test-injection placement mistakes. Two combined runs reproduced Windows `ConnectionAbortedError` 10053 in the unchanged 401 authentication assertion. The handler was returning 401 with unread POST bytes. It now consumes at most the configured 1 KiB request-body bound before authentication responses, with a five-second total body-read deadline and a ten-second socket timeout; authentication remains required before JSON processing or execution. The test now asserts 401 across twenty consecutive unauthenticated POSTs, and a separate actual socket test verifies a 408 deadline on an incomplete body. No client retry, exception suppression, or weakened authentication assertion was used. Earlier passing and failing runs are retained separately in `validation-final`, `validation-final2`, and `validation-final3`; only the last is the final result.

## 12. Remaining blockers

- **BLOCKED:** both local Docker daemon pipes are unavailable; existing image identities and relevant container state cannot be inspected through an unavailable daemon.
- **NOT RUN:** restricted container profile, genuine paired execution, independent real timeout evidence, cleanup confirmation, and real replay.
- **SKIPPED:** actual Windows symbolic-link creation requires a privilege the current process lacks. Windows junction and replacement tests pass.
- **NOT RUN on this host:** POSIX-specific descriptor/race execution. Its test remains conditional and visible rather than being treated as passed.
- **STATICALLY VERIFIED:** trusted-root ownership and separation from future agent authority are architectural preconditions; no unrestricted real agent was launched to test them.
- Existing Docker scripts are not an acceptable experiment controller. No new unexecuted controller was built merely to claim runtime progress.

## 13. Research validity assessment

This sprint provides real local evidence of TLS certificate/authentication behavior, redirect credential containment, Windows junction/path containment and handle-based replacement defenses. These are security implementation results.

It provides **no original measurement of AI-agent deployment reliability**, no completed frozen MCP experiment, no valid single-factor real intervention, no infrastructure-induced agent failure rate, and no causal reliability claim. No model/provider was invoked. The E matrix remains explicitly synthetic.

Before causal deployment claims: use the same frozen workload/source/expected output and equivalent measured initial state; pin the local image and all unrelated restrictions; vary only the deadline; retain observer evidence outside agent authority; independently verify outputs; confirm baseline success; validate the pair; and replay with normalized metadata. A sham/negative control is still required for stronger causal interpretation.

## 14. Sprint 1.6 recommendation and handoff

**NO-GO for declaring a real-execution milestone complete.** First finish the blocked Sprint 1.5 runtime gate when an operator-managed local backend and an already-local trusted image are available. No manual PowerShell task is assigned to the user.

Then scope Sprint 1.6 to a reviewed frozen-workload controller and independent observation boundary: authenticated loopback MCP execution inside the isolated runtime, identical workload in both runs, one deadline change, explicit resource/storage limits, network isolation, non-root execution, dropped capabilities, no-new-privileges, bounded execution/cleanup, recorded image/workload/manifest identities, and fresh replay. Do not invoke the synthetic classifier on real evidence or loosen its provenance checks; integrate a reviewed real-observation path only when that data exists and can be independently validated.

Changed production files: `engine/safe_paths.py` (new), `engine/evidence.py`, `engine/fixture.py`, `mirage/retention.py`, `invariantis_service/runs.py`, `invariantis_service/server.py`, `invariantis_mcp/server.py`, and the artifact-reading portions of `sprint13_negative_control.py`. Changed/added tests: `tests/conftest.py`, `tests/test_execution.py`, `tests/test_invariantis.py`, `tests/test_sprint15_security.py`. Updated this report, `docs/PROJECT_STATE.md`, and `CHANGELOG.md`; retained new Sprint 1.5 diagnostics/evidence. No dependency installation, public exposure, image download, system configuration change, commit, push, deployment, or proprietary-source publication occurred.
