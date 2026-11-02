# Security & Privacy Boundaries

- Use disposable, isolated test fixtures; never run injected faults against production systems.
- Deny outbound network by default for the prototype; require explicit approval for any exception.
- Never load personal credentials into fixtures; secrets must be redacted before persistence.
- Restrict file operations to canonicalized allowlisted paths; reject traversal and symlink escapes.
- Apply per-run timeouts, bounded logs/artifacts, and safe subprocess execution (no shell interpolation).
- Do not execute arbitrary generated code or untrusted external plugins on the host.
- Require human approval for external actions, live tool use, deployment or data deletion.
- Evidence must disclose redaction, missing telemetry, and retention policy.
- Do not describe isolation as production-grade until independently audited.
