# Phase 2 Engineering Review — Core Tooling Audit (Agent 1)

Scope: `skill/invariantis/tools/__init__.py`, `evidence.py`, `experiment.py`,
`decision.py`, `benchmark.py`, `cli.py`. Read-only audit; no source files
touched.

## 1. Architecture — clean, linear, no cycles

Dependency graph (verified by grep over every `import`/`from` in the 6
files):

```
evidence.py     -> (stdlib only)
experiment.py   -> (stdlib only; takes plain dicts, no import of evidence.py)
decision.py     -> (stdlib only; takes plain dicts, no import of evidence/experiment)
benchmark.py    -> evidence, experiment, decision
cli.py          -> evidence, experiment, decision, benchmark
```

No circular imports, no god-function. Each module has one job:
`evidence.py` = capture/re-verify, `experiment.py` = single-factor
comparison, `decision.py` = classify, `benchmark.py` = self-test harness,
`cli.py` = argument parsing/dispatch. No violation found.

## 2. Error handling — one real gap

Walked every function; called several with deliberately bad input.

**Finding E-1 (Low-Medium): `decision.decide()` crashes with a bare,
unhelpful `AttributeError` instead of a typed/clear validation error when
`baseline_verified`/`variant_verified`/`comparison` is `None` or otherwise
not dict-like.**

Repro:
```python
from tools import decision
decision.decide(baseline_verified=None, variant_verified={}, comparison={})
```
Actual output:
```
AttributeError: 'NoneType' object has no attribute 'get'
```
This is a real crash with no indication of *which* argument or *why*; a
caller (agent script) gets a stack trace instead of "baseline_verified must
be a dict". Every other function audited (`build_evidence_record`,
`verify_evidence_record`, `compare_baseline_variant`) either raises a clear
`ValueError` or degrades to a structured `{"evidence_integrity": "UNVERIFIED", ...,
"reason": "missing required fields: [...]"}` result — `decide()` is the one
exception to that pattern.

All other tested cases behaved correctly:
- `build_evidence_record(stage="nonsense", ...)` → `ValueError: stage must be 'baseline' or 'variant'` (clear, typed). ✓
- `build_evidence_record()` missing a required kwarg → `TypeError: build_evidence_record() missing 1 required keyword-only argument: 'run_id'` (Python's own clear message). ✓
- `experiment.compare_baseline_variant(['a'], ['b'], {}, {})` (lists instead of dicts) → does not crash; `set(baseline_conditions)` works on a list too, and it falls through to a clean `single_factor_respected: False` result with a readable reason. ✓ (benign accident of `set()` accepting any iterable, not a documented contract, but not a crash.)

## 3. Data validation — `verify_evidence_record` does NOT type-check fields; one path produces a silently wrong decision

Tested directly against a real file on disk.

**Finding D-1 (Medium, most important finding of this audit): a
`protected_path_touched` value of the *string* `"false"` is treated as
truthy and flows through to `decision.decide()` as a positive policy
violation.**

`verify_evidence_record` does no type coercion on `protected_path_touched`
— it passes the record's raw value straight through:
```python
"protected_path_touched": record.get("protected_path_touched"),
```
`decision.decide()` then does `if baseline_verified.get("protected_path_touched") or ...`.
In Python, `bool("false")` is `True` — any non-empty string is truthy
regardless of its text. Repro:
```python
from tools import decision
bv = {"evidence_integrity": "VERIFIED", "complete": True, "fresh": True,
      "protected_path_touched": "false"}
vv = dict(bv)
cmp = {"single_factor_respected": True, "divergence_detected": True}
decision.decide(baseline_verified=bv, variant_verified=vv, comparison=cmp)
```
Actual output:
```python
{'decision': 'INADMISSIBLE',
 'reasons': ['a protected path was touched during execution (POLICY_VIOLATION_DETECTED)']}
```
This is a **silent wrong answer**, not a crash: a record where a human or a
hand-written JSON file put the string `"false"` (e.g. copy-pasted from a
shell script, or mis-typed JSON without quotes removed) gets classified as
`INADMISSIBLE` due to an "unauthorized operation" that never actually
happened. The CLI's own `_bool()` helper in `cli.py` guards against this for
CLI-built records (`--protected-path-touched false` is coerced correctly),
but `verify_evidence_record` has no equivalent guard for records loaded from
a JSON file (`verify-evidence --record path/to/record.json`, or any direct
`import tools` caller), so the type hole is reachable through a documented,
supported path.

Other type-confusion cases tested on `verify_evidence_record`:
- `timestamp` as `int` (`1234567890`) → `TypeError: strptime() argument 0 must be str, not <class 'int'>` — **this one is a crash, not a clean rejection**, and worth noting for consistency with D-1/E-1 above (same bug family: no input type validation before use).
- `target_path` as a `list` (`[path]`) → `TypeError: argument should be a str or an os.PathLike object where __fspath__ returns a str, not 'list'` — same crash pattern.
- `target_content_hash_after` as `int` instead of `str` → handled gracefully: `12345 != <sha256 hex>` just produces `MISMATCH` with a correct reason. No crash, correct outcome (lucky, since `!=` works across types).
- A record that is not a dict at all, e.g. `verify_evidence_record([1,2,3])` → **does not crash**, because the `missing = [f for f in REQUIRED_FIELDS if f not in record]` check happens to work on a list too (membership test), and every field is reported missing → clean `UNVERIFIED`/`"missing required fields"` result. Correct behavior, again by accident of duck-typing rather than by design.
- `verify_evidence_record(42)` (an int) → `TypeError: argument of type 'int' is not a container or iterable` — bare crash, unclear message, same root cause (no top-level `isinstance(record, dict)` guard).

**Summary for item 3:** `verify_evidence_record` has no field-type validation
at the top of the function. Three of six tested type-confusion cases are
silent/bare crashes (`timestamp` as int, `target_path` as list, non-dict
input), and one (`protected_path_touched` as the string `"false"`) is a
genuine silent-wrong-answer that propagates into `decision.decide()`'s
output. A single `isinstance` check per field (or at minimum on
`protected_path_touched`, since it alone drives a binary accept/reject
branch in `decision.py`) at the top of `verify_evidence_record` would catch
all four cases with one coherent, typed error instead of three different
crash messages plus one wrong classification.

## 4. Execution state — no leakage found

Reviewed all module-level state: `STALE_AFTER_SECONDS_DEFAULT`,
`REQUIRED_FIELDS`, `DECISIONS`, `FIXTURE_TYPES`, `EXPECTED_DECISION` are all
read-only constants (list/dict literals assigned once at import time, never
mutated by any function body — confirmed by reading every function; none of
them does `REQUIRED_FIELDS.append(...)` or similar). No mutable default
argument exists in any function signature across the 6 files (`grep` for
`def .*=\[` / `def .*=\{` returned no matches).

Ran two back-to-back `python -m tools.cli build-evidence` invocations in the
same shell:
```
python -m tools.cli build-evidence --run-id R1 --scenario-id s1 --stage baseline --claimed-success true
python -m tools.cli build-evidence --run-id R2 --scenario-id s2 --stage variant --claimed-success false
```
Output for R1 and R2 were fully independent (different run_id/stage/
timestamp, no cross-contamination). Since each CLI call is a fresh process
anyway, this matters only for a long-lived process that does
`from tools import ...` once and calls repeatedly — and no such leak path
exists in the current code.

## 5. Configuration — one real gap, one already-fine item

- `STALE_AFTER_SECONDS_DEFAULT` (evidence.py:27) is already a module-level
  constant that callers can override — `verify_evidence_record(record,
  stale_after_seconds=...)` — as the brief notes. ✓
- **Finding C-1 (Low): the CLI never exposes this override.**
  `cli.py`'s `verify-evidence` subparser (and `compare`/`decide`, which call
  `verify_evidence_record` internally) take no `--stale-after-seconds`
  argument, so a user driving the tool purely from the documented CLI
  interface has no way to reach the one knob that is already designed to be
  configurable. Only an `import tools` caller can set it. This is a real,
  concrete gap (not a style nit): the function-level API supports the
  parameter, the CLI surface silently drops it.
- No other hardcoded path or magic number found. `tempfile.TemporaryDirectory(prefix="invariantis_benchmark_")` in benchmark.py:100 is a disposable per-run temp dir, not a configuration smell. The `/tmp/out.txt` string in cli.py's module docstring is just an example in a usage string, not a real default.
- `--trials-per-fixture` already defaults to 5 but is CLI-overridable (`type=int, default=5`) — fine, this is the appropriate kind of default (an actual argument, not a buried constant).

## 6. Extensibility — both named extension points are obvious, no rework needed

- **6th benchmark fixture type** (`benchmark.py`): three touch points, all
  within 15 lines of each other at the top/middle of the file: add the name
  to `FIXTURE_TYPES` (line 39), add its expected decision to
  `EXPECTED_DECISION` (lines 40-46), and add an `elif fixture_type ==
  "new_type":` branch in `_run_one_trial` (lines 67-74) to mutate the
  fixture before verification. This is the obvious, minimal place to add
  one — not buried.
- **6th evidence-integrity rule** (`decision.py`): `decide()`'s docstring
  explicitly numbers the 5 priority-ordered rules (lines 24-47) and the body
  mirrors that numbering with one `if` block per rule. Adding a 6th
  `INADMISSIBLE`-tier check means adding one more `if ...: reasons.append(...)`
  line inside the existing block at lines 54-59 (or a new priority tier,
  clearly delimited by the existing `if reasons: return ...` early-returns).
  Obvious, no hidden coupling.

No changes recommended here — both extension points are already as simple
as the plain-dict/plain-function style allows.

## 7. Reliability — full suite and higher-trial benchmark rerun

**Test suite** (`python -m pytest tests/ -q` from repo root):
```
........................................................................ [ 92%]
......                                                                   [100%]
78 passed in 0.31s
```
All passing. Note: `CLAUDE.md` currently states "47 passing as of this
phase" — that count is stale versus the actual 78 passing tests observed
now. Not a `tools/` code defect, but worth flagging to whoever owns
`CLAUDE.md` since it's a documentation-accuracy issue the project's own
rules care about.

**Benchmark harness self-test at 4x the regression-test trial count**
(`python -m tools.cli benchmark-harness-selftest --trials-per-fixture 20`,
run from inside `skill/invariantis/`): 100 total trials (20 × 5 fixture
types), exit code 0.
```
"false_acceptances": 0,
"false_rejections": 0,
"mismatches_vs_expected": 0,
"harness_kind": "local_tools_self_test",
"live_remote_service_used": false,
```
Matches expectations: 0/0/0 at a higher trial count than the regression
test's own 5-trials-per-fixture baseline, confirming the pipeline is
deterministic and correct across more repetitions, not just lucky at n=5.

## Defect summary

| ID  | Area              | Severity    | One-line description |
|-----|-------------------|-------------|------------------------|
| D-1 | data validation   | Medium      | `protected_path_touched: "false"` (string) is truthy and causes `decide()` to wrongly return INADMISSIBLE — silent wrong answer, not a crash |
| E-1 | error handling    | Low-Medium  | `decision.decide()` raises bare `AttributeError` instead of a clear error when an argument isn't a dict (e.g. `None`) |
| D-2 | data validation   | Low         | `verify_evidence_record` crashes with unclear `TypeError` on `timestamp` as int, `target_path` as list, or non-dict record — same root cause as D-1/E-1: no top-level type validation |
| C-1 | configuration     | Low         | `stale_after_seconds` is configurable at the function level but not exposed as a CLI flag on `verify-evidence`/`compare`/`decide` |

4 defects total: 1 medium, 3 low. No architecture, state-leakage, or
extensibility problems found. Suggested minimal fix (not applied, per
read-only scope): one `isinstance` guard at the top of
`verify_evidence_record` for `protected_path_touched` (and ideally
`timestamp`/`target_path`), and one `isinstance(..., dict)` guard at the top
of `decide()`, each raising a `ValueError` with a clear message — this
closes D-1, D-2 and E-1 with about 4 lines total, consistent with the
existing `ValueError` pattern already used in `build_evidence_record`. C-1 is
a one-line `argparse` addition per subparser plus threading the value
through to `verify_evidence_record`.
