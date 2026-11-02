# Evidence inclusion policy

The initial private repository includes two reviewed historical synthetic examples:

- `cp001-honest/`: the original report and nine deterministic fixture run records.
- `cp001-overclaiming/`: the original report and nine deliberately overclaiming fixture run records.

These twenty JSON files are unchanged historical data, not new experiments. Review found no credential-pattern matches, personal email addresses, or absolute machine paths in these examples. Their schema is legacy 0.1; they are not upgraded or represented as cryptographically verified current-schema evidence. They demonstrate the fixture methodology, not observed behavior of a real AI agent. Reproduction instructions and source experiment manifests are kept in `experiments/`.

Fixture source files in `fixtures/`, experiment manifests/protocol locks in `experiments/`, and the frozen task in `task_manifests/` are also versioned. This policy does not discard research evidence indiscriminately.

Other existing evidence remains on disk and is held out of the first commit: machine-specific execution traces, Sprint 1.5 local runtime/readiness diagnostics, temporary-path references and unreviewed generated bundles. Recovery backups are separately excluded. The root PDF/PPTX research originals remain local pending binary-content review; their bytes are preserved.

Before adding another evidence dataset, check for real prompts, customer data, tokens, credentials, account identifiers, absolute paths, logs, authenticity assumptions and provenance. Explicitly allowlist only reviewed files. Do not change historical records to make them look portable or to remove their original hashes; create a clearly labeled derived artifact if redaction is necessary.
