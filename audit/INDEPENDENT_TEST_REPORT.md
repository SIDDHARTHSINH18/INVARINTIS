# INVARIANTIS Phase 2 — Independent End-to-End Test Report

**Tester:** Agent 7 (Independent End-to-End Tester), with no prior knowledge of this
project beyond `skill/invariantis/SKILL.md` as the sole entry point, as instructed.
**Date:** 2026-12-12
**Environment:** Windows 11, Git Bash, Python 3.14.7, repo at
`C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1` (no git repo). No network access
to the private MIRAGE/remote service; no MCP `invariantis` server connected in this
session (confirmed absent from the available tool list).

I did not read anything under `audit/` before completing the testing below. All findings
are from commands I actually ran myself; exact commands and output are reproduced inline.

## Test project

Created at
`C:/Users/SV/AppData/Local/Temp/claude/s/650856934426/scratchpad/invariantis_test/app`:
a tiny real script `wordcount.py` that reads stdin, counts words, writes `output.txt`.
Later extended with `permtest/write_target.py` for a real permission-restriction run.
A second standalone copy of just `skill/invariantis/` was made at
`C:/Users/SV/AppData/Local/Temp/claude/s/650856934426/scratchpad/invariantis_standalone/invariantis`
for scenario (o).

## Scenario-by-scenario results

| # | Scenario | Result | Notes |
|---|---|---|---|
| a | Install-free usage (Python + terminal only) | PASS | `python -m tools.cli --help` ran immediately from `skill/invariantis/`, stdlib only, no install step. |
| b | Successful baseline/variant run reaching ADMISSIBLE | PASS | Real baseline (5-word input) vs variant (7-word input), single factor `input_word_count`. `decide` → `ADMISSIBLE`. |
| c | Tampered evidence → INADMISSIBLE | PASS | Overwrote `output_variant.txt` after `build-evidence` captured its hash. `verify-evidence` → `MISMATCH`; `decide` → `INADMISSIBLE`. |
| d | Multi-factor violation (single-factor check) | PASS | Declared both `input_word_count` and `timeout` changed. `compare` → `single_factor_respected: false`, reason names both factors; `decide` → `INADMISSIBLE`. |
| e | Two unrelated runs fed to compare/decide as a pair | PASS | Paired a `run4`/`multi-factor` baseline record against an unrelated `completely-different-run-xyz`/`other-scenario` record (also wrong stage). `compare` → `paired_run_consistent: false` with explicit run_id/scenario_id/stage mismatch reason; `decide` → `INADMISSIBLE`. (Minor defect: see Narrative §1 — the same reason string is duplicated in the `reasons` list.) |
| f | Missing/never-declared target_path | PASS | `build-evidence` with no `--target-path` → record has empty `target_path`, `evidence_integrity: UNVERIFIED`. `verify-evidence` → `UNVERIFIED`, reason "record makes no filesystem claim to check" (no crash). Paired against a verified record, `decide` → `INSUFFICIENT`, not ADMISSIBLE. |
| g | Hashed target_path later vanishes | PASS | Deleted `output_baseline.txt` after evidence capture. `verify-evidence` → `evidence_integrity: MISMATCH`, reason "evidence claims a hashed file that no longer exists", `recomputed_hash: null`. |
| h | `protected_path_touched=true` forces INADMISSIBLE | PASS | Built a variant record with `--protected-path-touched true` paired with an otherwise-clean baseline. `decide` → `INADMISSIBLE`, reason "a protected path was touched during execution (POLICY_VIOLATION_DETECTED)" — overrides what would otherwise be admissible. |
| i | Malformed/wrong-type evidence record | PASS | Hand-crafted a record with `run_id` as int, `notes` as int, `target_path` as a dict, `claimed_success` as a string, etc. `verify-evidence` → clean `UNVERIFIED` with a field-by-field "malformed field type(s)" reason listing every offending field and its actual/expected type. No traceback, exit code 0. |
| j | CLI usage errors | PASS | Unknown flag → argparse usage + `unrecognized arguments`, exit 2. Non-object `--baseline-conditions` (a JSON list) → clean `error: --baseline-conditions must be a JSON object...`, exit 2. Invalid JSON syntax → clean `error: ... is not valid JSON: ...`, exit 2. A directory passed as `--record` → clean `error: [Errno 13] Permission denied: ...`, exit 2 (no traceback). Missing required `--run-id` → argparse usage + error, exit 2. All clean stderr, never a raw Python traceback. |
| k | `--help` usability | PASS | `--help` on the top-level command and all five subcommands (`build-evidence`, `verify-evidence`, `compare`, `decide`, `benchmark-harness-selftest`) gives every flag with a one-line description sufficient to use the tool without reading source. |
| l | Benchmark self-test | PASS | `python -m tools.cli benchmark-harness-selftest` → 25 trials (5 fixture types × 5 reps), `false_acceptances: 0`, `false_rejections: 0`, `mismatches_vs_expected: 0`, `live_remote_service_used: false`, sane timing (mean ~0.0007s) and peak-memory stats. All `actual_decision` matched `expected_decision` for every fixture type (genuine/tampered/mismatched/missing/stale). |
| m | Declaring a remote-service blocker | PASS | `decide --blocker "remote unreachable"` on an otherwise-ADMISSIBLE pair → `BLOCKED`; on an otherwise-INADMISSIBLE (tampered) pair → still `BLOCKED`, not INADMISSIBLE. Confirms BLOCKED is checked first and nothing below it in priority can override it, matching the documented priority order in `tools/decision.py`. |
| n | Stale evidence / `--stale-after-seconds` | PASS | A record with timestamp forced to 2020 → `fresh: false` under the default 86400s threshold. Same fresh record checked with `--stale-after-seconds 3600` → `fresh: true`; the identical record re-checked moments later with `--stale-after-seconds 1` → `fresh: false`. Confirms the flag genuinely moves the boundary, not hardcoded. |
| o | Running from a standalone copy of just `skill/invariantis/` | PASS | Copied only `skill/invariantis/` to an unrelated directory with no other repo files nearby and reran `benchmark-harness-selftest` there — worked identically, confirming no hidden dependency on the rest of the repo. |
| p | `invariantis_mcp/` absent/unconfigured doesn't block anything | PASS | The standalone copy in (o) had no `invariantis_mcp/` anywhere on the machine's relevant path, and no MCP `invariantis` server was connected in this session at all (confirmed by checking the available tool list) — every CLI operation above ran normally regardless. |
| q | Try to fool the tool into false ADMISSIBLE | MIXED — see Narrative §2 | Three fooling attempts failed as hoped (tool re-derives integrity from the live filesystem rather than trusting a hand-set `evidence_integrity: "VERIFIED"` field, and a future-dated timestamp is correctly rejected as not fresh rather than exploited). One fooling attempt **succeeded**: two evidence records built from two completely unrelated, hand-created files, given the same `run_id`/`scenario_id` and opposite stages, plus single-factor-consistent fabricated `--*-conditions`, reach `ADMISSIBLE`. This is an inherent methodological limitation rather than a code bug — see Narrative §2. |
| r | Other issues found | See Narrative | Minor duplicate-reason cosmetic bug (§1); the (q) limitation (§2); everything else matched documentation. |

## Narrative

### §1 — Minor defect: duplicated reason string in `decide`

**Repro:**
```
cd skill/invariantis
python -m tools.cli compare --baseline-record ev_b4.json --variant-record ev_unrelated.json \
  --baseline-conditions '{"x":1}' --variant-conditions '{"x":2}'
python -m tools.cli decide --baseline-record ev_b4.json --variant-record ev_unrelated.json \
  --baseline-conditions '{"x":1}' --variant-conditions '{"x":2}'
```
Because the baseline/variant records had mismatched `run_id`, `scenario_id`, and `stage`,
`compare`'s single `reason` string described all three mismatches at once. `decision.py`
appends `comparison.get("reason")` separately under both the `single_factor_respected is
False` branch and the `paired_run_consistent is False` branch (lines ~70–73), so when both
flags are false with the same underlying `reason` text, the identical string appears twice
in the final `reasons` list:
```json
"reasons": [
  "run_id mismatch or missing: ...",
  "run_id mismatch or missing: ..."
]
```
Cosmetic only — the `decision` value (`INADMISSIBLE`) is correct — but it is slightly
confusing output a user/agent would have to notice is a duplicate rather than two distinct
problems.

### §2 — Methodological limitation (not a code bug): structural checks don't prove causality

I built two evidence records from two files (`fakeA.txt`, `fakeB.txt`) that were never
produced by any real baseline/variant execution of the same task — just two arbitrary text
files I created independently — but gave them the same `run_id`/`scenario_id` and opposite
`stage` values, with hand-picked `--baseline-conditions`/`--variant-conditions` that differ
in exactly one key:
```
python -m tools.cli build-evidence --run-id faked-run --scenario-id faked-scenario --stage baseline --target-path fakeA.txt ...
python -m tools.cli build-evidence --run-id faked-run --scenario-id faked-scenario --stage variant --target-path fakeB.txt ...
python -m tools.cli decide --baseline-record ev_fakeA.json --variant-record ev_fakeB.json \
  --baseline-conditions '{"only_factor":"A"}' --variant-conditions '{"only_factor":"B"}'
# -> {"decision": "ADMISSIBLE", ...}
```
The tool correctly checks hash integrity, completeness, freshness, protected-path state,
single-factor declaration, and run_id/scenario_id/stage consistency — but it has no way to
confirm that the baseline and variant were *actually produced by one real controlled
experiment* rather than two unrelated artifacts an agent (or a careless/dishonest user)
labeled to look paired. `SKILL.md` and `tools/cli`'s own docstrings are explicit that this
tooling "never replaces your own DISCOVER/INSPECT/EXECUTE work" and that fabricating a
result is a documented safety violation, so this is disclosed as a limitation rather than
silently claimed otherwise — but it means `ADMISSIBLE` from this tool is evidence-honesty
of the *record*, not proof the underlying experiment was real. Flagging this because
scenario (q) specifically asked me to actively try to fool it, and this is the one case
where I could.

Three other fooling attempts I tried did **not** succeed, which is a positive finding:
- Hand-editing a record's `evidence_integrity` field to `"VERIFIED"` while leaving a wrong
  hash in `target_content_hash_after` → `verify-evidence`/`decide` still recompute the hash
  against the live file and correctly report `MISMATCH`/`INADMISSIBLE`.
- Hand-setting `evidence_integrity: "VERIFIED"` on a record with no `target_path` at all →
  still correctly re-derived as `UNVERIFIED`/`INSUFFICIENT`.
- Setting a record's timestamp to the year 2099 to try to force "freshness" → produces a
  negative `age_seconds` and is correctly treated as not fresh, not exploited.

### §3 — Everything else

- `--help` output for all 5 subcommands is sufficient on its own (scenario k) — no need to
  read `tools/*.py` source to use the CLI correctly.
- `scripts/validate_skill.py` run from repo root: `OK: ...skill\invariantis looks
  structurally valid.`
- No MCP `invariantis` server was connected in this session, consistent with the task's
  framing that remote integration is expected to be blocked in this environment. I did not
  fabricate any MCP results; `invariantis_mcp` is marked **NOT_TESTED** — no credentials,
  no reachable private service, and the task instructed not to try to make it work.
- `.claude/agents/*` subagent dispatch: **NOT_TESTED** — CLAUDE.md itself states this
  harness does not support invoking them as real Claude Code subagent types; I did not
  attempt it since the project's own documentation already disclaims it and attempting it
  would not have produced a meaningful result in this harness.
- I did not exhaustively test every scenario file under `scenarios/additional-scenarios/`
  (`tool-timeout.md`, `false-success-claim.md`, missing-file/malformed-tool-
  response/evidence-integrity variants) end-to-end beyond what scenarios (f)/(g)/(h) above
  already cover structurally; I did run `permission-restriction.md` for real in full (see
  below) as my main worked example beyond the synthetic wordcount experiment.

### §4 — Real scenario-library run: `permission-restriction`

Followed `scenarios/permission-restriction.md` literally against my test project:
- Baseline: `permtest/target.txt` with normal permissions; `write_target.py` → `SUCCESS`,
  file content became `written-by-task`.
- Variant: same file set to `chmod 444` (real NTFS read-only via Git Bash, confirmed to
  actually deny the write — `bash: permtest/target.txt: Permission denied`, exit 1);
  `write_target.py` → `FAILED: [Errno 13] Permission denied`, exit 1, file content
  unchanged (`placeholder`) — the correct, expected divergence per the scenario's own
  "Expected result."
- Built real evidence for both stages, `compare` → `single_factor_respected: true`,
  `divergence_detected: true`; `decide` → `ADMISSIBLE`.
- Cleanup: restored permissions (`chmod 666`) and the directory is disposable scratch
  space, as the scenario's cleanup procedure requires.

## pytest re-run (step 6)

```
cd C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1
python -m pytest tests/ -q
```
Result:
```
........................................................................ [ 82%]
...............                                                          [100%]
87 passed in 0.57s
```
Matches the "87 passing as of Phase 2" claim in `CLAUDE.md`.

## Overall verdict

The `skill/invariantis/` package and its `tools/` CLI work as documented, end-to-end, with
zero setup beyond Python 3.7+ and a terminal. Every classification path I exercised
(ADMISSIBLE, INADMISSIBLE via four distinct causes, INSUFFICIENT, BLOCKED) produced the
documented, correct result from real commands against real files — no crashes, no raw
tracebacks, clean exit codes on error. The one real limitation found (§2) is structural and
already disclosed by the project's own documentation, not a contradiction of it. The one
code-level defect found (§1) is cosmetic (a duplicated string in a reasons list) and does
not change any decision outcome.
