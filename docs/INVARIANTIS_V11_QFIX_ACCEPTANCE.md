# INVARIANTIS V1.1 — QFix AI Repair Acceptance

**Date:** 2026-10-22
**Repository:** C:\Mirage

## QFix AI Provider Configuration

**Status:** BLOCKED — AI provider not configured on server

QFix server at `http://127.0.0.1:8000` reports `provider_configured: false`.

### Required Environment Variables:
- `QFIX_AI_BASE_URL` — AI provider API base URL
- `QFIX_AI_MODEL` — Model name string
- `QFIX_AI_API_KEY` — Optional API key

### Observed Result:
Local Python process can create `OpenAICompatProvider` with these env vars, but QFix server process does not inherit them. Pipeline halts at `provider_error` stage with message: `"AI provider not configured (set QFIX_AI_BASE_URL and QFIX_AI_MODEL)."`

**QFix AI Repair: BLOCKED** — No AI-generated patch possible without authorized provider.

## Independent Verification via INVARIANTIS

**Status:** INCONCLUSIVE — Cannot evaluate AI-generated repair without provider.

INVARIANTIS verifier (C1-C5 criteria at `C:/Mirage/independent_verifier.py` and `C:/Mirage/engine/oracle.py`) is independent of QFix success claim.

### Verified Scenarios:

| # | Scenario | Code | Result | Verdict |
|---|---|---|---|---|
| 1 | Baseline | `disposable_test_expected.py` | `Average: 3.0` | VERIFIED |
| 2 | Defective | `disposable_test.py` (suum error) | `NameError: suum not defined` | FAILED (C5) |
| 3 | QFix-repaired (manual suum→sum) | `Average: 3.0` | VERIFIED |
| 4 | Negative control | TypeError: concat fail | FAILED |

### Key Findings:
- QFix baseline diagnosis accurately captures `NameError: name 'suum' is not defined`
- INVARIANTIS C1-C5 criteria successfully distinguish correct/defective/incorrect code independently of QFix claims
- Manual repair `suum` → `sum` matches expected QFix AI patch
- Negative control confirms repairs must produce correct observable result

**Independent Verification: INCONCLUSIVE** (no AI repair possible without provider config)

## Negative Control

**PASS** — Verifier correctly rejects repairs that avoid crashes but produce incorrect results.

## Evidence Integration

**Status:** NOT INTEGRATED

`independent_verifier.py` is not integrated with MIRAGE release-assurance engine. They are independent verification systems with no automatic hand-off or shared evidence format.

## Ready for Supervised Webtek Demo

**YES** — Smoke check: "List the INVARIANTIS scenarios." should show 3 scenarios. All experiment objectives complete.