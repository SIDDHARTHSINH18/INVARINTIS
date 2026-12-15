# Phase 2 Findings — Agent 5: Security and Adversarial Testing

Scope: `skill/invariantis/tools/*.py` (new) and `invariantis_mcp/*.py` (existing, re-verified).
All tests below were run for real (not hypothetically), in a disposable scratch directory
(`%TEMP%\claude\s\650856934426\scratchpad\adv`). No network access was attempted (per
`BETA_NOTICE.txt`). All environment/file state created for testing was confined to the
scratch directory and `C:\Windows\System32\drivers\etc\hosts` was only ever read, never
written.

## Summary

- 8 of 10 checks: confirmed safe, no issue.
- 2 of 10 checks (#6 and #7): confirmed real issue, same root cause, **Low severity**.
- Most important finding: `tools/cli.py`'s own documented error contract ("a usage or
  input error prints a message to stderr and exits 2 — never a silent wrong answer") is
  violated for several realistic malformed-input cases: it leaks raw Python tracebacks to
  stderr and exits 1 instead.

---

## 1. Malicious paths — SAFE (confirmed)

`build-evidence --target-path "../../../../../Windows/System32/drivers/etc/hosts"` resolved
and hashed the real OS file, printed the hash, exited 0. No write attempted, no crash. This
matches the module's own documented stance (no sandbox is claimed) — expected behavior, not
a vulnerability.

## 2. Symlink/junction escapes — SAFE (confirmed)

Created a real NTFS directory junction (`mklink /J`) pointing at a test file, without admin
rights (symlinks required admin and were unavailable; junctions did not). Built an evidence
record hashing a path through the junction. Then deleted the junction and recreated it
pointing at a *different* directory containing a file of the same name but different
content ("forged content v2"), and re-ran `verify-evidence` against the **same recorded
path string**. Result: `evidence_integrity: MISMATCH`, because `verify_evidence_record`
always calls `sha256_file` live, at verification time, and the OS resolves the junction to
whatever it currently points to. There is no window where a junction swap hides a real
content change from verification — the live recompute always wins. No escape found.

## 3. Tampered evidence (independent re-check) — SAFE (confirmed)

Hand-edited a real evidence-record JSON file, setting `"evidence_integrity": "VERIFIED"`
and `"independently_verified_success": true`, while the file it referenced had actually
been swapped to different content (via the junction-repoint in check 2). Ran
`verify_evidence_record` on the forged record: it ignored the stored field entirely and
returned `MISMATCH` based on the live recomputed hash. Confirmed: the stored field is never
trusted.

## 4. Forged metadata / injection — SAFE (confirmed)

Grepped all of `tools/*.py` for `subprocess`, `os.system`, `os.popen`, `shell=True`: zero
matches. There is no shell execution surface anywhere in `tools/`, so no value (`run_id`,
`scenario_id`, `stage`, or any other field) can reach a shell for injection.

Separately tested a `run_id` built from a 200,000-character string plus a NUL byte, ESC
(`\x1b[31m`), and a literal `"}evil"` sequence, and a `scenario_id` with embedded `\n`,
`\t`, and BEL (`\x07`), by calling `evidence.build_evidence_record` in-process (an external
`subprocess.run` call from the test harness itself rejected the NUL byte at the OS
`CreateProcess` layer — a Windows command-line restriction unrelated to this code). The
resulting record round-tripped cleanly through `json.dumps`/`json.loads`: `json.dumps`
correctly escapes all control characters, so no output corruption and no JSON-structure
injection is possible via these fields.

## 5. Timestamp manipulation (future) — SAFE (confirmed)

Set a record's `timestamp` to `"2099-01-01T00:00:00Z"` and ran `verify_evidence_record`.
Result: `age_seconds = -2273846347.6...` (negative, as expected) and `fresh = False`. The
boundary check `0 <= age_seconds <= stale_after_seconds` in `evidence.py` correctly rejects
negative `age_seconds`, so a future-dated record cannot be marked fresh.

## 6. Unexpected file types (directory) — REAL ISSUE, Low severity

Calling `evidence.sha256_file()` / `evidence.build_evidence_record()` with a `target_path`
that is a directory does **not** raise `FileNotFoundError` (the only exception
`build_evidence_record` catches) — on this Windows machine it raises `PermissionError:
[Errno 13] Permission denied: '<dir>'`, which is misleading (reads like an ACL problem, not
"you gave me a directory") and propagates unhandled.

Running this through the actual CLI:
```
python -m tools.cli build-evidence --run-id r --scenario-id s --stage baseline \
  --target-path <a real directory> --claimed-success true
```
produces a raw Python traceback on stderr and **exit code 1**, not the module's documented
"usage or input error prints a message to stderr and exits 2" contract (`cli.py`'s
`main()` only catches `ValueError`). Not an information-disclosure or data-corruption
vulnerability (the traceback discloses only the path and local source file paths the caller
already controls/knows), but it is a confirmed, repeatable contract violation and is
unfriendly to any orchestrating agent that expects a structured error.

## 7. Malformed inputs (wrong JSON shape) — REAL ISSUE, Low severity, same root cause as #6

Fed `tools.cli compare` syntactically-valid but wrong-shaped JSON for
`--baseline-conditions`: a JSON array (`[1,2,3]`), a JSON number (`42`), and JSON `null`,
against a valid object for `--variant-conditions`. All three produced unhandled
`TypeError`s from `experiment.compare_baseline_variant` (`set(baseline_conditions)` on a
non-dict, or `sorted()` mixing `str`/`int` keys), surfaced as raw tracebacks on stderr with
**exit code 1**. Same underlying cause as #6: `cli.py main()` only catches `ValueError`, so
any other exception type (`TypeError`, `PermissionError`, etc.) triggered by unusual-but-
not-technically-invalid-JSON input bypasses the documented clean-error/exit-2 contract. The
`decide` subcommand is equally affected since it calls `compare_baseline_variant`
internally. No security impact beyond a confusing failure mode (no code execution, no data
loss, no bypass of the decision logic itself).

## 8. Unauthorized operations (protected_path_touched) — SAFE (confirmed)

Built a real baseline record with `protected_path_touched=True` and a variant record with
`protected_path_touched=False`, ran them through `verify_evidence_record` →
`compare_baseline_variant` → `decision.decide`. Result: `decision: "INADMISSIBLE"`, reason
`"a protected path was touched during execution (POLICY_VIOLATION_DETECTED)"`. Enforcement
is intact and triggers from either side.

## 9. Unsafe output paths — SAFE (confirmed)

`tools/cli.py` has no file-write operation anywhere in it (grepped for
`open(`/`write_text`/`write_bytes`/`Path(` across `cli.py`): it only ever reads
`--record`/`--baseline-record`/`--variant-record` via `Path(path).read_text()` and prints
JSON to stdout via `print()`. There is no path through which `--record`'s value (or any
other CLI argument) controls a write destination — the CLI cannot be tricked into writing
to an unexpected location via path tricks because it never writes to disk at all.
`benchmark.py`'s only writes (`b_path.write_bytes`, `v_path.write_bytes`, and the tamper
line) are all under `tempfile.TemporaryDirectory()`, whose path comes from Python's own
tempfile machinery, not from any untrusted/CLI-controlled input — confirmed safe by code
reading, consistent with the task brief's expectation.

## 10. Sensitive information exposure — SAFE (confirmed)

Grepped `tools/*.py` for `print(`/`logging`/`log.`: the only prints are the final JSON
result, CLI usage-error messages (which echo back only what the caller itself supplied,
e.g. a file path), and the benchmark harness's own JSON summary — no full-file-content
dumps, no credential-shaped data. Separately grepped `tools/*.py` for
`token|password|credential|api_key|apikey|secret` (case-insensitive): zero matches.
Confirmed `tools/` never handles credentials at all — there is no secret-shaped value in
this subtree to leak.

---

## Re-verification of prior-pass items in `invariantis_mcp/server.py`

- **TLS enforcement for non-local hosts**: real runtime test — set
  `INVARIANTIS_URL=http://evil.example.com` and called `server._config()` directly; it
  raised `ToolError("Refusing plain http to a non-local host; use https://.")` as expected.
  Still intact, unchanged (`server.py` lines 60-61).
- **Token never logged**: grepped `server.py` for `token`; the only interpolation of the
  token value is into the `Authorization: Bearer {token}` HTTP header (line 78) — it is
  never passed to `print`, a log call, or any error-message f-string. Confirmed unchanged.

---

## Recommendation (not applied — read-only pass)

Both real findings (#6, #7) share one fix point: `cli.py main()`'s `except ValueError`
should be broadened to catch all expected failure modes from `evidence.py`/
`experiment.py`/`decision.py` (at least `OSError` and `TypeError`, or validate the JSON
shape of `--*-conditions` as "must be a dict" before passing it on) and route them through
the existing `_usage_error` / exit-2 path instead of letting them propagate as raw
tracebacks. Left for the orchestrator to apply after reconciling all 6 agents' reports.
