# Security Policy

## Reporting a vulnerability
Open a private security advisory on this repository (GitHub Security → Advisories), or
email the maintainer directly if that isn't available. Please include a reproduction and
the affected file(s). Do not open a public issue for a security-sensitive report.

## Scope
- `skill/invariantis/` and `skill/invariantis/tools/` — the skill and its optional local
  accelerator. Stdlib-only Python, no network access, no credential handling.
- `invariantis_mcp/` — the optional MCP client for a private reference service. Handles a
  personal access token (read from a file or environment variable, never logged, never
  hard-coded) and enforces TLS for any non-local host.

## What is NOT in scope
The private MIRAGE reference service itself (`invariantis_mcp/` only talks to it; this
repository does not contain its source). Report issues with the service to its
maintainer directly, not here.

## Handling of secrets
Access tokens for the optional remote service are personal, read from a local file or
environment variable (`INVARIANTIS_TOKEN_FILE`/`INVARIANTIS_TOKEN`), and are never
written to logs or evidence reports. If you believe a token has leaked, report it to the
service maintainer immediately so it can be revoked; revoking a token is not something
this client can do on your behalf.

## Known, disclosed limitations (not vulnerabilities)
See `audit/SECURITY_TEST_REPORT.md` and `audit/FINAL_PHASE2_STATUS.md` for the full,
current list of adversarially-tested findings and what was fixed vs. intentionally left
as a documented design boundary (e.g. the tooling verifies structural/hash consistency,
not the causal reality behind a caller's own evidence labels — see
`skill/invariantis/tools/experiment.py`'s docstring).
