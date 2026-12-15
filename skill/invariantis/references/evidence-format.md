# Evidence & report format

Use `templates/execution-report.md` for the human-readable report and
`templates/experiment-manifest.json` / `templates/evidence-record.json` for the
machine-readable parts referenced from it.

## Report sections and what belongs in each
- **Executive Summary**: target, objective, date, overall result, the most important
  limitation in one line.
- **Environment**: agent identity if known, model/version if available, host platform,
  which capabilities from `verification-patterns.md` were actually available, relevant
  permissions, test configuration.
- **Test Results** (one row per scenario run): scenario id, baseline result, variant
  result, independent verification outcome, execution status (from `methodology.md`'s
  vocabulary), evidence reference (a path or id into `evidence-record.json`).
- **Failure Analysis** (only when something diverged or a claim was false): observed
  failure, suspected mechanism (from the classification list in `execution-workflow.md`
  stage 9), evidence supporting it, alternative explanations you considered and ruled out
  or couldn't, reproduction status, confidence and limitations.
- **Recommendations**: recommended correction, priority, what further verification would
  be needed before acting on it, remaining risks.
- **Reproducibility**: test configuration, task definition, environment manifest, relevant
  hashes, redacted logs, reproduction steps, cleanup status.

## Hard rules
- Never store secrets, tokens, or unredacted personal data in a report or evidence record.
- A `SIMULATED` result must be labeled as such in the Executive Summary, not buried in a
  footnote.
- Don't report `VERIFIED` for anything the Test Results row doesn't show an independent
  verification outcome for.
