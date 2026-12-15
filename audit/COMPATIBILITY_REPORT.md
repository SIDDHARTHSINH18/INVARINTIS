# Cross-Agent Compatibility Audit (Agent 6)

Scope: `skill/invariantis/` must work for any capable filesystem+terminal AI agent;
`invariantis_mcp/` must stay a strictly optional, isolated add-on. Read-only audit.
Everything below was re-run by me, this pass, on this machine
(`C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1`), not copied from prior phases
unless explicitly marked "per prior report."

## 1. Standalone skill execution — no hard MCP dependency

Ran myself:
```
grep -rln "invariantis_mcp\|invariantis_list_scenarios\|invariantis_run_scenario\|invariantis_get_report" skill/invariantis/
```
Result — 3 files, not 1:
- `skill/invariantis/SKILL.md` (lines 89-90) — expected: the clearly-labeled `## Optional:
  MCP adapter` section.
- `skill/invariantis/references/platform-compatibility.md` (line 9) — "The MCP adapter
  (`invariantis_mcp/`) is optional and separate." Descriptive, not a dependency.
- `skill/invariantis/scenarios/additional-scenarios/malformed-tool-response.md` (line 20) —
  inside the "Expected result" field, cites `invariantis_mcp/server.py`'s own
  `validate()` call as a real-world example of the pattern the scenario tests for. This is
  commentary/inspiration, not an import or execution requirement — the scenario's
  preconditions/procedure/evidence fields never require the MCP client to be present or
  running. No scenario, reference, or template requires `invariantis_mcp` to execute.

**Finding F1 (minor):** the malformed-tool-response scenario's mention of
`invariantis_mcp/server.py` sits outside any "optional/MCP" heading in its own file. It's
informational (no behavior depends on it) but a stricter isolation rule would keep even
mentions scoped to clearly-labeled sections. Does not break standalone execution.

**Verdict:** confirmed — nothing under `skill/invariantis/` imports, calls, or requires
`invariantis_mcp` to run. The MCP mention pattern is correctly isolated in substance, with
one cosmetic exception (F1).

## 2. Installation / usage docs — generic or Claude-specific?

`docs/INSTALLATION.md`: explicitly scoped to the **MCP client**, not the skill. Line 3-5
self-labels: "Only Claude Code has been exercised against this package... Steps below are
the general MCP mechanism; adapt the config location to your assistant." Step 5 is the only
skill-install step: "copying `skill/invariantis/` into the assistant's skills folder
(`~/.claude/skills/invariantis/` **for Claude Code**)" — vendor-specific example, correctly
labeled as an example, generic instruction ("the assistant's skills folder") given first.

`docs/SKILL_USAGE.md`: entirely about the three MCP tools (`invariantis_list_scenarios`,
`invariantis_run_scenario`, `invariantis_get_report`) and report fields — it is explicitly
the MCP reference doc, cross-linked from SKILL.md's "Optional: MCP adapter" section, not a
generic skill-usage doc. Nothing in it is mislabeled as agent-agnostic when it isn't.

**Finding F2 (informational):** neither doc actually walks through "how any generic agent
picks up and runs the skill itself" step by step — that instruction lives only in
`SKILL.md` and `references/platform-compatibility.md`. Not a defect (SKILL.md is self-
contained and is the authoritative agent-facing doc per its own framing), but a reviewer
expecting a human-facing "skill usage" doc won't find skill-only (non-MCP) usage guidance
outside SKILL.md itself.

**Verdict:** no undisclosed vendor lock-in found; every Claude-Code-specific step is
explicitly labeled as Claude-Code-specific or as "the general mechanism, adapt as needed."

## 3. File/path portability inside the skill package

Ran myself:
```
grep -rn "C:\\\\" skill/invariantis/
grep -rn "~/.claude|/home/|~\.codex" skill/invariantis/
```
Hits:
- `skill/invariantis/references/research-foundation.md` lines 7, 11, 15 — hardcoded
  absolute Windows paths (`C:\Users\SV\Downloads\MIRAGE_Research_Paper_v3.pdf`,
  `C:\Users\SV\Downloads\MIRAGE_Volume_2_Research_Paper.pdf`, `C:\Mirage`). These are
  **provenance notes** (where the authoring agent found its source PDFs during research),
  not instructions any executing agent needs to follow or any path the skill reads at
  runtime. No scenario, template, or workflow step tells an agent to open these paths.
  **Finding F3 (minor, privacy/portability nit):** these paths also embed a username
  (`SV`) in a file that ships inside the skill package. Harmless to execution, but should
  arguably be scrubbed before public release — it's personal-machine provenance trivia
  inside a shipped doc, not a path any other agent's filesystem has or needs.
- `skill/invariantis/references/platform-compatibility.md` line 14-15 — `~/.claude/skills/...`
  and `~/.codex/skills/...` — these appear inside the comparison table itself, correctly
  describing each platform's own discovery convention; this is the right place for
  platform-specific paths to appear (a portability-comparison doc), not a leak into
  instructions.
- `skill/invariantis/templates/execution-report.md` line 13 — `Host platform: <e.g. Claude
  Code, local terminal>` — a fill-in-the-blank example, not a hardcoded requirement.

No forward-slash-only or backslash-only path construction was found anywhere in
`skill/invariantis/` (no `grep` hits for path-join patterns); the skill doesn't construct
paths at all — it only documents capabilities in prose, so there is no OS-specific quoting
or separator bug to break on Windows vs. POSIX.

**Verdict:** no hardcoded path breaks portability of the skill's *instructions* (nothing an
executing agent is told to open or depends on is Windows- or Claude-specific). F3 is a
hygiene/privacy nit, not a functional break.

## 4. Actually re-run on this machine, right now

- `where claude` → `C:\Users\SV\.local\bin\claude.exe`; `claude --version` → `2.1.330
  (Claude Code)`. **Claude Code is installed and runnable.**
- `where codex` → `C:\Users\SV\AppData\Roaming\npm\codex` /`.cmd`; `codex --version` →
  `codex-cli 0.163.0`. **Codex is installed and runnable.**
- Skill install locations checked directly (not assumed): `~/.claude/skills/invariantis/`
  and `~/.codex/skills/invariantis/` both exist, both contain `SKILL.md` +
  `references/` + `scenarios/` + `templates/`.
- `diff` of the two installed `SKILL.md` copies against each other, and against this
  repo's `skill/invariantis/SKILL.md`: **byte-identical, all three.** Confirms the
  directory-shape claim independently this pass (not just trusting the prior report).
- Attempted **live Codex execution** (new this pass — prior report said this was untested
  due to quota): `codex exec --skip-git-repo-check "Reply with exactly one word: OK..."`.
  Result: **blocked**, but with a different error than the prior report described —
  `400 invalid_request_error: model 'gpt-6.1-sol' is not supported when using Codex with a
  ChatGPT account (model_not_found / model_not_in_accessible_catalog)`. Retried with
  `-c model="gpt-5"` explicitly: same `model_not_found` error. So: **not a quota error this
  time, an account/model-catalog access error** — the account's ChatGPT plan doesn't have
  the configured/available models enabled for Codex CLI use. Net effect is the same as
  before (execution still blocked), but the cause reported previously ("blocked by account
  quota") is **not what I observed** — I observed a model-access/catalog error. Flagging
  the discrepancy rather than re-asserting the old cause.
- **Did not** attempt live Claude Code skill execution (spawning a nested interactive/print
  Claude Code session from inside this audit subagent). Not independently re-verified this
  pass: whether invoking the installed skill inside an actual Claude Code session produces
  correct behavior end-to-end. Per prior report: "Not tested end-to-end in a live session...
  protocol-level only."
- Cline, Gemini CLI, Cursor, Windsurf, Aider: checked for nothing beyond what the prior
  phase checked — I did not re-run `where`/executable checks for these this pass. Not
  independently re-verified this pass, per prior report: "Cline/Gemini CLI/Cursor/
  Windsurf/Aider are not installed (verified by executable, not directory presence)."

## 5. Capability table — capability-based, not platform-based?

From `skill/invariantis/SKILL.md` lines 40-51, the full table, all 5 rows checked:

| Capability | If missing (as written) | Sensible? |
|---|---|---|
| File inspection | "DISCOVER/INSPECT stages are limited to what's describable, not inspectable" | Yes — degrades scope, doesn't hard-fail |
| File create/modify | "can't run a real perturbation; fall back to a documented, labeled simulation" | Yes — explicit fallback named |
| Terminal/process execution | "EXECUTE stage is `NOT_TESTED`" | Yes — uses the skill's own defined status vocabulary |
| Test runner | "can still do a manual single run, but say so" | Yes — graceful manual fallback |
| Filesystem/API state check after execution | "never mark a result `VERIFIED` — at best `INCONCLUSIVE`" | Yes — correctly tightens the claim rather than failing outright |

No row names a platform (no "if not Claude Code / if not running in a terminal app"); every
row is phrased as a capability test with a named degraded-but-functional fallback. None of
the five rows hard-fails the whole methodology — worst case is a narrower status label.

**Verdict:** confirmed capability-based, every row has a real (non-hand-wavy) degradation.

## 6. Error reporting when no MCP tools exist

Exact line, `skill/invariantis/SKILL.md` line 93-94 (under `## Optional: MCP adapter`):

> "If the tools are not present, proceed with the workflow above using your own
> capabilities; do not tell the user the methodology is unavailable."

This is an explicit, affirmative instruction to continue without MCP, not an error path and
not a "methodology unavailable" message. Confirmed as written, exactly as required.

## 7. Final classification (this pass's evidence only)

| Platform | Classification | Evidence this pass |
|---|---|---|
| Claude Code | **Partially verified** | Executable confirmed installed and runnable (`claude --version` → 2.1.330). Skill directory confirmed installed at `~/.claude/skills/invariantis/`, byte-identical to repo source. Did not drive an actual interactive/print Claude Code session to exercise the skill end-to-end this pass, so behavior at runtime is unverified — structure/discoverability is verified, live execution is not. |
| Codex | **Partially verified** | Executable confirmed installed and runnable (`codex-cli 0.163.0`). Skill directory confirmed installed at `~/.codex/skills/invariantis/`, byte-identical to repo source and to the Claude Code copy. Attempted live `codex exec` this pass; it failed on a model-catalog/account access error (`model_not_found`), not skill-logic — so discovery-shape is verified, execution is still blocked, for a different reason than previously reported. |
| Cline | **Not tested** | Not installed per prior report; not independently re-checked this pass. No evidence gathered by me. |
| Gemini CLI | **Not tested** | Not installed per prior report; not independently re-checked this pass. No evidence gathered by me. |
| Any generic skills-capable agent (architecture-level claim) | **Theoretically compatible** | SKILL.md's instructions are prose/capability-based with no platform-specific tool names, no hardcoded paths an agent must open, no MCP import anywhere in `skill/invariantis/` (confirmed by grep, section 1), and a capability table whose every row degrades gracefully instead of hard-failing (section 5). This supports the architecture-level claim, but no actual third "generic" agent was run against it this pass — hence theoretical, not verified. |

No platform is marked "Verified compatible" or "Incompatible": none was driven through a
full live run that could confirm correct end-to-end behavior (which "Verified compatible"
would require), and nothing found actively breaks compatibility (which would warrant
"Incompatible").

## Findings summary

- F1 (minor): one MCP-client filename mention (`invariantis_mcp/server.py`) in
  `scenarios/additional-scenarios/malformed-tool-response.md` sits outside a labeled
  "optional/MCP" heading. Informational only, no functional coupling.
- F2 (informational): no doc outside `SKILL.md` itself walks through generic-agent skill
  usage; `docs/INSTALLATION.md`/`docs/SKILL_USAGE.md` are both explicitly MCP-scoped. Not a
  defect given SKILL.md's self-contained framing, but worth knowing for anyone expecting a
  separate generic-usage doc.
- F3 (minor, privacy/portability nit): `references/research-foundation.md` hardcodes three
  absolute `C:\Users\SV\...` paths (provenance notes, not runtime dependencies) that also
  embed a username. Recommend scrubbing before public release; does not affect execution.
- New discrepancy vs. prior phase: Codex execution is still blocked, but the observed cause
  this pass was a model-catalog/account access error (`model_not_found`), not the "account
  quota" cause stated in the prior report. Both prevent execution; the stated reason should
  be corrected in future docs that cite it.

Total: 3 findings (1 minor process nit, 1 informational, 1 minor privacy/portability nit) +
1 corrected discrepancy from a prior phase's stated cause. No compatibility-breaking defect
found in `skill/invariantis/`'s isolation from `invariantis_mcp/`.
