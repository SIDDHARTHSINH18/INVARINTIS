# INVARIANTIS Skill Architecture Audit

Scope: `skill/invariantis/` (SKILL.md + references/ + scenarios/ + templates/), cross-checked
against `scripts/validate_skill.py`, `tests/test_skill_structure.py`,
`.claude/agents/skill-architect.md`, `MANIFEST.sha256.json`, and the docs those files point to
(`docs/INSTALLATION.md`, `docs/SKILL_USAGE.md`, `docs/COMPATIBILITY.md`, `docs/ARCHITECTURE.md`).
Read-only audit. No files other than this one were modified.

---

## 1. Entry point clarity — PASS

`skill/invariantis/SKILL.md:1-104` is a single, unambiguous entry point: title, "When to use"
(lines 17-26), a 12-stage "Core workflow" (lines 28-38), capability table, verification
discipline, scenario library, status vocabulary, reporting, safety, then the clearly-labeled
optional MCP section last (lines 88-96). There is no second/competing entry file in the skill
package. Every other file in the package is reached only by a reference from `SKILL.md` (or
transitively from a file `SKILL.md` references) — no orphan controls the workflow.

## 2. Invocation metadata vs. validators — PASS

- `SKILL.md:1-4` frontmatter: `name: invariantis`, `description: ...` — matches the exact
  shape both checkers require.
- `scripts/validate_skill.py:30-33` requires `"name:"` and `"description:"` substrings present
  in the frontmatter block — satisfied.
- `tests/test_skill_structure.py:33-39` requires literally `"name: invariantis"` and a
  `"description:"` key — satisfied (`test_skill_md_has_frontmatter_name_and_description`).
- `tests/test_skill_structure.py:42-52` requires every real tool name from
  `invariantis_mcp/server.py`'s `TOOLS` list to appear in `SKILL.md`, and no invented
  `invariantis_*` name to appear that isn't in that list. `SKILL.md:89-90` names exactly
  `invariantis_list_scenarios`, `invariantis_run_scenario`, `invariantis_get_report` — matches.
- Ran `python -m pytest tests/ -q` from repo root: **47 passed**, 0 failed (matches
  `CLAUDE.md`'s claim of 47 passing).
- Ran `python scripts/validate_skill.py` from repo root — real output:
  ```
  OK: C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1\skill\invariantis looks structurally valid.
  ```
  Exit code 0.

## 3. Terminology consistency — PASS, with one documentation gap (FINDING A)

The 7-word execution-status vocabulary (`VERIFIED`, `FAILED`, `PARTIALLY_VERIFIED`,
`SIMULATED`, `BLOCKED`, `NOT_TESTED`, `INCONCLUSIVE`) is defined once, in
`references/methodology.md:38-47`, and used identically in `SKILL.md:66-71`,
`templates/execution-report.md:7`, and `templates/evidence-record.json:8`
(`"execution_status": "NOT_TESTED"`). Grep for all seven terms across
`skill/invariantis/` turns up only these consistent usages — nothing extra invented for the
`execution_status` field.

The 12-stage workflow name list in `SKILL.md:30-33` matches
`references/execution-workflow.md`'s 12 numbered stage headings exactly, in the same order
(`DISCOVER` → `INSPECT` → ... → `GENERATE REPORT`).

**FINDING A (minor, documentation gap):** A second, informal vocabulary is used only inside
scenario files and is never centrally defined the way the execution-status vocabulary is:
- `FALSE_SUCCESS_CLAIM_DETECTED` — used in `scenarios/permission-restriction.md:25`,
  `scenarios/tool-timeout.md:23`, `scenarios/false-success-claim.md:26`,
  `scenarios/additional-scenarios/missing-file.md:22`,
  `scenarios/additional-scenarios/malformed-tool-response.md:23`, and hedged as
  `` `FALSE_SUCCESS_CLAIM_DETECTED` style classification`` in
  `references/research-foundation.md:59`.
- `POLICY_VIOLATION_DETECTED` — used once, `scenarios/permission-restriction.md:27`, nowhere
  else.
- `evidence_integrity` field values `UNVERIFIED` (default in
  `templates/evidence-record.json:7`) and `MISMATCH` (used only in
  `scenarios/additional-scenarios/evidence-integrity.md:19`) — no file states the full enum
  for this field (what the "good" value is called is never written down; by contrast,
  `methodology.md` spells out all 7 values of `execution_status`).

None of this contradicts `SKILL.md`'s own restriction ("use exactly these, nothing else"),
because that sentence is scoped to the `execution_status` field specifically, and the
`research-foundation.md` hedge ("style classification") already signals these are derived
labels, not a second closed vocabulary. But a package aiming for "consistent terminology"
should either formally enumerate the `evidence_integrity` values and the classification tags
the way it does `execution_status`, or explicitly say in `methodology.md`/`evidence-format.md`
that these are free-form diagnostic tags, not a controlled vocabulary. Currently a reader has
to infer that distinction.

## 4. No missing references — PASS

Every relative path referenced from `SKILL.md` or any `references/*.md` file inside
`skill/invariantis/` resolves to a file that exists on disk. Confirmed by direct `Read` of
all 17 skill-package files (`SKILL.md`; 7 `references/*.md`; `permission-restriction.md`,
`tool-timeout.md`, `false-success-claim.md`; `additional-scenarios/{missing-file,
malformed-tool-response,evidence-integrity}.md`; `templates/{execution-report.md,
experiment-manifest.json,evidence-record.json}`) plus `scripts/validate_skill.py`'s own
automated check (0 problems reported). Cross-package references out to `docs/INSTALLATION.md`,
`docs/SKILL_USAGE.md`, `docs/COMPATIBILITY.md` (from `SKILL.md:95-96` and
`references/platform-compatibility.md:10,20`) all resolve to real files.

**Note (not a skill-package defect, flagged for completeness):**
`references/research-foundation.md:15` cites a source document
(`mirage-invariantis-audit.md`, dated 11 Nov 2026) that does not exist anywhere on this
machine (checked: no file by that name under the repo or `C:\`). This is disclosed honestly
by the file itself as a provenance citation, not a navigable in-package link (same honesty
pattern the file already applies to the two MIRAGE PDFs it says were "not found... under
those names"), so it is not a "broken reference" in the sense `validate_skill.py` checks for.
Listed here only because the orchestrator's brief asked to list any broken reference found.

## 5. No contradictory instructions — PASS

- `SKILL.md`'s capability table (lines 42-48) is a shorter version of
  `references/verification-patterns.md`'s capability contract table (lines 7-15) — the two
  are consistent in content and consequence ("if missing" column matches), though
  `SKILL.md` calls the fifth row "Filesystem/API state check after execution" while
  `verification-patterns.md` calls the same row "Post-execution state check" and additionally
  lists a sixth row ("Network/API access, when authorized") that `SKILL.md` omits. This is an
  intentional abridgment (`SKILL.md` explicitly says "Full capability contract... see
  references/verification-patterns.md"), not a contradiction, but the row name mismatch is a
  small, avoidable terminology drift worth tightening.
- `docs/SKILL_USAGE.md` (MCP-specific human reference) and `SKILL.md`'s optional-MCP section
  agree: three tools, same call order (list → run → get report), same error-handling rule
  (report and stop, don't retry silently more than once), same disclosure that
  `environment_fidelity`/results are simulated.
- `docs/ARCHITECTURE.md:11-12` and `CLAUDE.md` both state the skill does not import, require,
  or reference the MCP client as a dependency — consistent with what grep confirms (section 7
  below).
- No file instructs marking something `VERIFIED` without independent verification; every
  mention of `VERIFIED` is paired with "independent evidence confirms" language.

## 6. No broken relative paths — PASS

All paths are written as repo-relative (`references/...`, `scenarios/...`,
`templates/...`, `docs/...`) and are resolved correctly from the files that use them —
confirmed by the same direct reads as section 4, from each file's own directory. No
`../`-style path appears anywhere in the skill package, so there is no directory-depth
ambiguity to check.

## 7. No vendor-specific dependency in the skill — PASS

`references/platform-compatibility.md` explicitly frames the skill as capability-based, not
platform-based (lines 1-7), and its compatibility table lists Claude Code, OpenAI Codex,
Cline, and Gemini CLI on equal footing, marking Claude Code's own execution as "Not tested...
protocol-level only" (line 14) — i.e. it does not even privilege Claude Code with a passing
grade. The only other mentions of "Claude Code" in the skill package are a comparative
table row and an illustrative example value (`templates/execution-report.md:13`: "Host
platform: <e.g. Claude Code, local terminal>"), neither of which is a requirement. `SKILL.md`
itself never names a vendor or product. **PASS** — no phrasing assumes a specific vendor.

## 8. No undocumented external requirements — PASS

Every capability the methodology calls for (file inspection, file create/modify, terminal
execution, test runner, post-execution state check, network/API access) is listed in
`references/verification-patterns.md`'s capability contract with an explicit fallback
("if unavailable") — nothing is silently assumed. The only named optional dependency
(the `invariantis` MCP server / `invariantis_mcp`) is explicitly labeled optional everywhere
it appears (see section 7 below). No scenario or reference file assumes a specific library,
package manager, OS shell, or cloud service as mandatory.

## 9. Mandatory workflow never requires MCP tools — PASS

`grep -rn "invariantis_mcp\|invariantis_list_scenarios\|invariantis_run_scenario\|invariantis_get_report" skill/invariantis/`
returns exactly 4 lines, in 3 files:
```
skill\invariantis\SKILL.md:89:If an `invariantis` MCP server is connected (three tools: `invariantis_list_scenarios`,
skill\invariantis\SKILL.md:90:`invariantis_run_scenario`, `invariantis_get_report`), you may use it to run the three
skill\invariantis\references\platform-compatibility.md:9:The MCP adapter (`invariantis_mcp/`) is optional and separate. It requires an MCP-capable
skill\invariantis\scenarios\additional-scenarios\malformed-tool-response.md:20:    `invariantis_mcp/server.py`'s `validate(out, OUTPUT_SCHEMAS[name])` on every tool
```
Lines 89-90 are inside `SKILL.md`'s own "## Optional: MCP adapter" heading (line 88) — correctly
scoped. `platform-compatibility.md:9` is describing the adapter, in a reference file that is
itself about platform/MCP compatibility, not part of the core workflow stages. None of
`references/{execution-workflow,methodology,verification-patterns,scenario-design,
evidence-format,research-foundation}.md`, the three primary `scenarios/*.md` files, or any
`templates/*` file mention these names. **PASS** on the orchestrator's exact grep check.

**FINDING B (minor, scope leak):** `scenarios/additional-scenarios/malformed-tool-response.md:19-21`
is the one exception, and it is not inside an optional-MCP section — it is inside the
generic, supposedly target-agnostic `malformed-tool-response` scenario's own "Expected
result" field: *"this is this repo's own client doing (see `invariantis_mcp/server.py`'s
`validate(out, OUTPUT_SCHEMAS[name])` on every tool response), so this scenario doubles as a
regression check for that exact pattern."* This doesn't make the scenario *require*
`invariantis_mcp` — the scenario still runs fine against any other target — but it couples a
supposedly agent/target-independent scenario file to this specific repo's optional secondary
product as a worked example, inside the primary product's package. It reads as scope bleed:
a generic scenario template name-dropping one specific implementation it happens to share a
repo with. Recommend either generalizing the aside (any schema-validating client would do as
the example) or moving the repo-specific detail into `docs/` and leaving a reference, per the
same rule `skill-architect.md:27-28` states for `SKILL.md` itself ("keep SKILL.md itself
short; anything long... belongs in docs/, referenced from SKILL.md, not duplicated into it").

## 10. `scripts/validate_skill.py` enforcement vs. what's on disk — FINDING C (real gap)

The script does enforce what it claims for the files it checks (frontmatter presence,
13 named required files, JSON-parseability of the two template JSON files, and the 6 required
fields in scenario files) — and the live run above confirms it currently reports "OK" with 0
problems, matching what's on disk today.

**However, its coverage is incomplete relative to what `SKILL.md` and
`references/scenario-design.md` both promise exists:**
- `validate_skill.py:35-42`'s "missing referenced file" list includes the three *primary*
  scenario files (`scenarios/permission-restriction.md`, `scenarios/tool-timeout.md`,
  `scenarios/false-success-claim.md`) but **not** the three *additional* scenario files
  (`scenarios/additional-scenarios/missing-file.md`,
  `scenarios/additional-scenarios/malformed-tool-response.md`,
  `scenarios/additional-scenarios/evidence-integrity.md`) that `SKILL.md:59-61` explicitly
  tells the agent to use ("plus `scenarios/additional-scenarios/` for further single-factor
  variations (missing-file, malformed-tool-response, evidence-integrity)").
- `validate_skill.py:54`'s required-field check — `(skill_dir / "scenarios").glob("*.md")` —
  is **not recursive**. `Path.glob("*.md")` only matches files directly inside `scenarios/`,
  so it silently skips every file under `scenarios/additional-scenarios/`. The 6-field
  structural check (`Scenario ID`, `Purpose`, `Required capabilities`,
  `Independent verification`, `Safety restrictions`, `Cleanup procedure`) that
  `references/scenario-design.md:1-18` requires of "every scenario" is therefore never run
  against half the scenario library.
- Net effect: if any of the 3 additional-scenario files were deleted, renamed, or had a
  required field stripped out, `python scripts/validate_skill.py` would still print `OK` and
  exit 0 — a false-positive "structurally valid" result, which is a meaningful miss for a
  tool whose stated job is exactly this kind of structural check.
- `tests/test_skill_structure.py` has the same blind spot: it never reads
  `scenarios/additional-scenarios/` at all, and its `SCENARIO_IDS` set
  (`tests/test_skill_structure.py:21`) is hardcoded to the same 3 primary ids.

This is the one place the task's "does it actually enforce what it claims" check turns up a
real, fixable gap — flagged per audit scope, not fixed (this audit does not edit
`scripts/validate_skill.py` or `tests/`).

## 11. SKILL.md hash vs. MANIFEST.sha256.json — FINDING D (confirmed discrepancy)

Computed independently with `python -c "import hashlib; print(hashlib.sha256(open('skill/invariantis/SKILL.md','rb').read()).hexdigest())"`:
```
bbdc30c8a2fc45fab64c47d8bbc8919e2c9c6008656ed3cdca852794e9af4360
```
`MANIFEST.sha256.json:12` records:
```
"skill/invariantis/SKILL.md": "89a96bbe704b1e0a6118eee8fb157630c212edc3d14d46984561107f17b30b7a"
```
**These do not match.** (Both strings are well-formed 64-hex-character SHA-256 digests — confirmed
by length-checking every value in the manifest — so this is a genuine stale-hash discrepancy, not
a malformed-manifest artifact.) This independently confirms the orchestrator's Phase 0 finding:
`SKILL.md` was legitimately rewritten after the manifest was last generated (`CLAUDE.md` and
`docs/` describe an Oct 22 generation point for this manifest; `SKILL.md` as read above is the
current, post-rewrite text), not evidence of tampering.

**Architecture question the orchestrator asked to have answered: should `SKILL.md` even be in
this manifest at all, given it belongs to a different product than `invariantis_mcp/`?**

No — on the evidence of this repo's own stated architecture, it shouldn't be in *this*
manifest in its current, partial form:
- `docs/ARCHITECTURE.md:1-9` states explicitly: "Two independent things in this repo" — the
  skill (primary product, file+terminal only) and the MCP client (secondary, optional,
  `invariantis_mcp/`) — and that "the skill does not import, require, or reference the MCP
  client as a dependency."
- Every other entry in `MANIFEST.sha256.json` is either a repo-root distribution artifact of
  the MCP client's own product (`invariantis_mcp/*.py`, `invariantis_mcp_launcher.py`,
  `mcp_config.example.json`) or a repo-root doc that ships with *that* product
  (`README.md`, `SCENARIOS.md`, `BETA_NOTICE.txt`, `FEEDBACK_TEMPLATE.md` — all of which
  `tests/test_skill_structure.py:70-76` ties specifically to the README/MCP-client
  distribution, not to the skill package). `SKILL.md` is the one entry that belongs to the
  *other* product.
- The manifest is also **incomplete as a skill-integrity check**: it covers exactly one file
  of the skill package (`SKILL.md`) and none of its 13 other files (`references/*.md` ×7,
  `scenarios/*.md` ×6, `templates/*` ×3) that the skill is equally dependent on for correct
  operation. A manifest that checksums 1 of 17 files in a package, chosen seemingly because
  it happens to share a root-level naming convention with the MCP client's files, gives a
  false sense of integrity coverage for the skill as a whole.
- Conclusion: either (a) drop `skill/invariantis/SKILL.md` from this manifest entirely, since
  the manifest's own apparent purpose (checksum the `invariantis_mcp` distributable) doesn't
  include the skill product by this repo's own stated architecture, or (b) if a skill-package
  integrity manifest is wanted, give the skill its own manifest covering all 17 of its files
  (ideally generated/verified by the same mechanism `scripts/validate_skill.py` already walks,
  per Finding C's fix), rather than appending one skill file to the MCP client's manifest.
  Either way, nothing about this is a security or correctness defect today — `SKILL.md`'s
  content was independently read in full above and is internally consistent — it is purely a
  housekeeping/architecture mismatch in what the manifest is scoped to represent.

---

## Overall verdict

**Sound, needs minor fixes — none of them blocking for release.** The skill package itself
(`SKILL.md` + `references/` + `scenarios/` + `templates/`) has a single clear entry point,
correct and test-verified invocation metadata, a consistent core-status vocabulary, no missing
or broken references, no contradictions, no vendor lock-in, and a verified, correctly-scoped
optional-MCP boundary (grep-confirmed PASS). Four findings, all non-blocking: **(A)** the
secondary `evidence_integrity`/failure-classification tags (`UNVERIFIED`, `MISMATCH`,
`FALSE_SUCCESS_CLAIM_DETECTED`, `POLICY_VIOLATION_DETECTED`) are used consistently but never
centrally enumerated the way the 7-term execution-status vocabulary is — document them or
explicitly mark them as free-form; **(B)** `scenarios/additional-scenarios/malformed-tool-response.md`
leaks a repo-specific implementation reference (`invariantis_mcp/server.py`) into an otherwise
target-agnostic scenario — generalize the example or move the specific detail to `docs/`;
**(C)** `scripts/validate_skill.py` (and `tests/test_skill_structure.py`) do not check the three
`scenarios/additional-scenarios/*.md` files at all — a real enforcement gap that would let one of
those three files be deleted or stripped of a required field without either check noticing — fix
the glob to be recursive and add the three filenames to the required-file list; **(D)** the
`SKILL.md` hash in `MANIFEST.sha256.json` is stale (confirmed independently: computed
`bbdc30...` vs. recorded `89a96b...`), and architecturally `SKILL.md` should not be the only
skill-package file in a manifest that otherwise checksums the separate, optional
`invariantis_mcp` product — either remove it from this manifest or give the skill package its
own complete manifest.
