# Cross-agent results — Phase 3

## What was actually possible this phase
A true cross-agent comparison (same test, two different coding-assistant *products*) could
not be run: only Claude Code was available as an actual platform in this environment. What
*was* run cross-agent, in the sense this harness supports, is two independent **Claude
instances** (this session, and a separately dispatched fresh `general-purpose` subagent
with no shared context) both exercising skill discovery. That is weaker than a genuine
Claude Code vs. Codex vs. Cline comparison — stated plainly rather than rounded up.

## Comparison: this session vs. the independently dispatched agent (discovery only)
| Dimension | This session | Dispatched fresh agent |
|---|---|---|
| Test design | N/A (discovery test only) | Same instructions given by this session |
| Skill tool call result | Failed first attempt (`Unknown skill`) before the skill list refreshed, succeeded after | Succeeded on first attempt |
| Why the difference | Its skill list was snapshotted at this session's *startup*, before the skill was installed | Started fresh *after* the skill was already on disk, so its environment had it from the start |
| Conclusion | Difference is explained by **environment/snapshot timing**, not by agent capability or behavior — same underlying mechanism (`~/.claude/skills/<name>/SKILL.md`), different point in its lifecycle when each was asked to use it | |

## Baseline/variant workflow — not cross-agent tested
The actual reliability-test workflow (baseline vs. variant, independent verification,
classification) was executed only once, by this session, against the missing-file
scenario (see `docs/REAL_AGENT_VALIDATION.md`). It was not repeated by a second, genuinely
independent agent in this phase — doing so meaningfully would need either a second
platform (unavailable) or a second Claude instance repeating the exact same experiment
independently, which was not prioritized this phase in favor of covering discovery +
one full workflow pass end-to-end first.

## What this does and doesn't support
- **Supported, with direct evidence**: INVARIANTIS's skill mechanism works as designed in
  a live Claude Code session — discoverable, loadable, and its instructions were followed
  through a full baseline→variant→verify→classify→report cycle.
- **Not supported by this phase's evidence**: any claim about Codex, Cline, or Gemini CLI
  behavior; any claim about statistical generalization across agents or tasks (`H4` — one
  pilot run on one task family is not evidence of generalization, and this document does
  not claim it is).
- **Partially supported**: `H1` (behavioral divergence) — supported for this one run, this
  one task, this one condition. Not generalized further.
