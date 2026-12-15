# SECURITY_TEST_REPORT.md — Phase 2

Source: Agent 5 (Security/Adversarial), a `general-purpose` subagent dispatched read-only
against the already-implemented `skill/invariantis/tools/` module, then independently
reviewed and fixed by the orchestrator. Full agent output:
`audit/phase2_findings_security_adversarial.md`.

## Scope
`skill/invariantis/tools/` (evidence.py, experiment.py, decision.py, cli.py, benchmark.py)
and a re-check of `invariantis_mcp/`'s TLS-enforcement and token-handling. The remote MIRAGE
engine is out of scope (different project, no local engine here).

## Result: 8/10 adversarial checks confirmed safe, 2/10 found a real (Low-severity) defect

### Confirmed safe (live tests, real files/commands)
- Malicious/arbitrary paths — module hashes whatever resolves; no sandbox is claimed, so
  this is expected behavior, not a vulnerability.
- Junction/symlink swap-after-hash — `verify_evidence_record` always recomputes the hash
  live at verify time, so a swapped target is caught as MISMATCH every time.
- Tampered-evidence stored-field spoofing — a hand-edited record claiming
  `evidence_integrity: "VERIFIED"` is ignored; the recomputed hash always wins.
- No shell-injection surface — zero `subprocess`/`os.system` calls anywhere in `tools/`.
- Control-character / huge-string metadata — `json.dumps` escapes safely; no crash.
- Future/garbage timestamps — negative `age_seconds` correctly fails freshness rather than
  being misread as "very fresh."
- `protected_path_touched` enforcement — a real test with the field set confirmed
  `decide()` returns INADMISSIBLE.
- No untrusted-controlled write paths in `cli.py`/`benchmark.py`; no credential handling or
  sensitive-data logging in `tools/`. MCP server's TLS-enforcement-for-non-local-hosts and
  "token never logged" behavior both re-verified intact via a live test and a source grep.

### Confirmed defect (Low severity, fixed this phase)
`tools/cli.py`'s `main()` only caught `ValueError`, so two real inputs produced an
**unhandled Python traceback** instead of the documented "usage error → clean message,
exit 2" contract:
- `build-evidence --target-path <a directory>` → raised an uncaught `PermissionError`
  (Windows) / `IsADirectoryError` (POSIX).
- `compare`/`decide` given syntactically-valid-but-wrong-shaped JSON (an array, number, or
  null instead of an object) for `--baseline-conditions`/`--variant-conditions` → raised an
  uncaught `TypeError` deep inside `experiment.py`.

No security impact was found (no injection, no data loss, no corruption, no information
disclosure beyond a stack trace) — this is a robustness/contract-violation bug, not a
vulnerability.

**Fix applied** (two layers, so both CLI and direct library callers are protected):
1. `evidence.py`: `sha256_file`'s callers now catch `OSError` broadly (was
   `FileNotFoundError` only), so a directory or any other unreadable path is treated the
   same as "couldn't capture this evidence" rather than crashing.
2. `cli.py`: a new `_load_conditions()` helper validates that parsed JSON is actually a
   dict before use, naming which flag was malformed in the error; `main()`'s except clause
   is broadened to `(ValueError, TypeError, OSError)`, all routed to the documented
   exit-2 path.

Regression tests: `test_directory_as_target_path_handled_safely`,
`test_cli_conditions_wrong_shape_rejected_cleanly` (`tests/test_tools.py`).

## Verdict
No exploitable vulnerability found in the new local tooling. One robustness/contract gap
confirmed and fixed with regression coverage. Re-verified clean after the fix:
`python -m pytest tests/ -q` → 87 passed.
