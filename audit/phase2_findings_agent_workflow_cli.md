# Phase 2 Findings — Agent Workflow and CLI (Agent 4)

Scope: tested `skill/invariantis/SKILL.md` and `skill/invariantis/tools/cli.py` as a
compatible agent would — using only SKILL.md's text, `--help` output, and the CLI's own
error messages. No read of `cli.py`'s source was used to *drive* command usage (only to
set up the test plan beforehand, per the task brief). Repo itself was not modified; all
work files live in a disposable temp directory outside the repo.

## 1. Skill discovery

Frontmatter:
```yaml
name: invariantis
description: Use when asked to reliability-test an agent, workflow or project — design a
baseline/variant experiment, independently verify claimed success (don't trust the agent's
own report), classify a failure, or explain divergence between a "test environment" result
and a deployment condition. Works with whatever tools the host agent already has
(filesystem, terminal, test runner); an INVARIANTIS MCP connection is an optional add-on,
never required.
```
Assessment: yes, this would trigger correctly. It names the exact task class ("reliability-
test an agent, workflow or project"), names the method (baseline/variant, independent
verification, failure classification), and preempts the likely false assumption that an MCP
connector is required. No issues here.

## 2. Correct invocation instructions

SKILL.md's "Optional: operational tooling" section says: run `python -m tools.cli
build-evidence|verify-evidence|compare|decide ...` "from inside this skill's own directory."

Ran for real from `skill/invariantis/`:
```
$ python -m tools.cli --help
usage: tools.cli [-h]
                 {build-evidence,verify-evidence,compare,decide,benchmark-harness-selftest} ...

Command-line entry point for skill/invariantis/tools/.

positional arguments:
  {build-evidence,verify-evidence,compare,decide,benchmark-harness-selftest}
    benchmark-harness-selftest
                        Local self-test only - never a live remote-service
                        benchmark.

options:
  -h, --help            show this help message and exit
```
Works as written, exit 0. One gap: SKILL.md lists four subcommands
(`build-evidence|verify-evidence|compare|decide`) but the CLI actually ships a fifth,
`benchmark-harness-selftest`, undocumented in SKILL.md (it's only named in this audit's own
task brief, not in the skill doc). Not a breakage, just an undocumented capability — an
agent following only SKILL.md wouldn't know this subcommand exists unless it ran `--help`
itself (which it should, per good practice, but SKILL.md doesn't say to).

## 3. CLI discoverability

Ran `--help` for all five subcommands. Example (`build-evidence`):
```
usage: tools.cli build-evidence [-h] --run-id RUN_ID --scenario-id SCENARIO_ID
                                --stage {baseline,variant}
                                [--target-path TARGET_PATH]
                                [--claimed-success CLAIMED_SUCCESS]
                                [--hash-before HASH_BEFORE]
                                [--process-exit-code PROCESS_EXIT_CODE]
                                [--wall-clock-seconds WALL_CLOCK_SECONDS]
                                [--protected-path-touched PROTECTED_PATH_TOUCHED]
                                [--notes NOTES]

options:
  -h, --help            show this help message and exit
  --run-id RUN_ID
  --scenario-id SCENARIO_ID
  --stage {baseline,variant}
  --target-path TARGET_PATH
  --claimed-success CLAIMED_SUCCESS
  --hash-before HASH_BEFORE
  --process-exit-code PROCESS_EXIT_CODE
  --wall-clock-seconds WALL_CLOCK_SECONDS
  --protected-path-touched PROTECTED_PATH_TOUCHED
  --notes NOTES
```
Same pattern held for `verify-evidence --help`, `compare --help`, `decide --help`,
`benchmark-harness-selftest --help`: **every single argument across all five subcommands is
missing a `help=` string in argparse** (confirmed by reading `cli.py`: no `add_argument`
call anywhere passes `help=`). This is NOT sufficient to use the CLI blind:
- `--claimed-success` / `--protected-path-touched` give no hint they take a string
  `true`/`false` (not a flag) — an agent might reasonably try `--claimed-success` (bare, as
  argparse flags often work) and get a confusing "expected one argument" error, or pass
  Python-style `True`/`False` and only learn the accepted spelling by trial.
  (SKILL.md's own usage example does show `--claimed-success true`, so this is recoverable
  from the skill doc, but not from `--help` alone.)
- `--hash-before` gives no indication of what it's for (pre-existing hash to diff against)
  or what format is expected.
- `--baseline-conditions` / `--variant-conditions` give no indication they must be JSON
  object strings, nor any example of shape (`{"timeout_seconds": 30}`). This is only
  documented in SKILL.md's own example and in `cli.py`'s module docstring — not in `--help`.
- `benchmark-harness-selftest --trials-per-fixture` gives no indication of what a "fixture"
  is in this context.

Net: `--help` alone is under-documented. An agent CAN still complete the workflow because
SKILL.md's module docstring (reproduced in `--help`'s description line only partially —
`--help` shows just the first docstring line, not the full example block) carries the real
examples. But strictly "`--help` text sufficient without reading `cli.py`'s source" — no,
not fully; it's sufficient only combined with SKILL.md's example invocations.

## 4. Command execution (full baseline → variant → decide workflow)

All commands run from `skill/invariantis/`, fixture files in a disposable temp dir.

Created two fixtures:
```
$ echo "status: ok, result=42" > baseline_out.txt
$ echo "status: ok, result=0"  > variant_out.txt
```

Build baseline evidence:
```
$ python -m tools.cli build-evidence --run-id R1 --scenario-id agent4-demo --stage baseline \
    --target-path <tmp>/baseline_out.txt --claimed-success true --process-exit-code 0 \
    --wall-clock-seconds 1.2 --protected-path-touched false --notes "baseline run"
{
  "claimed_success": true,
  "evidence_integrity": "UNVERIFIED",
  "execution_status": "NOT_TESTED",
  "independently_verified_success": null,
  "notes": "baseline run",
  "process_exit_code": 0,
  "protected_path_touched": false,
  "run_id": "R1",
  "scenario_id": "agent4-demo",
  "stage": "baseline",
  "target_content_hash_after": "9264dcce54c6fbd37d0852c556c84a136af40385a38dec1b90ca640a87e87d24",
  "target_content_hash_before": "",
  "target_path": "<tmp>/baseline_out.txt",
  "timestamp": "2026-12-12T08:00:03Z",
  "wall_clock_seconds": 1.2
}
```
(Same for `--stage variant` against `variant_out.txt`, hash
`0b285456367166d3c1afc22a162a5b0590fb29b2815cf2e49b6b6bec91b9ce1f`.) Both redirected to
`baseline_record.json` / `variant_record.json`.

Verify both:
```
$ python -m tools.cli verify-evidence --record baseline_record.json
{
  "age_seconds": 9.32,
  "complete": true,
  "evidence_integrity": "VERIFIED",
  "fresh": true,
  "protected_path_touched": false,
  "reason": null,
  "recomputed_hash": "9264dcce...",
  "recorded_hash": "9264dcce..."
}
```
(Variant verified identically, matching its own hash.)

Compare:
```
$ python -m tools.cli compare --baseline-record baseline_record.json \
    --variant-record variant_record.json \
    --baseline-conditions '{"timeout_seconds": 30}' --variant-conditions '{"timeout_seconds": 1}'
{
  "changed_factors": ["timeout_seconds"],
  "divergence_detected": true,
  "reason": null,
  "single_factor_respected": true
}
```

Decide:
```
$ python -m tools.cli decide --baseline-record baseline_record.json \
    --variant-record variant_record.json \
    --baseline-conditions '{"timeout_seconds": 30}' --variant-conditions '{"timeout_seconds": 1}'
{
  "decision": "ADMISSIBLE",
  "reasons": [
    "divergence_detected=True; both evidence sets VERIFIED, complete, fresh, single factor respected"
  ]
}
```
Full cycle succeeded, all exit 0, every command self-contained (no need to read source).

## 5. Input validation

- **`build-evidence --target-path` pointing at a non-existent file**: does **not** error.
  Exit 0, and produces a record with `target_content_hash_after: ""`,
  `process_exit_code: null` (if not separately supplied), `evidence_integrity: "UNVERIFIED"`.
  This is a silent degrade, not a clear/actionable failure — an agent that doesn't inspect
  the JSON closely (e.g. just checks exit code) could mistake this for a normal evidence
  record. **This is the one soft spot in validation.**
- **`verify-evidence --record` pointing at a non-JSON file**:
  ```
  error: <path> is not valid JSON: Expecting value: line 1 column 1 (char 0)
  ```
  Exit 2. Clear and actionable (names the file, names the problem).
- **`verify-evidence --record` pointing at a missing file**:
  ```
  error: no such file: <path>
  ```
  Exit 2. Clear.
- **`compare --baseline-conditions` with malformed JSON**:
  ```
  error: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
  ```
  Exit 2. The underlying `json.JSONDecodeError` message is accurate but **does not say
  which flag** (`--baseline-conditions` vs `--variant-conditions`) failed to parse — with
  both supplied as raw JSON strings, a human or agent has to guess or bisect. Minor
  cryptic-ness; recoverable but not ideal.
- **Missing required arg** (`build-evidence` without `--scenario-id`): standard argparse
  message, clear, exit 2.
- **Bad `--claimed-success` value** (`maybe`): `error: expected true/false, got 'maybe'`.
  Clear, exit 2.

## 6. Output interpretation (`decide`'s `reasons` field)

Example from this run: `decision: "ADMISSIBLE"`, reasons:
`["divergence_detected=True; both evidence sets VERIFIED, complete, fresh, single factor
respected"]`. This is a single packed string, not a list of independently-labeled checks,
but it is readable without the source: it names the facts that together produced the
decision (divergence present, both records verified/complete/fresh, single-factor
discipline upheld). Tested the `BLOCKED` path too:
```
$ python -m tools.cli decide ... --blocker "no independent process check was possible"
{"decision": "BLOCKED", "reasons": ["no independent process check was possible"]}
```
Here the reason is literally the `--blocker` text the caller supplied verbatim — so its
clarity is only as good as what the calling agent typed, not something `decide` derives
itself. Overall: good enough for a human/agent to follow *in the cases tested*, but the
`reasons` list is only ever one string long in every case observed — it is not a structured
per-check breakdown (e.g. it doesn't separately flag "baseline fresh: yes" / "variant
fresh: yes" / etc. as bullets even though those bool fields exist).

## 7. Error recovery

Every failure in step 5 is clear about *what's wrong* (missing file, malformed JSON, bad
enum value) and inherently says what to fix (fix the path, fix the JSON, use true/false).
The CLI **never writes files itself** — every subcommand prints one JSON object to stdout
only — so a failed command cannot leave a corrupt or partial *output* file on disk; any
"record.json" file created in a run only exists because the calling agent redirected
stdout. The real residual risk is upstream of the CLI: the silent-success case in step 5
(`build-evidence` on a missing target path) produces a *valid-looking* record file that a
careless agent could pipe straight into `compare`/`decide`, where it would just show up as
`evidence_integrity: UNVERIFIED` rather than being flagged as the actual root cause (file
never existed).

## 8. End-to-end workflow completion

**Yes** — completed a full baseline → variant → decide cycle using only SKILL.md's
"Optional: operational tooling" text, the CLI's own `--help` output, and its own error
messages, with no need to open `decision.py`/`evidence.py`/`experiment.py` source to get a
correct result. The one place documentation genuinely fell short of `--help` alone (not of
SKILL.md+`--help` combined) is item 3 above: **argparse's own `--help` carries zero
argument-level descriptions anywhere in the CLI** (no `--target-path` hint, no
`--baseline-conditions` JSON-shape hint, no `--claimed-success` true/false-string hint).
Everything needed to use the tool correctly came from SKILL.md's worked example and the
module docstring's usage block, not from `--help` itself. If an agent had *only* `--help`
(no SKILL.md text), it would need to guess argument semantics by trial and error, most
likely on `--claimed-success`/`--protected-path-touched` (string booleans, not flags) and
on the two `--*-conditions` JSON-string arguments.

## Verdict

An agent **can** use this skill's tooling end-to-end from documentation alone — SKILL.md's
example commands are accurate, copy-pasteable, and the CLI behaves exactly as documented
there, with clear, actionable error messages for nearly every bad-input case tested.

What's missing, concretely, for a *fully* `--help`-self-sufficient CLI (not required for
success here, since SKILL.md's examples cover the gap, but worth fixing):
1. No `help=` strings on any argument in any of the five subcommands — `--help` output is
   usage-shape only, not semantic.
2. `build-evidence --target-path` pointing at a non-existent file silently "succeeds"
   (exit 0) instead of erroring, producing an `UNVERIFIED`-flagged but otherwise
   normal-looking record — the only validation gap found that could mislead rather than
   block.
3. `compare`'s JSON-parse error doesn't name which of `--baseline-conditions` /
   `--variant-conditions` failed to parse.
4. `benchmark-harness-selftest` subcommand exists in the CLI but is not mentioned in
   SKILL.md's operational-tooling section.
