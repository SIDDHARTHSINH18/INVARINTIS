# AGENT_COMPATIBILITY_STATUS.md — operational tooling, cross-agent

(Supplements `audit/COMPATIBILITY_REPORT.md` from the earlier audit pass,
which covers the skill's discovery/installation story. This file covers only
what's new: `skill/invariantis/tools/`.)

## Separating actual execution from theoretical compatibility
| Platform | Actual execution of `tools/` this pass | Classification |
|---|---|---|
| Claude Code (this session) | Verified — `python -m tools.cli build-evidence/verify-evidence/compare/decide/benchmark-harness-selftest` all run successfully from inside `skill/invariantis/`; 76/76 pytest; benchmark self-test 0/25 false accept/reject. | **Verified compatible** |
| OpenAI Codex | Not run this pass (same quota/`model_not_found` blocker as `audit/COMPATIBILITY_REPORT.md` already found — unrelated to `tools/` itself). `tools/` has zero Claude-specific code (pure stdlib Python, invoked as a plain CLI), so nothing about it is architecturally Codex-incompatible — but that is a structural claim, not an execution result. | **Theoretically compatible** |
| Cline / Gemini CLI | Not installed on this machine (unchanged from the audit pass). | **Not tested** |
| Any agent with Python 3 + terminal access (general claim) | `tools/` imports only `hashlib`, `calendar`, `time`, `pathlib`, `json`, `argparse`, `sys`, `tempfile`, `statistics` — all stdlib, no Claude Code API, no network. SKILL.md's new section makes it explicitly optional with a stated manual fallback. | **Theoretically compatible** by design; **not** independently run on a third real agent |

## MCP independence re-confirmed for the new code specifically
`grep -rn "invariantis_mcp\|import mcp\|from mcp" skill/invariantis/tools/`
→ no hits. `tools/` cannot reach, require, or silently depend on
`invariantis_mcp/` or any MCP server — confirmed by reading every import
statement in the 5 new files (`evidence.py`, `experiment.py`, `decision.py`,
`benchmark.py`, `cli.py`); none imports anything outside the Python standard
library and this package's own siblings.

## What "optional" actually means here, verified not just stated
`SKILL.md`'s new section says "If Python isn't available, perform the
equivalent checks manually... do not tell the user the methodology is
unavailable." This was checked structurally: nothing in
`references/execution-workflow.md`, the scenario files, or the core workflow
section of `SKILL.md` was edited to require `tools/` — the mandatory
workflow still reads the same as before this pass, with `tools/` mentioned
only in its own clearly-labeled optional section (same pattern the MCP
adapter already used, now reused rather than reinvented).

## Not claimed
No agent other than this session's Claude Code instance actually ran
`tools/` this pass. "Theoretically compatible" above is an architectural
claim backed by reading every import, not a substitute for a second real
execution.
