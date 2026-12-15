# AGENT 5 — Testing & Quality Engineer: Final Test Report

Repo: `C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1`
Environment: Python 3.14.7, Windows 11 (win32), no git repository.
Command used throughout: `python -m pytest tests/ -q` (run from repo root).

## 1. Baseline (before any change)

```
$ python -m pytest tests/ -q
...............................................                          [100%]
47 passed in 0.07s
```
Total 47, passed 47, failed 0, skipped 0, blocked 0.

`python scripts/validate_skill.py` → `OK: ...\skill\invariantis looks structurally valid.`

## 2. Coverage summary per existing test file

**`tests/test_server.py`** (originally 23 tests). Covers: the stdlib JSON-Schema-subset
validator (`schemas.validate`) for accept/missing-required/extra-property/wrong-type/
enum-mismatch/array-recursion; `_config()` (missing URL, plain-http-to-non-local-host
rejection, http-localhost allowed, missing token, token-from-file); `call_tool` id
sanitization for the happy/one unsafe case each; unknown-tool rejection; one malformed
service-response case (wrong type) for `list_scenarios`; and the JSON-RPC `Session`
(`initialize` negotiation incl. fallback, `tools/list`, notifications get no response,
unknown method, unknown tool via `tools/call`, and a `ToolError` becoming an `isError`
result). Did NOT cover before this pass: missing-field / extra-field malformed
responses for `run_scenario`/`get_report`, non-object top-level responses, connection
errors (`URLError`) or HTTP error codes (`HTTPError`) out of `_request`, null-byte /
oversized / path-traversal id injection beyond one case each.

**`tests/test_skill_structure.py`** (6 tests). Covers: SKILL.md exists and has
YAML frontmatter with `name`/`description`; every real tool name from
`invariantis_mcp.server.TOOLS` is mentioned in SKILL.md and no invented tool names are
mentioned; `SCENARIOS.md`'s scenario ids match the known set; README points to
SCENARIOS.md and its other referenced files exist on disk; `mcp_config.example.json`
has the required env vars. Does NOT cover: content/wording quality of SKILL.md beyond
tool-name presence, or anything about `docs/INSTALLATION.md` vs README setup-step
consistency (no test exists for that despite being named in the house rules as
something to check — flagged below as a documentation gap, not closed, since the
orchestrator scoped this pass at negative-path coverage and no contradiction was found
between the two docs on inspection).

**`tests/test_methodology.py`** (6 tests). Covers: SKILL.md doesn't gate the core
workflow behind the optional MCP adapter, and describes itself in capability terms;
`methodology.md` defines every status value used; SKILL.md only uses defined status
values; `execution-workflow.md` lists all 12 stages; `research-foundation.md`
discloses missing named documents and does not overclaim. Does not cover: whether the
methodology is actually followed during a live run (impossible offline).

**`tests/test_reporting.py`** (5 tests). Covers: `experiment-manifest.json` and
`evidence-record.json` are valid JSON; the evidence record's required keys and
not-pre-assumed-success defaults (`claimed_success: null`, `execution_status:
"NOT_TESTED"`, `evidence_integrity: "UNVERIFIED"`); `execution-report.md` has all
required sections; no secret-looking placeholders in templates. Does not cover
rendering of a populated (non-default) evidence record.

**`tests/test_scenarios.py`** (4 tests). Covers: the three core scenarios exist; every
scenario file (core + `additional-scenarios/`) has all 14 required fields; each
scenario file declares its own id; `scenario-design.md` explicitly labels unwritten
candidate scenarios as not-yet-written (no fabrication). Confirmed by inspection:
`additional-scenarios/missing-file.md` and `additional-scenarios/malformed-tool-response.md`
already exist as *documentation* of those failure modes — `malformed-tool-response.md`
explicitly says the client's own `validate(out, OUTPUT_SCHEMAS[name])` in
`invariantis_mcp/server.py` is the regression check for that scenario, which is exactly
what the new tests in `test_server.py` now exercise.

## 3. Gap analysis against the checklist, and what was closed

| Gap | Status before | Action |
|---|---|---|
| Malformed remote response — wrong type | Covered (`test_list_scenarios_rejects_malformed_service_response`) | none needed |
| Malformed remote response — missing required field | **Not covered** | Added `test_run_scenario_rejects_response_missing_required_field` |
| Malformed remote response — extra/unexpected field | **Not covered** via `call_tool` (only via raw `schemas.validate` unit test) | Added `test_get_report_rejects_response_with_extra_field` |
| Unexpected response format (valid JSON, wrong top-level shape, e.g. list not object) | **Not covered** | Added `test_call_tool_rejects_non_object_top_level_response` |
| Missing evidence file | Not covered, and **not coverable here**: this is live-execution behavior of the skill's actual scenario run, exercised only against the real/remote engine (`C:\Mirage`, explicitly out of scope per `CLAUDE.md`). Per `.claude/agents/qa-engineer.md`: "Never write a test for the remote service's behavior — label as not covered." | **Not covered: requires live remote service / live scenario execution.** No test added (correctly, per house rule). |
| Incomplete/partial execution (e.g. cleanup step fails) | Same reasoning — a cleanup-step failure is a live-execution outcome of a scenario run, not something the stdlib-only client or structural tests can reproduce. `test_scenarios.py` already asserts every scenario *documents* a Cleanup procedure (field presence), which is the only part of this that's offline-checkable. | **Not covered: requires live scenario execution.** No test added. |
| Service unavailable / connection error | **Not covered** (`_request`'s `URLError`/`HTTPError` branches had no test at all) | Added `test_request_raises_tool_error_on_connection_error` (URLError → "Cannot reach") and `test_request_raises_tool_error_on_service_busy` (HTTPError 503 → "Service busy") |
| scenario_id/run_id injection — path traversal | Covered for `scenario_id` only (`test_run_scenario_rejects_unsafe_scenario_id`) | Added `test_get_report_rejects_path_traversal_run_id` for the `run_id` side |
| scenario_id/run_id injection — null bytes | **Not covered** for either id | Added `test_run_scenario_rejects_null_byte_in_scenario_id` |
| scenario_id/run_id injection — oversized strings | Covered for `run_id` only (65 chars) | Added `test_run_scenario_rejects_oversized_scenario_id`; also added `test_run_scenario_rejects_empty_scenario_id` (the `not sid` branch had no direct test) |

## 4. New tests added (all in `tests/test_server.py` — no new test file created)

1. `test_run_scenario_rejects_response_missing_required_field`
2. `test_get_report_rejects_response_with_extra_field`
3. `test_call_tool_rejects_non_object_top_level_response`
4. `test_request_raises_tool_error_on_connection_error`
5. `test_request_raises_tool_error_on_service_busy`
6. `test_get_report_rejects_path_traversal_run_id`
7. `test_run_scenario_rejects_null_byte_in_scenario_id`
8. `test_run_scenario_rejects_oversized_scenario_id`
9. `test_run_scenario_rejects_empty_scenario_id`

All 9 exercise real, already-existing code paths in `invariantis_mcp/server.py`
(`call_tool`'s id-sanitization, the output-schema validation step, and `_request`'s
`URLError`/`HTTPError` handling) — none were weakened or adjusted to force a pass;
they pass as written against the current source.

## 5. After: full suite re-run

```
$ python -m pytest tests/ -q
........................................................                 [100%]
56 passed in 0.09s
```
Total 56, passed 56, failed 0, skipped 0, blocked 0 (47 original + 9 new).

`python scripts/validate_skill.py` re-run after the test changes → still
`OK: ...\skill\invariantis looks structurally valid.` (confirms nothing outside
`tests/` was touched/broken).

## 6. Genuine bugs found

**None.** Every new regression test passed against the real, unmodified source on the
first run — no test was edited to hide a failure. No bug is left failing.

One non-bug observation worth flagging to the orchestrator (not a defect, just a
documented asymmetry): `schemas.INTEGRITY` in `invariantis_mcp/schemas.py` declares
five possible values (`VERIFIED, MISMATCH, UNVERIFIED, LEGACY_UNVERIFIED, MISSING`),
but `GET_REPORT_OUTPUT.evidence_integrity_state` only accepts two of them
(`VERIFIED`, `NOT_VERIFIED`). This list is otherwise unused in the schemas module. It
is consistent with how the renderer and tests use the field, so no test was added for
it and no code was touched — flagged only as something worth a human sanity-check
against the real service's actual response shape before GA, since it's outside this
agent's remit to touch `schemas.py`.

## 7. Scope confirmation

Only `tests/test_server.py` was edited (new tests appended/interleaved; no existing
test was changed or removed) and this report file was created. No edits were made to
`invariantis_mcp/`, `skill/`, `scripts/`, or any other path outside `tests/*` and
`audit/FINAL_TEST_REPORT.md`, consistent with `.claude/agents/qa-engineer.md`'s
"you own `tests/*` exclusively."
