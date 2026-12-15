# External agent validation — Phase 6

## Claude Code — re-confirmed, not just documented
This phase re-invoked the `Skill` tool for `invariantis` live in this session: it
succeeded again (`Launching skill: invariantis`), confirming discovery/activation still
work after Phase 5's `platform-compatibility.md` edit and re-sync.

Points 3–9 (instruction interpretation, scenario selection, baseline, perturbation,
independent verification, evidence collection, report generation) were already fully
executed with real evidence in Phase 3 (`missing-file` scenario — baseline VERIFIED with
a recorded SHA-256, variant correctly diverged, report generated) and Phase 4/5
(`false-success-claim`, `tool-timeout`, `evidence-integrity`, `malformed-tool-response`,
all VERIFIED). Per this phase's own instruction ("do not unnecessarily rerun tests
already adequately verified"), these were not repeated; this phase's addition is the
fresh discovery re-confirmation above plus the file-consistency recheck.

## OpenAI Codex — quota re-checked, still blocked
Re-ran `codex exec` with a minimal, read-only-sandbox prompt ("Reply with exactly: OK")
to check whether the quota had reset. Result: **still blocked** —
`ERROR: You've hit your usage limit... try again at Dec 20th, 2026 1:37 AM.` Identical
message and reset date as Phase 4/5, confirming this is the same, still-active limit, not
a new or different failure. Per instruction, no attempt was made to bypass this.
**Status: NOT_TESTED (quota-blocked), unchanged.**

## Cline — not installed, not tested
No Cline application was found anywhere on this PC (`docs/PC_AGENT_DISCOVERY.md`). A
stale, pre-Phase-2 INVARIANTIS skill copy exists at `AppData\Local\Cline\skills\`, but
with no application to load it, there is nothing to discover or execute against — and
per this phase's instruction not to assume installation from a directory, this is
reported as **NOT INSTALLED**, not as "untested but present."

## Gemini CLI — not installed, not tested
No `gemini` executable, npm package, or local-bin entry found anywhere. **NOT INSTALLED.**

## Scenario evidence — preserved, not rerun
All six scenarios' evidence from Phases 3–5 stands unchanged (see
`docs/SCENARIO_VALIDATION.md` and `docs/FINAL_VALIDATION_REPORT.md`):
`missing-file`, `false-success-claim`, `tool-timeout`, `evidence-integrity`,
`malformed-tool-response` — VERIFIED; `permission-restriction` — BLOCKED. This phase did
not find a safe non-administrator account or isolated environment to retest
`permission-restriction` (none was available to inspect without creating a new Windows
account or container, which this phase's safety rules reserve for "ask before changing
account security settings" — not attempted without that ask). **Retained as BLOCKED.**

## Multi-agent workflow disclosure
As found and disclosed in Phase 2: this harness's `Agent` tool does not recognize the
seven `.claude/agents/*.md` configs as invocable subagent types (only built-in types like
`general-purpose` are available). This phase again did not pretend otherwise. Two
genuinely independent `general-purpose` agent dispatches were used across Phases 2 and 5
for discovery-timing testing and the final review; no new dispatch was needed this phase
since nothing here required independent verification beyond what direct commands already
provided (hash comparisons, `diff`, version checks — all deterministic and already
re-verifiable by rerunning the same commands).
