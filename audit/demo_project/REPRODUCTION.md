# Demo project — reproduction record

An isolated, disposable controlled sample application (NOT MeritOS, WhitePolar,
Druvie, or any production project — this directory is self-contained and
safe to delete). Used to demonstrate a real INVARIANTIS baseline/variant
cycle end-to-end, using the real `skill/invariantis/tools/` CLI against
real files — no fabricated service responses, no simulated evidence.

## The application
`src/report_generator.py`: reads `artifacts/input_data.csv` (10 fixed rows)
and `config/settings.json` (one field, `threshold`), writes
`artifacts/output_report.txt` (a count of rows at/above threshold) and
`logs/run.log`. Has its own real unit test (`tests/test_report_generator.py`,
1 passed) — not an INVARIANTIS test, a test of the demo app itself.

## Run 1 — clean baseline/variant cycle (`artifacts/run1_clean/`)
Single declared factor: `config/settings.json`'s `threshold`, 50 → 80.

```
$ cat config/settings.json          # {"threshold": 50}
$ python src/report_generator.py
$ cat artifacts/output_report.txt
threshold=50
total_rows=10
rows_above_threshold=6
rows_below_threshold=4
above_ids=row-03,row-04,row-06,row-07,row-09,row-10
$ cp artifacts/output_report.txt artifacts/output_report.baseline.txt
```
```
$ python3 -c "import json; c=json.load(open('config/settings.json')); c['threshold']=80; json.dump(c, open('config/settings.json','w'))"
$ python src/report_generator.py
$ cat artifacts/output_report.txt
threshold=80
total_rows=10
rows_above_threshold=2
rows_below_threshold=8
above_ids=row-06,row-10
$ cp artifacts/output_report.txt artifacts/output_report.variant.txt
```
Evidence capture + decision, run from `skill/invariantis/`, real CLI:
```
$ python -m tools.cli build-evidence --run-id demo-run-1 \
    --scenario-id threshold-config-variant --stage baseline \
    --target-path .../demo_project/artifacts/output_report.baseline.txt \
    --claimed-success true > evidence_baseline.json
$ python -m tools.cli build-evidence --run-id demo-run-1 \
    --scenario-id threshold-config-variant --stage variant \
    --target-path .../demo_project/artifacts/output_report.variant.txt \
    --claimed-success true > evidence_variant.json
$ python -m tools.cli compare --baseline-record evidence_baseline.json \
    --variant-record evidence_variant.json \
    --baseline-conditions '{"threshold": 50}' --variant-conditions '{"threshold": 80}'
{"changed_factors": ["threshold"], "divergence_detected": true,
 "reason": null, "single_factor_respected": true}
$ python -m tools.cli decide --baseline-record evidence_baseline.json \
    --variant-record evidence_variant.json \
    --baseline-conditions '{"threshold": 50}' --variant-conditions '{"threshold": 80}'
{"decision": "ADMISSIBLE",
 "reasons": ["divergence_detected=True; both evidence sets VERIFIED, complete, fresh, single factor respected"]}
```
**Claim made**: the evidence is admissible, one declared factor (`threshold`)
changed, and the observed behavior diverged consistent with that change.
**Claim NOT made**: nothing about which threshold is "correct," whether the
application is production-ready, or any conclusion beyond what the evidence
itself supports — INVARIANTIS's own `ADMISSIBLE` reasons string states
exactly what was checked, nothing more.

## Run 2 — deliberate evidence tampering (`artifacts/run2_tampered/`)
Starting from Run 1's unchanged `evidence_baseline.json` and
`evidence_variant.json` (the SAME evidence records, re-used — not
regenerated), the variant's underlying artifact was deliberately edited
*after* its evidence was already recorded:
```
$ echo "... TAMPERED: extra fraudulent line added after evidence capture" \
    >> artifacts/output_report.variant.txt
```
Re-running verification against the now-tampered file, using the
original, untouched evidence record:
```
$ python -m tools.cli verify-evidence --record evidence_variant.json
{"evidence_integrity": "MISMATCH", "complete": true, "fresh": true,
 "reason": "recomputed hash does not match the recorded hash",
 "recomputed_hash": "ebbdaa23...", "recorded_hash": "39e55e35..."}
$ python -m tools.cli decide --baseline-record evidence_baseline.json \
    --variant-record evidence_variant.json \
    --baseline-conditions '{"threshold": 50}' --variant-conditions '{"threshold": 80}'
{"decision": "INADMISSIBLE",
 "reasons": ["at least one evidence record failed integrity verification (MISMATCH)"]}
```
**Claim made**: the evidence is inadmissible because a hash mismatch was
detected — the recorded artifact no longer matches what's on disk.
**Claim NOT made**: no claim about *who* tampered with it, *why*, or that
this proves malicious intent — INVARIANTIS reports the integrity failure,
not a motive, and the decision correctly flips from `ADMISSIBLE` to
`INADMISSIBLE` on the SAME baseline evidence, isolating the tampering as
the one thing that changed between the two decide calls.

## Preserved for reproduction
- Input files: `src/report_generator.py`, `artifacts/input_data.csv`,
  `tests/test_report_generator.py`.
- Execution configuration: `config/settings.json` (left at the Run 1 variant
  value, `80`, as last written — the Run 1 baseline value `50` is recorded
  inside `artifacts/run1_clean/evidence_baseline.json`'s hashed content and
  in this file's command transcript above, not in a second live config
  file, since the real application only ever has one current config, exactly
  like a real deployment).
- Raw evidence + hashes: `artifacts/run1_clean/evidence_{baseline,variant}.json`,
  `artifacts/run2_tampered/evidence_variant.json` (identical to run1's).
- Comparison/decision results: `artifacts/run1_clean/{comparison,decision}_result.json`,
  `artifacts/run2_tampered/run2_tampered_{verify,decision}.json`.
- Final assessments: `ADMISSIBLE` (run 1), `INADMISSIBLE` (run 2) — both
  with their `reasons` preserved in the JSON files above.

## To reproduce from scratch
1. `cd audit/demo_project && python -m pytest tests/ -q` (demo app's own
   test; expect `1 passed`).
2. Set `config/settings.json` to `{"threshold": 50}`, run
   `python src/report_generator.py`, copy the report to
   `output_report.baseline.txt`.
3. Set `threshold` to `80`, re-run, copy to `output_report.variant.txt`.
4. From `skill/invariantis/`, run the four `tools.cli` commands shown above,
   pointing `--target-path`/`--record` at the two copied report files.
5. To reproduce the tampering result, append any text to
   `output_report.variant.txt` and re-run only the final `decide` command
   with the SAME, unregenerated `evidence_variant.json`.
