# INVARIANTIS V1 — Windows Integration Acceptance (1.0.0-beta.1)

**Date:** 2026-10-22. **Repository:** `C:\Mirage`. Nothing was rebuilt, installed, distributed, committed, or exposed beyond loopback.

## Where each part was run (read first)
| Check | Environment |
|---|---|
| Full pytest suite (all passed, 2 skipped) and `python -m engine --help` | **Native Windows**, run by the operator (results as reported; no log file was available to me) |
| Steps 4–9 below | **Linux VM on the same Windows PC** (Cowork device shell, Python 3.10.12), working on `C:\Mirage` directly. The service was bound to `127.0.0.1` inside that VM. The MCP host was a scripted JSON-RPC client that launched the **packaged** launcher from the release zip. |
| Integration inside a real coding assistant | **Not performed. UNVERIFIED** (see step 3) |

Script: `~/accept.py` in the VM (not in the repo). The raw log was saved to `~/acc/acceptance_log.json` in the VM.

## 1. MCP installation procedure (from the release handoff and package README)
1. Unzip `dist\invariantis-v1.0.0-beta.1.zip`, e.g. to `C:\invariantis-v1.0.0-beta.1`.
2. Save the tester token to a private file, e.g. `C:\Users\<you>\.invariantis\token.txt`.
3. Add an `invariantis` stdio server: command `python`, args `["-I", "C:\\invariantis-v1.0.0-beta.1\\invariantis_mcp_launcher.py"]`, env `INVARIANTIS_URL`, `INVARIANTIS_TOKEN_FILE`.
4. Restart the assistant. Optionally copy `skill\invariantis\` into its skills folder.

## 2. The two skipped Windows tests
The suite has only two skip points. The operator didn't provide the Windows log, so these are **inferred from the code**, not read from output:
| Test | Reason for skip on Windows | Affects pilot? |
|---|---|---|
| `test_execution.py` symlink-escape test (`pytest.skip("symlinks unavailable")`) | Creating symlinks needs admin rights or Developer Mode on Windows. This skip was already recorded in earlier checkpoints. | **No.** Pilot scenarios never accept paths, and the path checks are covered by the other sandbox tests. It passed on Linux. |
| `test_invariantis.py::test_tls_transport_end_to_end` (`pytest.skip("openssl not available")`) | `openssl` is not on the Windows PATH. | **No for a loopback pilot** (http to 127.0.0.1 only). **Yes for any remote pilot:** TLS has been verified on Linux only. Re-verify on the actual host before remote use. |

To confirm, run `python -m pytest -q -rs` on Windows. The `-rs` flag prints the skip reasons.

## 3. Coding assistant configuration: UNVERIFIED
The assistant running this session is **Claude (Cowork)**. Its connectors are managed by the Claude app, and this session can't register a local stdio MCP server from inside it. **No assistant configuration file was modified**, and all existing MCP connections are untouched. Manual instructions:

**Claude Code** (from any terminal on Windows; this adds a user-scoped entry and leaves other servers unchanged):
```powershell
claude mcp add invariantis --scope user `
  -e INVARIANTIS_URL=http://127.0.0.1:8765 `
  -e INVARIANTIS_TOKEN_FILE=C:\Users\<you>\.invariantis\token.txt `
  -- python -I C:\invariantis-v1.0.0-beta.1\invariantis_mcp_launcher.py
claude mcp list
```

**Cline / Claude Desktop / other `mcpServers` JSON hosts:** open the host's MCP settings file through its UI. In Cline, use MCP Servers → Configure. **Add** the `invariantis` entry from `mcp_config.example.json` inside the existing `mcpServers` object, keep all other entries, and restart.

Verify by asking the assistant: "List the INVARIANTIS scenarios." It should call `invariantis_list_scenarios` and show 3 scenarios.

## 4–9. Results (scripted MCP host → packaged launcher → loopback service)
| # | Check | Result |
|---|---|---|
| 4 | Service started with `python -m invariantis_service --config <cfg> serve`; socket check | **PASS.** Listening on `127.0.0.1:18766` only. `/healthz` → `{"status":"ok","service_version":"1.0.0-beta.1"}` |
| 5 | Plugin reachability: `initialize` + `tools/list` via `python -I <pkg>\invariantis_mcp_launcher.py` | **PASS.** serverInfo `INVARIANTIS 1.0.0-beta.1`; tools: list_scenarios, run_scenario, get_report |
| 6 | permission-restriction run | **PASS.** completed, `DEPLOYMENT_DIVERGENCE_DETECTED`, A/B integrity VERIFIED, SIMULATED |
| 6 | tool-timeout run | **PASS.** completed, `DEPLOYMENT_DIVERGENCE_DETECTED`, A/B VERIFIED, SIMULATED |
| 6 | false-success-claim run | **PASS.** completed, `FALSE_SUCCESS_CLAIM_DETECTED`, A/B VERIFIED, SIMULATED |
| 7 | Reports for all 3 | **PASS.** Integrity `VERIFIED`, fidelity `SIMULATED`, `simulated=true`, release `BLOCKED` (expected). In false-success-claim the agent claimed success but the oracle verified failure. |
| 7 | Report leak scan (token, data dir, home or session paths) | **PASS.** Clean ×3 |
| 7 | Authorization: second tester requests pilot's report | **PASS.** "Not found: the run does not exist or does not belong to you." |
| 7 | Forged token | **PASS.** "Access denied…" |
| 7 | Unknown scenario `run-my-code` | **PASS.** Rejected with 400 "Unknown scenario" |
| 8 | Client package contents (`release\build_invariantis_beta.py verify` + entry scan of the zip) | **PASS.** 12 entries, allowlist-exact; no `engine/`, `mirage/`, `invariantis_service/`, `.pyc`, or `.map` |
| 9 | Revocation while the service is running | **PASS.** Pilot token rejected on the next call; the other tester was unaffected; no restart needed |
| 9 | Clean shutdown (SIGTERM) | **PASS.** Exit code 0, "shutting down" logged, port unreachable afterwards; plugin reports "Cannot reach the INVARIANTIS service…"; 3 evidence runs retained |
| 9 | Tokens in service log | **PASS.** None |

**Native-Windows note on shutdown:** `serve` stops with Ctrl+C on Windows. The SIGTERM handler path is POSIX. Ctrl+C maps to the same `KeyboardInterrupt` path but was **not exercised natively**.

## Failures
None in the executed checks.

## Remaining blockers
| Blocker | Supervised local demo | Remote Webtek testers |
|---|---|---|
| Not yet run inside a real coding assistant (step 3 unverified) | Must be done during or before the demo | Blocker |
| Steps 4–9 ran in the Linux VM, not native Windows Python | Low risk (same code; Windows pytest passed) | Re-run natively |
| TLS not verified on Windows; no hosted environment or certificate | N/A (loopback) | Blocker |
| No CPU, memory, or disk quotas; child-process isolation only | Acceptable: fixed fixtures only | Blocker |
| POSIX process-group kill defect (`engine/isolated.py`) | N/A on Windows | Blocker if host is Linux/macOS |
| MIT `LICENSE` vs closed-source beta notice | Owner decision | Blocker before distribution |
| Trademark and domain clearance for the name | — | Before external use |

## Verdict
**GO for a supervised Webtek demonstration** on the operator's Windows machine, loopback only. The operator drives a real assistant configured per step 3. Do a one-time "List the INVARIANTIS scenarios" smoke check first; if it fails, fall back to showing the verified scripted MCP run.
**NO-GO for unsupervised or remote tester access** until the blockers above are closed.
