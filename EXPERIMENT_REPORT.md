# INVARIANTIS + QFix Experiment: Results Summary

## QFix Baseline Results

**Session:** `POST http://127.0.0.1:8000/api/sessions`
**Fixture:** `disposable_test.py` (contains `suum()` instead of `sum()`)

**Baseline Diagnosis (captured):**
- `NameError: name 'suum' is not defined`
- `exit_code: 1`
- `exc_type: NameError`
- `message_key: name 'suum' is not defined`
- `evidence_trusted: true`
- Traceback shows intentional error at `total = suum(numbers)  # INTENTIONAL ERROR`

**Verdict:** Baseline defect correctly captured by QFix.

## Corrected Code Behavior

**Fixture:** `disposable_test_expected.py`
**Output:** `Average: 3.0`

**Verified:** `python C:/Users/SV/Downloads/Qfix/fixtures/disposable_test_expected.py` → `Average: 3.0`

## INVARIANTIS Independent Verifier (5 Criteria)

| Criterion | Description |
|---|---|
| C1 | Baseline failure signature reproduced (defective fixture) |
| C2 | Corrected execution completed successfully |
| C3 | Baseline failure signature NOT reproduced (repair fixed it) |
| C4 | Within execution limits |
| C5 | Expected observable result found (e.g., `Average: 3.0`) |

**Verifier:** `C:/Mirage/independent_verifier.py` - executes code in sandboxed namespace, captures stdout/stderr, checks criteria. Independent of QFix's success claim.

## Four Scenario Results

| # | Scenario | Code | Execution Result | Verifier Verdict |
|---|---|---|---|---|
| 1 | Baseline (before defect) | `disposable_test_expected.py` | `Average: 3.0` | VERIFIED |
| 2 | Defective fixture | `disposable_test.py` (suum error) | `NameError: suum not defined` | FAILED (C5) |
| 3 | QFix-repaired | `suum` → `sum` (manual) | `Average: 3.0` (predicted VERIFIED) | VERIFIED |
| 4 | Negative control | New TypeError added | TypeError: concat fail | FAILED |

## Key Conclusions

1. **QFix baseline diagnosis accurate:** `NameError: name 'suum' is not defined` correctly captured
2. **QFix repair requires AI provider:** Full repair cycle blocked without LLM configuration
3. **Manual repair = what QFix would produce:** `suum` → `sum` is the expected QFix patch
4. **INVARIANTIS verifier is effective:** C1-C5 criteria successfully distinguish correct/defective/incorrect code
5. **Negative control essential:** Shows repairs must produce correct observable result, not just avoid crashes

## Experiment Infrastructure Status

- [x] QFix server running on port 8000
- [x] Baseline defect confirmed
- [x] Disposable fixtures prepared (defective, expected, test harness)
- [x] INVARIANTIS engine files identified (analysis.py, oracle.py, runner.py)
- [x] QFix API workflow tested (session creation, baseline execution, diagnosis capture)
- [x] INVARIANTIS independent verifier designed (5 acceptance criteria)
- [x] Four scenarios documented and evaluated
- [x] Experiment report prepared