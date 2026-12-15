# REMOTE_INTEGRATION_STATUS.md

## Classification: **BLOCKED** (not LIVE-VERIFIED, not NOT-TESTED)
"Not tested" would understate this: the blocker is identified and precise,
not merely "we didn't try." "Live-verified" is impossible from here. BLOCKED
is the accurate classification per this task's own required vocabulary.

## Exact blocker
```
$ python3 -c "from invariantis_mcp import server; server._config()"
invariantis_mcp.server.ToolError: INVARIANTIS_URL is not set. See the setup guide.
```
Confirmed directly against the real, unmodified `invariantis_mcp/server.py:_config()`
(lines 53-72) — not simulated. No `INVARIANTIS_URL`, `INVARIANTIS_TOKEN`, or
`INVARIANTIS_TOKEN_FILE` environment variable is set anywhere in this
session's environment (checked with `printenv | grep -i INVARIANTIS`:
no matches).

## What this means precisely
- **Not** "the service is down" — no attempt to reach any host was even
  possible, because there is no configured URL to reach. The service's
  actual availability from this environment is unknown and unknowable
  without configuration this environment doesn't have.
- **Not** "credentials are invalid" — no credentials exist to be invalid.
- This is a **configuration/access gap**, not a code defect. The existing
  client code (`_config`, `_request` in `server.py`) is unchanged this pass,
  was security-reviewed in the audit pass (no critical/high findings), and
  would behave correctly (raise a clear `ToolError`) if given a bad URL or
  bad token too — those paths are exercised by `tests/test_server.py`,
  just not against the real service.

## Actual service interfaces (what's known, what isn't)
Known from `invariantis_mcp/server.py` and `schemas.py` (the only source of
truth in this repo — the actual remote service's code is not here):
- 3 operations: `GET /v1/scenarios`, `POST /v1/runs` (body
  `{"scenario_id": ...}`), `GET /v1/runs/{run_id}/report`.
- Auth: `Authorization: Bearer <token>` header.
- TLS: HTTPS required for any non-local host; plain HTTP accepted only for
  `localhost`/`127.0.0.1`/`::1`.
- Response shapes: `LIST_SCENARIOS_OUTPUT`, `RUN_SCENARIO_OUTPUT`,
  `GET_REPORT_OUTPUT` in `invariantis_mcp/schemas.py` — these are the
  *expected* shapes the client validates against; they were never confirmed
  against a real live response in this environment (no prior phase recorded
  one either — `docs/STATUS.md` says so explicitly).
- Error handling: `server.py:_request` maps HTTP 401/404/429/503 to specific
  messages, and separately handles `URLError`/`SSLError`/timeout/malformed
  JSON — all without ever logging the token.
- Timeout: `TIMEOUT_S = 60` (server.py:24), fixed, not configurable via env.

## Not implemented or invented this pass
No fake endpoint, no simulated service response, no local stand-in for the
3 operations above was created. Per the brief's own explicit instruction
("do not create fake endpoints or invent service responses... do not
replace the private engine with a fabricated local implementation"), the
only thing added for this gap is this report and the diagnostic one-liner
above — the integration code itself (`invariantis_mcp/`) was preserved
exactly as audited.

## What would resolve this
A real `INVARIANTIS_URL` and `INVARIANTIS_TOKEN`/`INVARIANTIS_TOKEN_FILE` for
an actual reachable instance of the service, supplied by whoever controls
it. Nothing in this environment or session can produce those.
