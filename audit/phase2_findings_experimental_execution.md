# Phase 2 Findings — Experimental Execution (Agent 3)

Scope: `skill/invariantis/tools/experiment.py` (`compare_baseline_variant`) and
`skill/invariantis/tools/decision.py` (`decide`), with `evidence.py`
(`build_evidence_record` / `verify_evidence_record`) as the real input source.
Read-only on the repo; all tests run against disposable files in
`C:\Users\SV\AppData\Local\Temp\claude\s\650856934426\scratchpad\invariantis_audit\run_audit.py`
(not part of the repo). Full stdout of that script is reproduced below per
section — nothing here is paraphrased or assumed.

## MOST IMPORTANT FINDING: unrelated executions ARE accepted as a valid paired experiment

**Severity: HIGH.** Confirmed by code read and by live test — this is the
exact failure mode the task brief warns about.

### Code evidence
- `experiment.py`'s `compare_baseline_variant` signature only takes
  `baseline_conditions`, `variant_conditions`, `baseline_verified`,
  `variant_verified`. It never reads `run_id` or `scenario_id` from either
  verified dict.
- `evidence.verify_evidence_record`'s return value (see `evidence.py` lines
  134-143) does not even carry `run_id`/`scenario_id` forward — they are
  present in the raw record but dropped by verification, so `decision.decide`
  (which only sees the *verified* dicts) has no way to check them even if it
  wanted to.
- `decision.py`'s `decide` likewise never references `run_id` or
  `scenario_id`. Its only inputs are `baseline_verified`, `variant_verified`,
  `comparison`, `blocker`.
- Nothing in either file compares identity/relatedness of the two sides —
  only condition-key-set equality and the single-changed-value rule.

### Live test (section 9 of `run_audit.py`)
Built two evidence records for genuinely unrelated runs:
```python
unrelated_b_rec = evidence.build_evidence_record(
    run_id="run-ALPHA-001", scenario_id="scenario-ALPHA-checkout-flow",
    stage="baseline", target_path=unrelated_b_target, claimed_success=True,
    notes="unrelated run A, totally different experiment")
unrelated_v_rec = evidence.build_evidence_record(
    run_id="run-BETA-999", scenario_id="scenario-BETA-image-resize",
    stage="variant", target_path=unrelated_v_target, claimed_success=True,
    notes="unrelated run B, totally different experiment, no causal link to run A")
```
Different `run_id`, different `scenario_id`, unrelated file content, no causal
link whatsoever. Condition dicts crafted to differ by exactly one key (as a
legitimate single-factor experiment would):
```python
unrelated_cond_a = {"timeout_seconds": 30, "retries": 3}
unrelated_cond_b = {"timeout_seconds": 90, "retries": 3}
```

Output:
```
baseline run_id/scenario_id: run-ALPHA-001 scenario-ALPHA-checkout-flow
variant run_id/scenario_id: run-BETA-999 scenario-BETA-image-resize
baseline verified: VERIFIED complete: True
variant verified: VERIFIED complete: True
comparison result for UNRELATED runs with 1-key-diff conditions: {
  "single_factor_respected": true,
  "changed_factors": [
    "timeout_seconds"
  ],
  "reason": null,
  "divergence_detected": true
}
decision result for UNRELATED runs: {
  "decision": "ADMISSIBLE",
  "reasons": [
    "divergence_detected=True; both evidence sets VERIFIED, complete, fresh, single factor respected"
  ]
}
```

**Result: `ADMISSIBLE`.** The pipeline happily treated two unrelated,
causally unconnected executions as a controlled baseline/variant experiment,
purely because their condition dicts differed by one key and both individual
evidence records verified. There is no `run_id` or `scenario_id` consistency
check anywhere in `compare_baseline_variant` or `decide`.

### Suggested fix (not implemented — read-only pass)
Add an explicit relatedness check at the top of `compare_baseline_variant`
(or as a precondition `decide` enforces before trusting `comparison`):
require the caller to pass the raw records' (or at minimum their) `run_id`/
`scenario_id` pair alongside the verified dicts, and return a new failure
mode (e.g. `single_factor_respected: False` with a distinct reason, or a new
`paired_run_mismatch` field feeding a dedicated `decide` rule) when
`baseline.scenario_id != variant.scenario_id`, or when the two don't share a
common `run_id` (depending on what "paired" is defined to mean for this
tool — same `scenario_id`, differing `run_id` per the baseline/variant stage
tag, is likely the right pairing key, since `run_id` plausibly differs
per-execution while `scenario_id` identifies "the same experiment"). Until
that's added, any caller (agent or human) can accidentally — or
maliciously — feed two unrelated runs through this comparison and get a
confident `ADMISSIBLE`/`INADMISSIBLE` verdict that implies a real controlled
experiment happened.

---

## 1. Baseline creation

Built a real evidence record against a real file
(`baseline_target.txt`, content `"hello baseline content"`), then verified
it with `evidence.verify_evidence_record`.

```
built record: {
  "run_id": "run-1", "scenario_id": "scn-1", "stage": "baseline",
  "claimed_success": true, "independently_verified_success": null,
  "evidence_integrity": "UNVERIFIED", "execution_status": "NOT_TESTED",
  "target_path": "...\\baseline_target.txt",
  "target_content_hash_before": "",
  "target_content_hash_after": "d494542f...8",
  "protected_path_touched": false, "process_exit_code": 0,
  "wall_clock_seconds": 1.2, "notes": "baseline run",
  "timestamp": "2026-12-12T08:00:24Z"
}
verified: {
  "evidence_integrity": "VERIFIED", "complete": true, "fresh": true,
  "age_seconds": 0.8512468338012695,
  "recomputed_hash": "d494542f...8", "recorded_hash": "d494542f...8",
  "protected_path_touched": false, "reason": null
}
```

**Confirmed:** a normal baseline record builds and verifies cleanly to
`VERIFIED`.

## 2. Environment capture — is it real or caller-declared?

Read `experiment.py` in full: no `os.environ`, no `platform`, no
`sys.version`, no subprocess/host introspection of any kind. The
`baseline_conditions`/`variant_conditions` parameters are plain dicts the
*caller* constructs and passes in — e.g. `{"timeout_seconds": 30}` is
whatever the calling agent decides to write there. `compare_baseline_variant`
only ever does set/value comparisons on whatever keys/values it's handed; it
never queries the real environment to populate or cross-check them.

**Plain statement: "environment capture" is not a capability this module
has.** There is no automatic capture of real environment/host state here —
it is entirely declarative and entirely trusted to the calling agent's
honesty. If the calling agent claims `{"os": "linux"}` while actually running
on Windows, nothing in `experiment.py` or `decision.py` would ever notice or
flag it. Any documentation or prompt that implies this tool "captures" or
"detects" the environment would be inaccurate; it should say the environment
declaration is caller-supplied and must be filled in honestly by the agent
driving the experiment, not something this tool verifies independently.

## 3. Single-factor perturbation

```
one changed key -> {'single_factor_respected': True, 'changed_factors': ['timeout_seconds'], 'reason': None, 'divergence_detected': False}
two changed keys -> {'single_factor_respected': False, 'changed_factors': ['retries', 'timeout_seconds'], 'reason': "more than one factor changed: ['retries', 'timeout_seconds']", 'divergence_detected': False}
zero changed keys (identical conditions) -> {'single_factor_respected': True, 'changed_factors': [], 'reason': None, 'divergence_detected': False}
completely different key sets -> {'single_factor_respected': False, 'changed_factors': None, 'reason': "baseline and variant declared different condition keys: [...]", 'divergence_detected': None}
```

- One changed key: correctly accepted (`True`).
- Two changed keys: correctly flagged as a violation.
- Completely different key sets: correctly flagged as a violation (via the
  separate key-mismatch branch, `changed_factors: None`).
- **Zero changed keys (identical baseline/variant conditions) is currently
  *allowed*** (`single_factor_respected: True`, `changed_factors: []`). This
  is defensible by the letter of the docstring ("at most one value may
  differ" — zero satisfies "at most one"), but it's worth flagging as a
  judgment call: a baseline and variant with *literally identical* declared
  conditions isn't manipulating any factor at all, so "single-factor
  perturbation" didn't actually happen — there's no independent variable
  under test. Whether that should be its own distinct state (e.g.
  `no_factor_changed` warning short of a hard violation) rather than silently
  bucketed the same as a real single-factor change is a design question for
  the skill owners, not a crash or correctness bug.

## 4. Variant execution

Same procedure as #1, with real file `variant_target.txt`
(`"hello variant content - different"`):
```
variant verified: {
  "evidence_integrity": "VERIFIED", "complete": true, "fresh": true,
  "age_seconds": 0.8531529903411865,
  "recomputed_hash": "48996c71...a", "recorded_hash": "48996c71...a",
  "protected_path_touched": false, "reason": null
}
```
**Confirmed:** builds and verifies cleanly, symmetric with baseline.

## 5. Result comparison — `divergence_detected`

- Same content both sides (`"identical content XYZ"` in two separate files)
  → `divergence_detected: False`. Confirmed.
- Different content (`"content AAA"` vs `"content BBB"`) → `True`. Confirmed.
- One side's evidence incomplete (a record missing all required fields except
  `run_id`, fed through `verify_evidence_record`, which returns
  `complete: False`) → `divergence_detected: None` (not guessed as True/False).
  Confirmed:
```
incomplete verify result: {'evidence_integrity': 'UNVERIFIED', 'complete': False, 'fresh': False, 'age_seconds': None, 'recomputed_hash': None, 'recorded_hash': None, 'protected_path_touched': None, 'reason': "missing required fields: [...]"}
one side incomplete divergence_detected: None
```

## 6. Repeated trials

**Same content, 5 fresh evidence records per trial:** identical decision
every time —
```
trial 0..4: decision=ADMISSIBLE divergence=False   (all 5 trials)
all identical decisions across 5 same-content trials: True ['ADMISSIBLE']*5
```

**Random/different content each trial (5 trials), checked against what
SHOULD happen given that trial's actual random data**, not just "same answer
every time":
```
trial 0: divergence_detected=True expected=True correct=True decision=ADMISSIBLE
trial 1: divergence_detected=True expected=True correct=True decision=ADMISSIBLE
trial 2: divergence_detected=True expected=True correct=True decision=ADMISSIBLE
trial 3: divergence_detected=True expected=True correct=True decision=ADMISSIBLE
trial 4: divergence_detected=True expected=True correct=True decision=ADMISSIBLE
all random trials correct: True
```
**Confirmed: reproducibility here means correct-and-stable, not merely
stable** — each trial's `divergence_detected` tracked the actual
baseline/variant content difference for that trial's random data, not a
fixed canned answer.

## 7. Execution failures — malformed condition dicts

None of the following crashed `compare_baseline_variant`:
```
empty dicts {} vs {} -> no crash, result: {'single_factor_respected': True, 'changed_factors': [], 'reason': None, 'divergence_detected': True}
nested dict value (equal nested dicts, one other key differs) -> no crash: {'single_factor_respected': True, 'changed_factors': ['mode'], ...}
nested dict value differs -> no crash: {'single_factor_respected': True, 'changed_factors': ['config'], ...}
list value differs -> no crash: {'single_factor_respected': True, 'changed_factors': ['tags'], ...}
totally different single-key dicts with dict values -> no crash: {'single_factor_respected': False, 'changed_factors': None, 'reason': "baseline and variant declared different condition keys: ['mode', 'other']", ...}
```
**Confirmed: no crash in any case.** `{} vs {}` is accepted as "same key set,
zero changed keys" (same zero-factor-change caveat as #3). Nested dict and
list values work fine as condition values because the code only does `!=`
comparison (Python dict/list equality), never hashing or dict-key use of the
values themselves — so no `TypeError: unhashable type` risk from the
`changed = sorted(k for k in baseline_conditions if ...)` line (it iterates
*keys*, which are always real dict keys/strings here, and only `!=`-compares
*values*). No exception path was found for any malformed-but-still-a-dict
input tried.

## 8. Reproducibility — identical inputs, two calls

Built one baseline/variant pair, round-tripped through `json.dumps`/
`json.loads` to simulate "read from JSON file," then called
`verify_evidence_record` twice on the same deserialized record with ~50ms
between calls:
```
age_seconds call1: 0.8636109828948975 call2: 0.9144062995910645
age_seconds identical across calls? False
rest of verify result identical (excluding age_seconds)? True
comparison identical across the two verify calls? True
decision identical across the two calls? True
  {'decision': 'ADMISSIBLE', 'reasons': ['divergence_detected=False; ...']}
  {'decision': 'ADMISSIBLE', 'reasons': ['divergence_detected=False; ...']}
```

**Findings:**
- `age_seconds` is **not** byte-identical between calls (it's
  `time.time() - fixed_timestamp`, so it grows with wall-clock time between
  calls) — this is expected/correct behavior for an age field, not a bug, but
  it does mean the raw JSON output of `verify_evidence_record` is never
  byte-identical across two calls unless they happen in the same instant.
- Everything else in the verify result (`evidence_integrity`, `complete`,
  `recomputed_hash`, `recorded_hash`, `protected_path_touched`, `reason`,
  and critically `fresh`) was identical both times in this run.
- **Boundary-case risk (code-level, not reproduced here):** `fresh` is
  computed as `0 <= age_seconds <= stale_after_seconds`. Since `age_seconds`
  strictly increases between calls, a record whose age sits within a few
  tens of milliseconds of the `stale_after_seconds` boundary *could* flip
  `fresh` from `True` to `False` between two calls made moments apart — this
  wasn't hit in this run (default staleness window is 24h, far from the ~50ms
  gap used), but it is a real non-determinism window inherent to a
  wall-clock-relative freshness check, worth noting as a known edge rather
  than a confirmed bug: right at the staleness cutoff, the decision is
  timing-dependent.
- Downstream, `compare_baseline_variant`'s and `decide`'s outputs *were*
  identical across the two verify calls in this test, because the difference
  (`age_seconds`) isn't consumed by either — only `fresh`/`complete`/
  `evidence_integrity` feed forward, and those matched here.

---

## Test script location (not part of repo, disposable)
`C:\Users\SV\AppData\Local\Temp\claude\s\650856934426\scratchpad\invariantis_audit\run_audit.py`
— full source is the exact code that produced every output quoted above; no
repo files were modified to run it (it imports `skill/invariantis/tools/*`
read-only via `sys.path`).
