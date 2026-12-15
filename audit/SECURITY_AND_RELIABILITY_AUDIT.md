# Security and Trust-Boundary Audit — INVARIANTIS skill + thin MCP client

Scope: `invariantis_mcp/` (stdlib-only JSON-RPC stdio client, no local engine) and
`skill/invariantis/`. Read-only audit. No attempt was made to contact the private remote
service, and no credentials/tokens were created, per `BETA_NOTICE.txt` and this repo's lack
of authorization to probe the remote side.

---

## 1. Remote engine communication — TLS enforcement

**PASS.**

`invariantis_mcp/server.py:53-61` (`_config`):
```
u = urllib.parse.urlparse(url)
if u.scheme not in ("https", "http") or not u.hostname:
    raise ToolError("INVARIANTIS_URL must be an https:// URL.")
if u.scheme == "http" and u.hostname not in ("localhost", "127.0.0.1", "::1"):
    raise ToolError("Refusing plain http to a non-local host; use https://.")
```
Plain `http://` is refused for any host other than the three localhost literals; everything
else must be `https://`. `_request` (`server.py:83-88`) builds an `ssl.create_default_context()`
only when the URL is `https://`, so certificate verification is on by default and can be
pointed at a private CA via `INVARIANTIS_CA_FILE` (`server.py:86`). TLS errors are mapped to a
clean message (`server.py:102-103`) rather than failing open.

Informational (not a finding): the refusal error message ("must be an https:// URL") is
technically imprecise — plain `http` *is* accepted for localhost — but the enforced behavior
is correct and fails closed. The localhost match is a literal string set, not a loopback
CIDR/DNS resolution, which is stricter than necessary but never permits a non-local plaintext
host to slip through. No action required.

## 2. Authentication / authorization boundaries — token handling

**PASS.**

- Loaded only from `INVARIANTIS_TOKEN` or a file named by `INVARIANTIS_TOKEN_FILE`
  (`server.py:62-71`).
- Used exactly once, inside the `Authorization: Bearer {token}` header (`server.py:78`) —
  never written to any other header, field, or location.
- Never logged or printed: `grep -rn` of the whole repo for `token` (see §5) shows the token
  value itself never appears in any `print`, logging call, or f-string outside the
  `Authorization` header construction.
- File-read failure path (`server.py:68-69`) raises `"INVARIANTIS_TOKEN_FILE could not be
  read."` — it does not echo the path, the `OSError` message, or any file contents.
- Exception paths in `_request` (`server.py:90-108`) never interpolate the token into any
  `ToolError` message. Confirmed by direct inspection of every `raise ToolError(...)` call in
  the file.

## 3. Evidence integrity and provenance

### 3a. MANIFEST.sha256.json re-verification — **FINDING (medium)**

Independently recomputed SHA-256 over all 11 files listed as keys in
`MANIFEST.sha256.json`, from the repo root, just now:

| File | Manifest hash matches recomputed SHA-256? |
|---|---|
| BETA_NOTICE.txt | ✅ match |
| FEEDBACK_TEMPLATE.md | ✅ match |
| README.md | ✅ match |
| SCENARIOS.md | ✅ match |
| invariantis_mcp/__init__.py | ✅ match |
| invariantis_mcp/__main__.py | ✅ match |
| invariantis_mcp/schemas.py | ✅ match |
| invariantis_mcp/server.py | ✅ match |
| invariantis_mcp_launcher.py | ✅ match |
| mcp_config.example.json | ✅ match |
| **skill/invariantis/SKILL.md** | ❌ **MISMATCH** — manifest: `89a96bbe704b1e0a6118eee8fb157630c212edc3d14d46984561107f17b30b7a`; recomputed: `bbdc30c8a2fc45fab64c47d8bbc8919e2c9c6008656ed3cdca852794e9af4360` |

All 10 client/package files match exactly. `skill/invariantis/SKILL.md` is the one and only
mismatch — confirming the Phase 0 finding directly rather than trusting the summary. This is
consistent with the file having been legitimately rewritten (Dec 10) after the manifest was
generated (dated Oct 22) and never re-hashed afterward.

**Compounding issue found independently:** `docs/STATUS.md:13-14` currently states "all 11
entries match — the shipped package is self-consistent," written in the same Phase-2 update
block that goes on to describe tightening `SKILL.md` immediately below it (`docs/STATUS.md:34-35`).
That status claim is now stale/false and should not be trusted as a substitute for
re-running the hash check. Classifying this alongside the manifest finding rather than as a
separate item.

**Severity: medium.** Nothing exploitable (it's a documentation/integrity-tracking gap, not
a code vulnerability), but a stale manifest defeats the purpose of shipping a manifest at
all — a tamper check that is known to have one pre-existing, unexplained mismatch trains
reviewers to ignore mismatches. Regenerate `MANIFEST.sha256.json` before release.

### 3b. Skill's own evidence format — **PASS**

`skill/invariantis/templates/evidence-record.json` requires `target_content_hash_before`,
`target_content_hash_after`, `evidence_integrity`, and `execution_status` fields (lines 1-16) —
provenance/hashing is part of the record shape by construction.
`skill/invariantis/references/evidence-format.md:26` states the hard rule: "Never store
secrets, tokens, or unredacted personal data in a report or evidence record," and line 29
forbids reporting `VERIFIED` without a Test Results row showing an independent verification
outcome. No gap found in the skill-side format itself.

### 3c. Could `invariantis_mcp/schemas.py` let a response spoof evidence fields? — **FINDING (low)**

`OUTPUT_SCHEMAS` enforces required keys, enums, and `additionalProperties: False` at the
object's own level, but several nested fields are typed only as `{"type": "object"}` with no
`required`/`properties` constraints on their *contents*:
- `evidence_integrity` in `RUN_SCENARIO_OUTPUT` (`schemas.py:45`) — bare `{"type": "object"}`.
- `environment_fidelity` in `GET_REPORT_OUTPUT` (`schemas.py:72`) — only `classification` is
  required; its value is unconstrained (no enum), unlike the `RUN_SCENARIO_OUTPUT` sibling at
  `schemas.py:46` which *does* enum-restrict to `"SIMULATED"`.
- `execution_conditions`, `reproduction`, `test_identity` — all bare `{"type": "object"}`.

Verified empirically (see §4) that a structurally-valid response can carry
`evidence_integrity: {"status": "TOTALLY_VERIFIED_TRUST_ME", "hash": "fake"}` and the
validator accepts it, because nothing constrains that sub-object's keys/values.

Also notable: `schemas.py:17` defines `INTEGRITY = ["VERIFIED", "MISMATCH", "UNVERIFIED",
"LEGACY_UNVERIFIED", "MISSING"]` but this constant is never referenced anywhere else in the
file — it isn't wired into any enum check (`evidence_integrity_state` instead uses its own
inline, narrower enum `["VERIFIED", "NOT_VERIFIED"]` at `schemas.py:71`). Dead/unused
constant, and a missed opportunity to constrain `evidence_integrity`'s shape.

**Severity: low.** The caller is already authenticated (bearer token) to the one service it
trusts, and this is explicitly a "thin client, no local engine" per `CLAUDE.md` — the schema
is a shape check, not a cryptographic integrity check, and the product's own evidence
philosophy (independent verification, stated limitations) means a human/agent consumer is
expected to read the rendered text, not blindly trust a bare JSON blob. Still, tightening
`evidence_integrity` and `environment_fidelity.classification` to closed enums/sub-schemas
(reusing `INTEGRITY`) would close a real gap: today a compromised or buggy server-side
response can freely assert evidence-integrity claims with no deep schema pushback from the
client.

## 4. Untrusted input handling

**PASS**, verified empirically rather than by inspection alone.

`scenario_id` / `run_id` validation (`server.py:164` and `server.py:169`):
```
if not sid or len(sid) > 64 or set(sid) - _SAFE_ID:
    raise ToolError("Invalid scenario_id.")
```
with `_SAFE_ID = set("abc...XYZ0123456789_-")` (`server.py:45`). This is an allowlist (not a
denylist/regex-blacklist), applied before the id is ever interpolated into a URL path
(`server.py:171`: `f"/v1/runs/{rid}/report"`), which is exactly what prevents path/header
injection toward the remote service. Local Python check (not against the real service)
confirmed rejection of path traversal (`../../etc/passwd`), oversized ids (65 chars),
embedded whitespace, and CRLF/header-injection payloads (`id\r\nX-Evil: 1`); a normal id like
`ok_id-1` passes. See transcript of this session for the exact script run.

Remote-JSON-response validation (`OUTPUT_SCHEMAS`, exercised via `validate()` in
`schemas.py:109-132`) was similarly exercised against constructed malformed payloads and all
were rejected as expected:
- missing a required key (`limitations`) → `SchemaError: $: missing limitations`
- wrong type (`limitations` as a string, not array) → `SchemaError: $.limitations: expected array`
- unexpected extra field (`additionalProperties: False`) → `SchemaError: $: unexpected ['injected_field']`
- value outside the declared enum (`verification_result: "HACKED_ALWAYS_PASS"`) → `SchemaError: $.verification_result: value not in enum`

This validation runs unconditionally at the end of `call_tool` (`server.py:172-175`), on
every tool, before the result is returned or rendered — including before `_render_*` is ever
invoked — so no code path in `tools/call` can hand the caller (or render to text) an
unvalidated remote response. See §3c for the one real gap found in *how deep* that validation
goes on certain sub-objects.

## 5. Secret exposure risk

**PASS.** `grep -rn` (case-insensitive) for `token|api_key|secret|password` across every
`.py`, `.md`, and `.json` file in the repo (full results reviewed) turns up only: variable/
field names (`INVARIANTIS_TOKEN`, `INVARIANTIS_TOKEN_FILE`, `token_file_path` variables),
error-message templates, documentation telling the user where to put *their own* token file
(`README.md:22-23`, `docs/INSTALLATION.md:12-13`, both explicitly instructing the user never
to paste it into chat or a shared config), a placeholder path
`mcp_config.example.json:8` (`"C:\\Users\\REPLACE-ME\\.invariantis\\token.txt"`), and test
fixture values (`tests/test_server.py:84,89` uses the literal string `"secret-token"` purely
as a mock token value inside a `tmp_path` test fixture, never a real credential). No real
token, key, password, or secret value is checked into the repository. Nothing required
redaction.

## 6. Replay / tampering / failure scenarios

**PASS.**

`_request`'s exception handling (`server.py:90-108`) covers, in order: `HTTPError` (maps
known codes 401/404/429/503 to clean hints, falls back to a generic
`f"Service error {code}: {msg}"` where `msg` is best-effort-parsed from the *remote's own*
JSON body, defaulting to `''` on any parse failure — `server.py:91-94`); `URLError`,
special-cased for `ssl.SSLError` vs. generic connectivity failure (`server.py:100-104`);
`(TimeoutError, OSError)` (`server.py:105-106`); and `json.JSONDecodeError` for a malformed
JSON body (`server.py:107-108`). Every branch raises a clean `ToolError` with a fixed,
human-readable message — none of them include a Python traceback, and none echo request
headers (so the bearer token cannot leak through this path either, reinforcing §2).

At the JSON-RPC layer, `Session.handle`'s `tools/call` branch (`server.py:216-224`) wraps the
whole dispatch in `try/except ToolError` (returns the clean message) and a final
`except Exception` catch-all that discards the real exception and returns only
`"INVARIANTIS error: unexpected client failure."` (`server.py:221-224`) — so even an
unanticipated bug in `call_tool` cannot leak a stack trace or internal state to the MCP
caller. Malformed top-level JSON-RPC input is handled by the initial shape check in `handle`
(`server.py:185-186`) and by `main()`'s `json.JSONDecodeError` guard around each stdin line
(`server.py:248-251`), so the stdio loop does not crash on garbage input.

## 7. Optional integrations cannot bypass security controls

**PASS.**

`skill/invariantis/SKILL.md:88-96` ("Optional: MCP adapter") only tells the host agent that,
*if* the `invariantis` MCP server happens to be connected, it *may* call the three named
tools to run the built-in demo scenarios "instead of improvising your own execution of
them" — framed purely as a convenience, explicitly "not a dependency of the methodology,"
with instructions to fall back to the filesystem/terminal workflow if the tools aren't
present. It never instructs the agent to pass arbitrary/unvalidated user text as
`scenario_id`/`run_id`, and even if it did, validation is structural and happens inside
`invariantis_mcp/schemas.py` + `server.py`'s allowlist check (§4) regardless of what the
caller sends — the skill text has no mechanism to skip `call_tool`'s `validate()` calls or
the `_SAFE_ID` check, since those run inside the client process itself, not as something the
calling agent could opt out of.

---

## Overall verdict

**No critical or high-severity findings.** The client enforces TLS correctly, never exposes
the access token, validates both outbound ids (allowlist) and inbound remote responses
(schema) on every code path, fails closed on network/parse errors without leaking stack
traces or secrets, and the optional MCP adapter cannot bypass any of this validation.

Findings by severity:
- **Critical: 0**
- **High: 0**
- **Medium: 1** — `MANIFEST.sha256.json` has one stale hash (`skill/invariantis/SKILL.md`,
  rewritten Dec 10, never re-hashed; all other 10 entries verified to match). `docs/STATUS.md`
  also currently repeats the now-false "all 11 entries match" claim from the same phase.
  Action: regenerate the manifest before release.
- **Low: 1** — `invariantis_mcp/schemas.py`'s `OUTPUT_SCHEMAS` leaves `evidence_integrity`,
  `environment_fidelity.classification`, `execution_conditions`, `reproduction`, and
  `test_identity` as unconstrained objects, so a remote response can assert arbitrary
  evidence-integrity-looking content inside a structurally-valid envelope; the existing
  `INTEGRITY` enum constant (`schemas.py:17`) is defined but unused. Recommend wiring it in
  and adding `required`/enum constraints to these sub-objects.
- **Informational: 1** — `_config`'s refusal error message ("must be an https:// URL") is
  worded slightly inaccurately given that plain `http://localhost` is accepted; behavior is
  correct, wording is not. No action required for release.

Recommendation: ship-blocking item is the manifest regeneration (medium); the schema-depth
gap (low) is worth a follow-up but does not block beta release given the client's thin,
already-authenticated trust model.
