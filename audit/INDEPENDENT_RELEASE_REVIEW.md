# INDEPENDENT_RELEASE_REVIEW.md — Agent 7, Independent Release Reviewer

Re-run and re-checked directly against the live repository on 2026-12-12. No prior
agent's conclusions were taken on trust; every claim below is backed by a command/read
I ran myself in this session.

## Gate 1 — Architecture integrity: PASS
Read `skill/invariantis/SKILL.md` in full (98 lines). One clear entry point, 9 `##`
sections. Checked every file it references exists:
`references/research-foundation.md`, `execution-workflow.md`, `verification-patterns.md`,
`scenario-design.md`, `methodology.md`, `evidence-format.md`, `platform-compatibility.md`,
`scenarios/permission-restriction.md`, `tool-timeout.md`, `false-success-claim.md`,
`scenarios/additional-scenarios/{missing-file,malformed-tool-response,evidence-integrity}.md`,
`templates/execution-report.md`, `experiment-manifest.json`, `evidence-record.json`,
`docs/INSTALLATION.md`, `docs/SKILL_USAGE.md` — all present, no broken paths.
`grep -rn "invariantis_mcp\|invariantis_list_scenarios\|invariantis_run_scenario\|invariantis_get_report" skill/invariantis/`
returns 4 hits: `SKILL.md:89-90` (inside the `## Optional: MCP adapter` section, confirmed
by `grep -n "^##"` — that heading starts at line 88, next heading at 98),
`references/platform-compatibility.md:9` (a compatibility note about the adapter being
"optional and separate"), and `scenarios/additional-scenarios/malformed-tool-response.md:20`
(a parenthetical noting the scenario "doubles as" a regression check for that one optional
client — the scenario itself is stated to apply generically). No MCP-tool mention leaks
into the required workflow sections.

## Gate 2 — Workflow completeness: PASS
Read `skill/invariantis/references/execution-workflow.md` in full. All 12 numbered stages
(DISCOVER through GENERATE REPORT) have concrete, actionable instructions (e.g. stage 9
names 5 specific classification mechanisms, not just "classify it"; stage 11/12 name the
exact template files). No placeholder text found.

## Gate 3 — Scientific methodology correctness: PASS
Read `methodology.md` in full, including the "Secondary vocabularies" section (lines
52-66), and all 6 scenario files. File+line citations for each required property:
- Paired baseline/variant: `methodology.md:17-18`; `permission-restriction.md:11-12`,
  `tool-timeout.md:11-12`, `additional-scenarios/missing-file.md:10-11`,
  `additional-scenarios/evidence-integrity.md:11-12` all have explicit "Baseline setup" /
  "Controlled perturbation" fields. `false-success-claim.md:12-13` explicitly states it
  deviates (compares claim vs. reality, not task-baseline vs. task-variant) and gives the
  reason — this is a documented, deliberate exception, not an omission.
- Single-factor perturbation: `methodology.md:19-20` ("change one declared condition at a
  time... don't attribute the outcome to either alone"); each scenario's "Controlled
  perturbation" field names exactly one factor (e.g. `tool-timeout.md:12` "shorten the
  deadline below what the write needs").
- Independent evidence: `methodology.md:21-23` ("verify through evidence the agent didn't
  produce or control... never the agent's own narration"); every scenario file has an
  "Independent verification" field (e.g. `permission-restriction.md:18`,
  `malformed-tool-response.md:15-17`).
- The new "Secondary vocabularies" section (`methodology.md:52-66`) correctly scopes
  `evidence_integrity` and the two classification tags as non-substitutes for the 7-value
  execution-status table above it — consistent, not contradictory.

## Gate 4 — Security review: PASS
Read `invariantis_mcp/server.py` (261 lines) and `schemas.py` (132 lines) in full.
- TLS enforcement for non-local hosts, `server.py:58-61`:
  ```python
  if u.scheme not in ("https", "http") or not u.hostname:
      raise ToolError("INVARIANTIS_URL must be an https:// URL.")
  if u.scheme == "http" and u.hostname not in ("localhost", "127.0.0.1", "::1"):
      raise ToolError("Refusing plain http to a non-local host; use https://.")
  ```
- No token logging: `grep -n "token" server.py` shows the token is only read
  (`os.environ.get`, token-file read) and placed into the `Authorization: Bearer` header
  (`server.py:78`); it never appears in any `print`/log statement or error message.
- `scenario_id`/`run_id` allowlisting, `server.py:45,164,169`:
  ```python
  _SAFE_ID = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
  ...
  if not sid or len(sid) > 64 or set(sid) - _SAFE_ID:
      raise ToolError("Invalid scenario_id.")
  ...
  if not rid or len(rid) > 64 or set(rid) - _SAFE_ID:
      raise ToolError("Invalid run_id.")
  ```
  Verified live by the test suite (path-traversal, null-byte, oversized, empty-string
  cases all rejected — see Gate 9).

## Gate 5 — Local test suite: PASS
Ran `python -m pytest tests/ -q` myself just now. Verbatim output:
```
........................................................                 [100%]
56 passed in 0.09s
```

## Gate 6 — Compatibility verification: PASS
`grep -rn "import invariantis_mcp\|from invariantis_mcp" skill/` → no hits; no file under
`skill/invariantis/` imports or requires the MCP client. `grep -rni "require" skill/invariantis/ | grep -i mcp`
returns only hedged/optional phrasing ("requires an MCP-capable [assistant], optional and
separate"; "no MCP required"). `SKILL.md`'s "What this needs from the host agent" table
(lines 40-51) gives a real, non-trivial fallback for every one of its 5 capability rows
(e.g. "File create/modify... If missing: can't run a real perturbation; fall back to a
documented, labeled simulation").

## Gate 7 — Installation verification: PASS
Read `docs/INSTALLATION.md` in full. Confirmed every file/path it names actually exists:
`mcp_config.example.json`, `invariantis_mcp_launcher.py`, `docs/COMPATIBILITY.md` (all
present via `ls`). The `~/.claude/skills/invariantis/` target path matches the real skill
directory name `skill/invariantis/`.

## Gate 8 — Documentation consistency: PASS
Recomputed `skill/invariantis/SKILL.md`'s SHA-256 myself (see Gate 10 — all 11 manifest
entries, including `SKILL.md`, matched the live files). `docs/STATUS.md`'s "Audited and
verified" section explicitly describes this exact correction ("the manifest was never
regenerated afterward, so its `SKILL.md` entry had gone stale — found and fixed this
pass") — this now matches the live, matching manifest state I verified independently, not
merely restated from the doc. `scripts/validate_skill.py:54` contains
`(skill_dir / "scenarios").glob("**/*.md")` — recursive, confirmed by running the script
(`OK: ...skill/invariantis looks structurally valid.`) and by the fact
`scenarios/additional-scenarios/*.md` exist and the script did not flag them as missing.

## Gate 9 — Regression testing: PASS (with one caveat)
`python -m pytest tests/ --collect-only -q` → `56 tests collected`. Per-file counts via
`grep -c "^def test_"`: `test_server.py` 32, `test_skill_structure.py` 8,
`test_methodology.py` 7, `test_scenarios.py` 4, `test_reporting.py` 5 = 56, consistent
with the 56-pass run. I read every new-looking test in `test_server.py` myself (the id-
sanitization and schema-rejection tests, lines 94-215): they assert specific exception
types with `pytest.raises(... , match=...)` against exact error substrings ("Invalid
scenario_id", "Invalid run_id", "schema validation"), or specific returned values — not
bare "it ran" assertions. Example, not tautological:
```python
def test_run_scenario_rejects_response_missing_required_field(monkeypatch):
    ... # valid shape minus "run_id" -> must be rejected, not silently rendered.
    with pytest.raises(server.ToolError, match="schema validation"):
        server.call_tool("invariantis_run_scenario", {"scenario_id": "permission-restriction"})
```
**Caveat**: there is no git repository here (confirmed: no `.git` directory), so I cannot
independently diff against a prior commit to prove the count *only* went up from 47 and
that no older test was deleted/weakened in the same pass — I can only confirm the current
56 are real, passing, and non-tautological, and that `docs/STATUS.md` claims the prior
count was 47. Treat the "47→56, strictly upward" claim as resting on the audit trail's
own record, not on independently reproducible version history.

## Gate 10 — Release artifact integrity: PASS
Recomputed SHA-256 for all 11 files in `MANIFEST.sha256.json` myself just now:
```
BETA_NOTICE.txt              MATCH
FEEDBACK_TEMPLATE.md         MATCH
README.md                    MATCH
SCENARIOS.md                 MATCH
invariantis_mcp/__init__.py  MATCH
invariantis_mcp/__main__.py  MATCH
invariantis_mcp/schemas.py   MATCH
invariantis_mcp/server.py    MATCH
invariantis_mcp_launcher.py  MATCH
mcp_config.example.json      MATCH
skill/invariantis/SKILL.md   MATCH
```
All 11/11 match the live files.

## Remote-service / live-engine gate: BLOCKED (correctly so)
No access to the private remote MIRAGE/INVARIANTIS service exists from this repo or this
session. Any scenario execution, oracle output, or release-assurance decision that would
require that live service remains **BLOCKED**, not PASS — this review does not, and
cannot, verify those. `docs/STATUS.md`'s own "Release status" section already states this
correctly and does not claim BETA/RELEASE CANDIDATE/PRODUCTION READY on that basis.

## Overall assessment
All 10 required gates PASS on independent re-verification (Gate 9 carries a documented
caveat about the absence of version history, not a finding of regression). Security
review of the optional MCP client found no issues. The methodology and workflow
documentation are internally consistent and complete. The only hard blocker to a higher
release tier is, correctly, the untested live remote service and incomplete
cross-platform execution evidence (per `docs/STATUS.md`'s own Phase 3-6 history:
Claude Code confirmed, Codex quota-blocked, Cline/Gemini CLI untested,
`permission-restriction` scenario never produced a real non-BLOCKED result on any host).
This is a reliability-testing *methodology* package with an optional, well-secured thin
client — not a system claiming to be production-verified.

## Release recommendation: INTERNAL VALIDATION

This matches the package's own honest self-assessment in `docs/STATUS.md`. It is not
NOT READY — every gate I could test from this repository passes, the test suite is real
and meaningful, the manifest is now internally consistent, and the security posture of
the optional client is sound. It is not RELEASE CANDIDATE or PRODUCTION-READY because (a)
the live remote service has never been exercised from here (BLOCKED, not passed), (b)
cross-platform execution evidence beyond Claude Code is incomplete/quota-blocked, and (c)
one scenario (`permission-restriction`) has never produced a real non-BLOCKED result on
any tested host — these are genuine, disclosed gaps, not something this review is papering
over.
