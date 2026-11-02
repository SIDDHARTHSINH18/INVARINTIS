# INVARIANTIS V1 Security Review (1.0.0-beta.1)

**Date:** 2026-10-22. **Scope:** `invariantis_mcp`, `invariantis_service`, the release package, and the evidence path through the MIRAGE engine.
**Method:** code review plus automated tests (`tests/test_invariantis.py`, 23 tests). "Verified" below means a test exercises the control. "Reviewed" means code inspection only.

## Source confidentiality
| Control | Status |
|---|---|
| Package built only from an explicit allowlist (11 files + manifest) | Verified (test 15, `verify`) |
| No `engine/`, `mirage/`, `invariantis_service/`, tests, research, or evidence in the package | Verified |
| No `.pyc`, `.map`, PDFs, PPTX, wheels, or keys in the package | Verified |
| No engine imports, tokens, private keys, or internal repo paths in shipped text | Verified (content scan) |
| Clean install: extracted package runs under `python -I` and `import engine` fails | Verified |
| Python client ships as readable source (thin client, no proprietary logic) | Accepted by design |

## Service security
| Control | Status |
|---|---|
| Bearer token on every non-health endpoint; generic 401 | Verified (test 6) |
| Per-tester tokens; only SHA-256 digests stored; constant-time compare | Verified (test 8) / Reviewed |
| Revocation takes effect on the next request (store re-read per request) | Verified (test 8) |
| Cross-tester report access returns the same 404 as "not found" | Verified (test 7) |
| Per-tester rate limits for requests and runs (in-memory, reset on restart) | Verified (test 9) |
| Body ≤ 1 KiB, JSON only, exact `{scenario_id}` shape, id regex, allowlist | Verified (tests 4, 10) |
| No registration endpoint; tokens issued only via operator CLI | Reviewed |
| Binds 127.0.0.1 by default; non-loopback bind refused without TLS | Verified |
| TLS 1.2+ server; client verifies certificate (optional private CA) | Verified (TLS end-to-end test, self-signed CA) |
| Client refuses plain http to non-loopback hosts | Verified |
| Access logs record tester, method, route, and status only (no tokens, bodies, or queries) | Reviewed |
| 500 errors are generic; engine exceptions are recorded as type name only | Verified (test 16) |

## Evidence security
| Control | Status |
|---|---|
| Engine redaction (`write_json`) still applied; report adds POSIX/Windows/temp path scrub | Verified (test 14) |
| Integrity explicit per record; `VERIFIED` requires server digest **and** content hash | Verified (tests 11/12) |
| Tampered evidence → `MISMATCH` → `INDETERMINATE` and `BLOCKED` | Verified |
| Missing evidence → `INDETERMINATE` and `INSUFFICIENT_EVIDENCE` or `BLOCKED` | Verified |
| Agent claim cannot override the oracle | Verified |
| Retention bounded by count and age | Verified (count) / Reviewed (age) |

## Execution safety
| Control | Status |
|---|---|
| Only the 3 allowlisted, fixed manifests can execute; no code or manifest input | Verified |
| Wall-clock deadline per run (10 s, child process killed) | Engine control, existing tests |
| Concurrency cap (2 simultaneous runs, otherwise 503) | Reviewed |
| No network used by the fixture; no privileged execution | Reviewed |
| **CPU, memory, and disk quotas: NOT enforced** | **Deployment blocker** (see below) |
| Isolation is a child process plus temp dir, not an audited sandbox or container | **Deployment blocker** |

## Findings
1. **Fixed: integrity was always MISMATCH** (`engine/runner.py`, `engine/evidence.py`). Fresh MIRAGE evidence could never be `VERIFIED`, so Checkpoint 004.1's "VERIFIED" path was never reached in practice. The fix is described in the architecture doc. It fails closed both before and after the fix.
2. **Fixed: `python -m engine run` crashed** (`engine/suite.py` missing import).
3. **Open (engine): `_integrity_flag` treats a missing `_integrity` as OK.** The service always sets it, so INVARIANTIS is unaffected. Fix before any other consumer depends on it.
4. **Open (engine, POSIX only):** `isolated._kill_tree` calls `os.killpg` on the child's process group, which is the **parent's** group because the child is not started with `start_new_session`. On Linux/macOS a deadline kill also kills the service. This is not reproducible on Windows (`taskkill /T`). Fix: `start_new_session=True` in `Popen`. Not changed, because it affects locked research behavior. **Blocker for a Linux host.**
5. **Open:** the repo `LICENSE` is MIT, which conflicts with the closed-source intent. The beta package ships `BETA_NOTICE.txt` instead. The owner must decide before any distribution.
6. **Open:** the rate limiter and concurrency state are in-memory, single-process only.
7. **Accepted:** `evidence_hash` is content integrity, not authenticity. Reports say so.

## Deployment blockers (external use)
- No hosted environment, domain, or CA-issued certificate has been provisioned (none approved).
- No CPU, memory, or disk quotas; no OS or container sandbox.
- POSIX process-group kill bug (finding 4) if the host is Linux.
- License conflict (finding 5).
- Tests ran under a stdlib pytest-compatible shim, because real pytest was not installable in the review environment. They must be re-run with real pytest on the target host.

**Verdict:** the controls are adequate for a **local, loopback-only** integration. **External deployment is NOT approved** until the blockers above are closed.
