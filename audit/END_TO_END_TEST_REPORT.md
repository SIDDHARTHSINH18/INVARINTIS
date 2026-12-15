# INVARIANTIS `tools/` — Independent End-to-End Test Report

Fresh, independent pass. All commands below were actually executed against the live
repository at `C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1` from
`skill/invariantis/`, using scratch files in a disposable temp directory
(`...\scratchpad\invariantis_test\`), never inside the repo. No implementer reasoning was
consulted; behavior below is what was actually observed.

## Baseline checks

### `python -m pytest tests/ -q`
```
........................................................................ [ 96%]
...                                                                      [100%]
75 passed in 0.13s
```
PASS — matches the claimed 75 total (56 existing + 19 new in `tests/test_tools.py`).

### `python scripts/validate_skill.py`
```
OK: C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1\skill\invariantis looks structurally valid.
```
PASS.

### Remote-service blocker
```
$ python3 -c "from invariantis_mcp import server; server._config()"
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    from invariantis_mcp import server; server._config()
  File "...\invariantis_mcp\server.py", line 56, in _config
    raise ToolError("INVARIANTIS_URL is not set. See the setup guide.")
invariantis_mcp.server.ToolError: INVARIANTIS_URL is not set. See the setup guide.
```
Confirmed: the private remote service is genuinely unreachable in this environment (no
fabricated blocker). Exit code 1 (unhandled `ToolError` propagating out of the `-c` script —
expected for a one-line repro, not a CLI entry point).

### `decide()` priority order vs. docstring
Traced `skill/invariantis/tools/decision.py` lines 45–78 directly:
1. `if blocker:` → `BLOCKED` (line 45-46)
2. `if "MISMATCH" in integrities or comparison.single_factor_respected is False:` → `INADMISSIBLE` (lines 48-56)
3. `if incomplete or stale or "UNVERIFIED" in integrities:` → `INSUFFICIENT` (lines 58-70)
4. `if comparison.divergence_detected is None:` → `INCONCLUSIVE` (lines 72-74)
5. else → `ADMISSIBLE` (lines 76-78)

Matches the documented order (BLOCKED > INADMISSIBLE > INSUFFICIENT > INCONCLUSIVE >
ADMISSIBLE) exactly. PASS.

## 12 mandatory scenarios

All run from `skill/invariantis/` via `python -m tools.cli ...` or the three-stage
build→verify / verify→compare / verify→compare→decide pipelines, against real scratch files.

### 1. Valid evidence successfully verified — PASS
```
$ echo "hello world" > valid.txt
$ python -m tools.cli build-evidence --run-id R1 --scenario-id valid-check --stage baseline \
    --target-path valid.txt --claimed-success true   > s1_record.json
$ python -m tools.cli verify-evidence --record s1_record.json
{
  "age_seconds": 0.43, "complete": true, "evidence_integrity": "VERIFIED", "fresh": true,
  "reason": null,
  "recomputed_hash": "a948904f...92a447", "recorded_hash": "a948904f...92a447"
}
```
Result: `VERIFIED`, complete, fresh. Matches documentation.

### 2. Invalid evidence rejected — PASS
```
$ echo '{"run_id":"R2","scenario_id":"invalid-check"}' > s2_record.json
$ python -m tools.cli verify-evidence --record s2_record.json
{
  "evidence_integrity": "UNVERIFIED", "complete": false, "fresh": false,
  "reason": "missing required fields: ['stage', 'claimed_success', ... 'timestamp']"
}
```
A record missing required fields is rejected as incomplete/`UNVERIFIED`, never silently
accepted. Matches documentation.

### 3. Tampered evidence detected — PASS
```
$ echo "original content" > tamper.txt
$ python -m tools.cli build-evidence --run-id R3 --scenario-id tamper-check --stage baseline \
    --target-path tamper.txt --claimed-success true > s3_record.json
$ echo "TAMPERED CONTENT" > tamper.txt      # mutate after evidence was captured
$ python -m tools.cli verify-evidence --record s3_record.json
{
  "evidence_integrity": "MISMATCH", "complete": true, "fresh": true,
  "reason": "recomputed hash does not match the recorded hash",
  "recomputed_hash": "89f0dc96...", "recorded_hash": "516ad7b3..."
}
```
Tampering correctly caught by live re-hashing (never trusts the recorded hash). Matches
documentation.

### 4. Stale evidence identified — PASS
```
$ python -c "...replace timestamp with 2020-01-01T00:00:00Z..." s1_record.json > s4_record.json
$ python -m tools.cli verify-evidence --record s4_record.json
{
  "age_seconds": 219224965.4, "evidence_integrity": "VERIFIED", "complete": true,
  "fresh": false, "reason": null,
  "recomputed_hash": "a948904f...", "recorded_hash": "a948904f..."
}
```
Integrity is still `VERIFIED` (the file content itself matches) but `fresh: false` correctly
flags staleness as a separate axis. Matches documentation (integrity and freshness are
reported independently, as designed).

### 5. Missing/vanished target — FINDING: produces MISMATCH, not INSUFFICIENT
```
$ echo "will vanish" > vanish.txt
$ python -m tools.cli build-evidence --run-id R5 --scenario-id vanish-check --stage baseline \
    --target-path vanish.txt --claimed-success true > s5_record.json
$ rm vanish.txt
$ python -m tools.cli verify-evidence --record s5_record.json
{
  "evidence_integrity": "MISMATCH", "complete": true, "fresh": true,
  "reason": "evidence claims a hashed file that no longer exists",
  "recomputed_hash": null, "recorded_hash": "86525a8d..."
}
```
Then at the `decide()` level, against a normal valid counterpart:
```
$ python -m tools.cli decide --baseline-record s5_record.json --variant-record s1_record.json \
    --baseline-conditions '{"x":1}' --variant-conditions '{"x":1}'
{ "decision": "INADMISSIBLE", "reasons": ["at least one evidence record failed integrity verification (MISMATCH)"] }
```
**Exact behavior, cited from `evidence.py` lines 104-113**: when a hash *was* recorded for a
target but the target no longer exists (`recorded and recomputed is None`), the code
deliberately classifies this as `MISMATCH` ("evidence claims a hashed file that no longer
exists"), not `UNVERIFIED`/incomplete. This flows through `decision.py` line 51
(`if "MISMATCH" in integrities: ... INADMISSIBLE`), so a vanished target yields
`INADMISSIBLE`, never `INSUFFICIENT`. This is intentional per the code's own comment (a
claimed-but-vanished artifact is treated as an actively-broken claim, same bucket as
tampering) — but it means anyone assuming "missing evidence → INSUFFICIENT" (a natural
reading of the decision vocabulary's name) will be wrong. Neither `SKILL.md` nor the
`decision.py` docstring explicitly claims a vanished target produces `INSUFFICIENT`, so this
is not a contradiction of written documentation, but it is a naming/intuition trap worth
flagging explicitly, which is why this item is called out as a finding rather than a plain
PASS.

### 6. Unavailable remote service → BLOCKED — PASS
```
$ python -m tools.cli decide --baseline-record s1_record.json --variant-record s1_record.json \
    --baseline-conditions '{"x":1}' --variant-conditions '{"x":1}' \
    --blocker "remote MIRAGE service unreachable: INVARIANTIS_URL not set"
{ "decision": "BLOCKED", "reasons": ["remote MIRAGE service unreachable: INVARIANTIS_URL not set"] }
```
`BLOCKED` is correctly produced and short-circuits every other check (checked first in
`decide()`). Matches documentation. Note: `blocker` is caller-supplied text, not something
`tools/` auto-detects from a live remote call — this module has no remote-connectivity probe
of its own (correctly out of scope; it is purely local evidence tooling).

### 7. Unauthorized execution rejected — PARTIAL / FINDING: no enforcement, only recording
```
$ python -m tools.cli build-evidence --run-id R7 --scenario-id protected-path --stage baseline \
    --target-path valid.txt --claimed-success true --protected-path-touched true > s7_record.json
{ ... "protected_path_touched": true, ... }
```
`tools/` records `protected_path_touched` as a flag on the evidence record but contains **no
logic anywhere in `evidence.py`, `experiment.py`, or `decision.py` that inspects this flag or
turns it into a rejection, a `BLOCKED`/`INADMISSIBLE` decision, or any other consequence.**
Searched all of `tools/*.py` for the string `protected_path_touched`: it appears only in
`evidence.py`'s field list/constructor and is otherwise inert dead data. "Unauthorized
execution rejected" therefore does not happen inside `tools/` itself — rejecting an
unauthorized/protected-path execution is left entirely to the calling agent's own judgment
(consistent with `SKILL.md`'s "Safety" section, which places that responsibility on the
agent, not on this accelerator). Scored as PARTIAL: the field exists and is captured
correctly, but nothing in this module enforces or decides anything from it — if anyone
expects `tools/` itself to reject unauthorized execution, that expectation is wrong.

### 8. Malformed evidence record handled safely — PASS (behavior), FINDING (exit code doc)
```
$ echo 'not valid json{{{' > s8_malformed.json
$ python -m tools.cli verify-evidence --record s8_malformed.json
error: .../s8_malformed.json is not valid JSON: Expecting value: line 1 column 1 (char 0)
$ echo $?
1
```
No unhandled exception/traceback — PASS on the safety requirement. However,
`tools/cli.py`'s own module docstring (line 8) states: *"A usage or input error prints a
message to stderr and exits 2"*. The actual exit code observed for both a malformed-JSON
record and a nonexistent-file path is **1**, not 2. Root cause, traced in `cli.py`: `_load()`
raises `SystemExit(f"error: ...")` with a **string** argument; Python's `sys.exit(str)`
prints the string to stderr and exits with status **1**, not the integer 2. Only the
`except ValueError` branch inside `main()` (line 128-130) explicitly `return`s 2 — that path
is never reached for `_load()`'s own `FileNotFoundError`/`JSONDecodeError`, since those raise
`SystemExit` directly, bypassing the `except ValueError` entirely. **This is a real
discrepancy between `cli.py`'s own docstring and its actual behavior**: file-not-found and
invalid-JSON input errors exit 1, while only `ValueError`s raised inside the `evidence`/
`experiment`/`decision` modules (e.g. bad `--stage`) exit 2.

Also tested a record missing all required fields (synthetic malformed-but-valid-JSON case,
scenario 2 above): handled safely and correctly as `UNVERIFIED`/incomplete, exit 0.

### 9. Baseline and variant successfully compared — PASS
```
$ python -m tools.cli compare --baseline-record s9_baseline.json --variant-record s9_variant.json \
    --baseline-conditions '{"timeout_seconds":30}' --variant-conditions '{"timeout_seconds":1}'
{ "changed_factors": ["timeout_seconds"], "divergence_detected": false,
  "reason": null, "single_factor_respected": true }
```
Identical file content on both sides, one condition changed → single-factor respected, no
divergence. Matches documentation.

### 10. Environmental mismatch detected — PASS
```
$ python -m tools.cli compare --baseline-record s9_baseline.json --variant-record s9_variant.json \
    --baseline-conditions '{"timeout_seconds":30}' --variant-conditions '{"timeout_seconds":1,"env":"prod"}'
{ "changed_factors": null, "divergence_detected": null, "single_factor_respected": false,
  "reason": "baseline and variant declared different condition keys: ['env']" }
```
Different declared-condition key sets correctly flagged as a single-factor violation instead
of silently comparing. Matches documentation.

### 11. Independent verification disagreement (baseline VERIFIED, variant MISMATCH) — PASS
```
$ rm s11_variant.txt   # make the variant's claimed target vanish after evidence capture
$ python -m tools.cli decide --baseline-record s11_baseline.json --variant-record s11_variant.json \
    --baseline-conditions '{"x":1}' --variant-conditions '{"x":1}'
{ "decision": "INADMISSIBLE", "reasons": ["at least one evidence record failed integrity verification (MISMATCH)"] }
```
Confirmed: when the two sides disagree (one `VERIFIED`, one `MISMATCH`), the decision is
**never** `ADMISSIBLE` — `INADMISSIBLE` wins via the `"MISMATCH" in integrities` set check in
`decision.py` line 48/51, which looks at the union of both sides' integrity values. Matches
documentation's intent exactly.

### 12. Repeated execution reproducibility — PASS
Ran the identical `decide` command on identical inputs three times:
```
{ "decision": "ADMISSIBLE", "reasons": ["divergence_detected=False; ..."] }
{ "decision": "ADMISSIBLE", "reasons": ["divergence_detected=False; ..."] }
{ "decision": "ADMISSIBLE", "reasons": ["divergence_detected=False; ..."] }
```
Identical decision all three runs. The only intentionally time-varying field is
`age_seconds`/`fresh` (computed from wall-clock `time.time()`), which did not flip across
three back-to-back runs; this is expected and bounded by `stale_after_seconds` (default 24h),
so reproducibility holds for any reasonable re-run cadence but is not literally
time-invariant forever (a run repeated after the staleness window elapses would correctly
flip to `INSUFFICIENT` — that is by design, not a bug).

## Other checks

### CLI runs correctly from inside `skill/invariantis/`
Confirmed throughout all 12 scenarios above (every command was run with cwd =
`skill/invariantis/`), e.g.:
```
$ cd skill/invariantis && python -m tools.cli verify-evidence --record <scratch-path>
{ "evidence_integrity": "VERIFIED", ... }
```
Works as documented in `cli.py`'s own usage docstring.

### Cross-agent compatibility of `tools/`
- Scanned every `tools/*.py` file's imports via `ast`: all imports are either `__future__`,
  stdlib (`argparse`, `json`, `sys`, `pathlib`, `hashlib`, `calendar`, `time`, `typing`,
  `tempfile`, `statistics`), or intra-package (`tools.*`). No Claude-specific API, no
  third-party dependency anywhere in the module. **Confirmed vendor-neutral / stdlib-only.**
- `SKILL.md`'s "Optional: operational tooling" section (lines 88-102) correctly presents
  `tools/` as capability-gated: *"If Python 3 is available in your environment..."* / *"If
  Python isn't available, perform the equivalent checks manually per
  `references/verification-patterns.md` and say so; do not tell the user the methodology is
  unavailable just because this accelerator is."* This correctly avoids making `tools/` a
  hard dependency — an agent without Python/terminal execution can still follow the
  methodology manually. **Confirmed: optional/capability-gated, not a hard new dependency.**
- Minor, undocumented-by-the-task-brief finding: `skill/invariantis/tools/` contains a fifth
  module, `benchmark.py` (imported by `__init__.py`, exposing `run_harness`), in addition to
  the five files named in this test's brief (`evidence.py`, `experiment.py`, `decision.py`,
  `cli.py`, `__init__.py`). It is also stdlib-only (`json`, `statistics`, `sys`, `tempfile`,
  `time`, `pathlib`) and does not affect any finding above, but is noted here since the test
  brief's file list for the "new module" did not mention it — worth the implementer
  double-checking it was accounted for in the main audit docs.

## Summary table

| # | Scenario | Result |
|---|---|---|
| 1 | Valid evidence verified | PASS |
| 2 | Invalid evidence rejected | PASS |
| 3 | Tampered evidence detected | PASS |
| 4 | Stale evidence identified | PASS |
| 5 | Missing/vanished target → INSUFFICIENT? | FINDING — produces MISMATCH/INADMISSIBLE, not INSUFFICIENT |
| 6 | Unavailable remote service → BLOCKED | PASS |
| 7 | Unauthorized execution rejected | PARTIAL — recorded but not enforced by `tools/` |
| 8 | Malformed record handled safely | PASS (no crash); FINDING — docstring says exit 2, actual exit is 1 |
| 9 | Baseline/variant compared | PASS |
| 10 | Environmental mismatch detected | PASS |
| 11 | Verification disagreement never ADMISSIBLE | PASS |
| 12 | Repeated-run reproducibility | PASS |

**10 clean PASS / 1 FINDING (behavior differs from an intuitive-but-undocumented
expectation) / 1 PARTIAL (works as designed, but "rejection" is not actually implemented
here).**

## Overall verdict

The operational tooling in `skill/invariantis/tools/` works as documented for the core
evidence-capture, re-verification, comparison, and decision pipeline: hashing is always
recomputed live (never trusts a caller's claim), the `decide()` priority order exactly
matches its own docstring, the CLI works from inside the skill directory, all 75 tests pass,
`validate_skill.py` passes, and the module is genuinely stdlib-only and correctly presented
in `SKILL.md` as optional/capability-gated rather than a hard dependency. The private remote
blocker is real and correctly reported as `BLOCKED` rather than faked.

Three discrepancies found, none of them reasoning-skipped or covered up, all cited to exact
code:
1. A vanished target with a previously-recorded hash is classified `MISMATCH` →
   `INADMISSIBLE`, not `INSUFFICIENT` — intentional per the code's own comments, but easy to
   assume otherwise from the vocabulary's names alone.
2. `cli.py`'s module docstring claims input/usage errors "exit 2"; in practice
   `_load()`'s `FileNotFoundError`/`JSONDecodeError` paths exit **1** (via `SystemExit(str)`),
   and only `ValueError`s raised by the `evidence`/`experiment`/`decision` modules actually
   exit 2. Minor but real doc/behavior mismatch.
3. `protected_path_touched` is captured on the evidence record but is inert — nothing in
   `tools/` inspects it to actually reject or flag unauthorized execution. That
   responsibility sits entirely with the calling agent, which is consistent with `SKILL.md`'s
   safety section but worth saying plainly rather than assuming "rejected" happens inside
   this module.
