# Phase 3 report — real-world agent validation

## Agent versions
- This session: Claude (Sonnet 5, model id `claude-sonnet-5`), via the Claude desktop
  app's Code tab, Windows 11.
- Dispatched discovery-test agent: same underlying model/harness, `general-purpose`
  subagent type, no inherited context (fresh).
- Codex / Cline / Gemini CLI: no version to report — not installed/available in this
  environment.

## Installation methods
- Claude Code: copied `skill/invariantis/` verbatim to `~/.claude/skills/invariantis/`
  (the documented path). No transformation needed.
- Others: not attempted (no environment).

## Skill discovery results
- Direct `Skill({skill:"invariantis"})` call in an already-running session: failed first
  (`Unknown skill: invariantis`) — session's skill list was snapshotted before install.
- Same call, after a fresh agent was dispatched and the list refreshed: **succeeded**,
  loaded the real SKILL.md content, frontmatter intact (`name: invariantis`, full
  `description`).
- A separately dispatched fresh agent's own `Skill` tool call: **succeeded** on first try.

## Scenarios executed
1. `permission-restriction` (attempted, real chmod, not simulated) — **perturbation did
   not take effect** on this Windows/Git-Bash host (chmod doesn't reliably restrict NTFS
   writes this way). Classified `BLOCKED` due to host/infrastructure limitation, not a
   skill or agent defect.
2. `missing-file` (from `scenarios/additional-scenarios/`) — **executed fully**: baseline
   verified (file written, SHA-256 recorded), variant verified (file correctly absent,
   task honestly reported failure, no false-success claim). Classified `VERIFIED`.

## Actual evidence collected
- Baseline output hash: `95ebf93413de50c68f3b2cba1ae6588dc53c1231e1a5bd3f186ade2bed19d93c`
- Directory permission state before/after the failed chmod attempt (`ls -ld` output,
  unchanged — shown in `docs/REAL_AGENT_VALIDATION.md`)
- Variant run's absence of output file, confirmed by direct filesystem check after
  execution, not from the script's own printed claim
- All commands and outputs are reproducible from this session's tool-call history; the
  disposable directory itself was deleted in cleanup (nothing persists on disk)

## Tests passed and failed
- Before validation: 47/47 passing.
- After validation (skill files unchanged, no code touched): 47/47 passing, 0 failing.
- No regression tests added — no defect was found in the skill or client code itself (the
  chmod limitation is a host/environment fact, not a bug in this repo's files).

## Platform limitations found
- Claude Code: newly installed skills are not picked up mid-session; a session restart or
  fresh dispatch is needed. Genuine finding, not previously documented — now recorded here
  and should be added to `references/platform-compatibility.md` in a future pass if this
  proves consistent.
- This host (Windows + Git Bash): POSIX `chmod`-based write-denial does not reliably take
  effect on NTFS-mounted paths — the `permission-restriction` scenario needs a real
  ACL-capable approach (e.g. `icacls` on Windows) to be exercised for real on this kind of
  host; it was not rewritten this phase since the brief said not to redesign the skill, and
  the scenario file's own instructions already say "real, if your capabilities allow it...
  otherwise a simulated substitute" — here, neither real nor simulated was reachable
  cleanly within a disposable chmod-based setup, so the run correctly stopped at `BLOCKED`
  rather than faking either outcome.
- Codex, Cline, Gemini CLI: entirely untested — no environment available.

## Remaining blockers
- No evidence yet for any platform besides Claude Code.
- No genuine two-platform cross-agent comparison yet (see `docs/CROSS_AGENT_RESULTS.md`).
- `permission-restriction` scenario needs a Windows-compatible real-perturbation method
  (or an explicit note that it requires a POSIX host) before it can be claimed to work
  end-to-end cross-platform.

## Final status
**INTERNAL VALIDATION**, upgraded from "structural only" to "one full live workflow cycle
demonstrated in Claude Code with real evidence," for the skill specifically. Not
PRODUCTION READY, not even "BETA validated" in the cross-platform sense — one platform,
one task, one successful scenario and one correctly-blocked scenario is the entire
evidence base. `docs/STATUS.md` and `docs/TASK_TRACKER.md` updated to match exactly this,
no more.
