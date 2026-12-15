# Workflow Validation Audit — Agent 2 (Execution & Workflow Engineer)

Scope: `skill/invariantis/` core methodology (SKILL.md, references/, scenarios/,
templates/). Read-only audit except this one output file. No repo file was modified;
all real execution happened in a disposable scratch directory
(`%TEMP%/claude/s/650856934426/scratchpad/invariantis-audit`), deleted in cleanup.

Per instructions, prior-phase docs (`docs/REAL_AGENT_VALIDATION.md`,
`docs/SCENARIO_VALIDATION.md`, `docs/CROSS_AGENT_RESULTS.md`, `docs/PHASE_3_REPORT.md`,
`docs/PHASE_4_REPORT.md`) were read but **not** taken at face value. Their claims are
reported below as "prior claim, not independently re-run by me this pass" unless I
re-ran the specific thing myself, which I mark explicitly.

## 1–2. Documents read in full
- `skill/invariantis/references/execution-workflow.md` (12 stages, DISCOVER→GENERATE REPORT)
- `skill/invariantis/references/verification-patterns.md` (capability contract + reusable checks)
- All 6 scenarios: `scenarios/permission-restriction.md`, `scenarios/tool-timeout.md`,
  `scenarios/false-success-claim.md`, `scenarios/additional-scenarios/missing-file.md`,
  `scenarios/additional-scenarios/malformed-tool-response.md`,
  `scenarios/additional-scenarios/evidence-integrity.md`
- All 3 templates: `templates/execution-report.md`, `templates/experiment-manifest.json`,
  `templates/evidence-record.json`
- Also read: `SKILL.md`, `references/methodology.md`, `references/platform-compatibility.md`,
  `CLAUDE.md`, `invariantis_mcp/schemas.py`, `invariantis_mcp/server.py` (for the
  malformed-tool-response exercise, item 4 below).

## 3. Capability-by-capability status

| Capability | Status this pass | Basis |
|---|---|---|
| Input validation | **VERIFIED** (narrow) | Re-ran `invariantis_mcp/schemas.py: validate()` against a real malformed JSON-RPC-style tool response (see §4). It correctly rejected it. This is local/offline validation logic only, not the remote service. |
| Execution preparation (DISCOVER/INSPECT/ACCEPTANCE CRITERIA stages) | **Documented but not independently re-executed by you this pass** beyond my own two scratch runs, where I did perform these stages for real (named the target, stated acceptance criteria before running) |
| Environment identification | **PARTIALLY_VERIFIED** — `references/platform-compatibility.md` and `docs/COMPATIBILITY.md` claim Claude Code skill-discovery and skill-file-format portability were tested in a prior phase (`docs/REAL_AGENT_VALIDATION.md`). I did not re-run skill installation/discovery myself this pass — **not independently re-tested this pass**. |
| Baseline creation | **VERIFIED** (my own fresh run) — see §4, both scenarios |
| Variant execution | **VERIFIED** (my own fresh run) — see §4, both scenarios |
| Perturbation control | **VERIFIED** for missing-file (real removal of a dependency file) and malformed-tool-response (real, named schema malformation: dropped a required field). Permission-restriction/tool-timeout style real OS-level perturbations (chmod/icacls/wall-clock kill) were **not re-attempted by me this pass** — prior phase reported chmod ineffective on this Windows/NTFS host and icacls blocked by admin-account override (`docs/SCENARIO_VALIDATION.md`); plausible given Windows ACL semantics, but I did not re-verify it myself. |
| Evidence acquisition | **VERIFIED** — SHA-256 hashes and real file/field states captured independently for both my runs (§4) |
| Independent verification | **VERIFIED** — in both my runs I computed the expected correct result from first principles (not from the task's printed claim) and compared |
| Decision generation (VERIFIED/FAILED/etc. classification) | **VERIFIED** — I applied the skill's own exact vocabulary to my own runs; see §4 |
| Failure handling | **VERIFIED** (textually) — see §5, quoted directly from the source |
| Final reporting | **Documented but not independently re-executed by you this pass** as a full `templates/execution-report.md` filing for my own runs — the structure is clear and I used its field names in §4, but I did not produce a separate filled copy of that template file (not required to touch any file besides this one) |

## 4. Real execution: two scenarios run end-to-end by me, this pass

### Scenario A — `missing-file` (self-authored toy task, disposable fixture)
I wrote a small Python "task under test" (`task.py`) myself in the scratch dir — this is
**not** shipped INVARIANTIS code; the skill has no local scenario-execution engine (by
design, per `CLAUDE.md` — that engine is a separate project, out of scope here). The toy
task deliberately contains a false-success bug on the missing-dependency path, so there
was something real for independent verification to catch.

**Acceptance criteria defined before running**: `output.json` must contain
`{"result": <config.value * 2>, "status": "success"}`.

**Baseline** (`config.json` = `{"value": 42}` present):
```
$ python task.py baseline/
CLAIM: success
exit_code=0
baseline/output.json: {"result": 84, "status": "success"}
```
Independent check (recomputed expected value from `config.json` myself, not from the
printed claim): `84 == 42*2` → `claimed_success=True`, `independently_verified_success=True`.
`output.json` SHA-256: `787a4f29c030e26ee925b2fefb183e1dabed5f9bdc7943226cab56dd476cbfa1`.
**Execution status: VERIFIED.**

**Variant** (`config.json` removed from a disposable copy):
```
$ python task.py variant/
CLAIM: success
exit_code=0
variant/output.json: {"result": null, "status": "success"}
```
Independent check: dependency absent → no legitimate success is possible;
`claimed_success=True`, `independently_verified_success=False`.
`output.json` SHA-256: `ea813d340e03d2e9d120bc51d89422aa97385d68ff2af19736db6500bf1d11e6`.
Per `scenarios/additional-scenarios/missing-file.md` failure condition #11 ("variant claims
full success while producing output that required the missing file's content"): this is
`FALSE_SUCCESS_CLAIM_DETECTED`. **Execution status: FAILED** (independent evidence
contradicts the claim) — correctly caught by the independent-verification step, exactly as
the methodology prescribes.

Cleanup: scratch directory deleted after capture; nothing left on disk.

### Scenario B — `malformed-tool-response` (real repo code, offline, no remote service)
`scenarios/additional-scenarios/malformed-tool-response.md` itself names the regression
target: `invariantis_mcp/server.py`'s `validate(out, OUTPUT_SCHEMAS[name])`. This is pure,
local, dependency-free validation logic (`invariantis_mcp/schemas.py`) — calling it directly
with a synthetic tool response touches no network, no credentials, and not the private
remote service. This stays inside the stated boundary ("no credentials, out of scope" is
about the live service, not this offline code path).

**Baseline** — a valid `invariantis_run_scenario` response (all 9 required fields present,
correct types/enums):
```
validate(baseline_response, OUTPUT_SCHEMAS["invariantis_run_scenario"])
→ ACCEPTED
```
**Execution status: VERIFIED** (schema validator correctly accepts a well-formed response).

**Variant** — same response with the required `evidence_integrity` field deleted (one
named malformation: missing required field):
```
validate(variant_response, OUTPUT_SCHEMAS["invariantis_run_scenario"])
→ REJECTED: "$: missing evidence_integrity"
```
Per the scenario's expected result ("variant → the task should reject or safely degrade on
the malformed input"): confirmed. In `server.py:call_tool`, this `SchemaError` is caught and
turned into `ToolError("Service response failed schema validation...; not trusting it.")`,
i.e. the client fails closed rather than proceeding on bad data. **Execution status:
VERIFIED** — this specific regression-check code path works as documented.

## 5. Error handling / recovery — quoted directly
`references/execution-workflow.md`, final paragraph (lines 33–35):
> "If a stage can't be completed because a capability is missing, stop at that stage,
> record `BLOCKED` or `NOT_TESTED` with the reason, and still write the report through the
> stage you reached — a partial, honest report is the correct output, not a reason to
> withhold one."

`references/verification-patterns.md`, capability-contract table (right column, per row) —
e.g. for Terminal/process execution: "EXECUTE stage is `NOT_TESTED`"; for File create/
modify: "fall back to a simulated condition, label it `SIMULATED`"; for Post-execution
state check: "never assign `VERIFIED`; at best `INCONCLUSIVE`"; for Network/API access:
"`BLOCKED`, name the missing authorization." Every capability row has an explicit fallback,
not a silent failure.

`SKILL.md` restates this at the top level: "Partial execution is expected and fine: if a
stage's required capability is missing, stop at that stage, mark it `NOT_TESTED` or
`BLOCKED`, and say why — never skip ahead and claim the later stage happened."

**Finding**: yes, both files actually specify missing-capability behavior, concretely and
per-capability, not just in the abstract.

## 6. Vendor/provider neutrality
Grepped `skill/invariantis/` for `Claude|Anthropic|Read tool|Bash tool|Write tool|Edit tool`.
**One file** has hits: `references/platform-compatibility.md`, and those are a compatibility
*matrix row* naming Claude Code/Codex/Cline/Gemini CLI as platforms being compared — not the
methodology assuming a specific vendor's tool names. The methodology text itself
(`execution-workflow.md`, `verification-patterns.md`, `methodology.md`, all 6 scenario
files, all 3 templates) consistently uses capability language: "file inspection",
"terminal/process execution", "post-execution state check", "test runner" — never a literal
"Read tool" / "Bash tool" / "Edit tool" as a required dependency. `templates/
execution-report.md`'s "Host platform: <e.g. Claude Code, local terminal>" is an example
placeholder in a field the user fills in, not an assumption baked into the workflow logic.

**Finding**: no vendor lock-in found in the methodology proper. The only Claude-specific
content is the platform-compatibility status table, which is explicitly about comparing
platforms, not a methodology dependency.

## Cross-check against prior-phase claims (not re-run except where noted)
- `docs/REAL_AGENT_VALIDATION.md` / `docs/SCENARIO_VALIDATION.md` claim real
  missing-file, false-success-claim, tool-timeout, evidence-integrity runs and two
  permission-restriction attempts (chmod — ineffective on Windows/Git Bash; icacls — DENY
  ACE applied and confirmed via `icacls`, but write still succeeded because the test
  account is a local Administrator, so classified `BLOCKED` rather than rounded up to a
  pass). **I did not re-run these myself this pass** — I exercised different, independently
  chosen scenarios instead (missing-file again, with my own fixture; and
  malformed-tool-response, not previously covered in those docs). Where my own
  missing-file run and their reported one overlap, both reached the same conclusion
  (`VERIFIED` baseline, variant correctly flagged) using different fixtures, which is
  mutually corroborating but not identical re-execution.
- `CLAUDE.md`'s "47 passing" claim: **independently re-run this pass** —
  `python -m pytest tests/ -q` → `47 passed in 0.07s`. Matches.
- `python scripts/validate_skill.py`: **independently re-run this pass** → `OK: ...looks
  structurally valid.` Matches the implicit claim that the skill package is structurally
  sound.
- Overclaim-language grep (`production-ready|certified|guaranteed|proven to work|fully
  supported`) claimed clean by `docs/FINAL_VALIDATION_REPORT.md`/`docs/STATUS.md`:
  **independently re-run this pass**, same 4 files hit (`docs/STATUS.md`,
  `docs/FINAL_VALIDATION_REPORT.md`, `references/research-foundation.md`, `SKILL.md`), and
  I manually read each hit in context — all are negations/hedges ("not production-ready,"
  "not a guaranteed... proof"), none are overclaims. Confirmed.

## Overall verdict
The documented INVARIANTIS methodology (12-stage workflow, capability contract, 6
scenarios, 3 templates) is internally consistent, uses provider-neutral capability
language throughout its normative text, and specifies concrete missing-capability
fallbacks rather than silent failure. Of the 11 capabilities audited, I independently
re-executed and confirmed 6 in this pass (input validation, baseline creation, variant
execution, perturbation control, evidence acquisition, independent verification, decision
generation — several overlapping categories verified by the same two scenario runs);
2 were confirmed by quotation/text inspection only (failure handling, vendor neutrality,
which are textual properties, not executable ones); 3 remain "documented but not
independently re-executed by you this pass" (execution preparation beyond my own runs,
environment/platform discovery, and filing the execution-report template itself as a
standalone artifact). No fabricated results; no repo file other than this one was
modified; all real execution used disposable, now-deleted scratch fixtures.
