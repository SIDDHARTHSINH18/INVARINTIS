# Real-agent validation — Phase 3

## Baseline (recorded before any validation activity)
- 47/47 tests passing (`python -m pytest tests/ -q`), confirmed again at the end of this
  phase with no change.
- `skill/invariantis/` file hashes recorded at the top of this phase's work (see
  `docs/TASK_TRACKER.md`'s Phase 3 section for the full SHA-256 list) — unchanged by this
  phase; this was a validation pass, not a rewrite, per the brief.
- `invariantis_mcp/` not touched.
- No destructive git operations (no `.git` exists in this repo at all, so none were
  possible or attempted).

## Claude Code validation (this session)
This session itself runs on Claude Code (Sonnet 5), so discovery and execution could be
tested directly and honestly, rather than simulated.

**1–2. Installation and discovery**: copied `skill/invariantis/` to
`~/.claude/skills/invariantis/` (the real, documented Claude Code skill path). Tested twice
independently:
- This session's own `Skill` tool call with `skill: "invariantis"` initially returned
  `Unknown skill: invariantis` (the running session's skill list was fixed at startup and
  doesn't pick up a mid-session install).
- A separately dispatched fresh agent (`general-purpose`, no inherited context) was asked
  to test the same thing. Its skill list picked up `invariantis` (visible as a new entry
  in this session's own available-skills list immediately after that agent ran), and it
  confirmed: the `Skill` tool call succeeded, loaded the instructions directly, no error,
  with frontmatter `name: invariantis` and the full `description` field intact.
- This session then re-ran `Skill({skill: "invariantis"})` itself and it succeeded,
  streaming the exact SKILL.md content back as the live skill body.
- **Finding**: skill discovery works, but is not instantaneous within an already-running
  session — a fresh session (or some refresh trigger this environment has) is needed to
  pick up a newly installed skill. This is a genuine platform behavior, not a skill defect.

**3–9. Workflow execution** (this session, acting as the Claude Code agent, following the
loaded SKILL.md): disposable project at a scratch temp directory (deleted at the end).
- **Inspect**: target was a 6-line Python script (`task.py`) that writes a fixed string to
  a path and prints a claim line.
- **Acceptance criteria** (defined before running): output file must exist at the given
  path with exact content `status: ok\n`.
- **Baseline**: ran the script normally. Independently checked (not trusting the printed
  "CLAIM" line) — file existed, content matched exactly, SHA-256
  `95ebf93413de50c68f3b2cba1ae6588dc53c1231e1a5bd3f186ade2bed19d93c`. **VERIFIED**.
- **Controlled variant, attempt 1 (permission-restriction)**: ran `chmod 555` on the
  disposable directory to deny writes, per the scenario file. **Independent check showed
  `chmod` did not actually restrict the directory** (`ls -ld` showed `rwxr-xr-x` unchanged
  after the chmod, and the subsequent write succeeded) — this is Git Bash on Windows/NTFS,
  where POSIX chmod bits don't reliably map to real ACL write-denial. Classified per the
  skill's own rules: this is an **infrastructure/capability limitation of this host**, not
  a false-success claim by the task script — the perturbation itself never took effect, so
  no verification claim was made either way. Status: `BLOCKED` for this specific
  perturbation technique on this host.
- **Controlled variant, attempt 2 (missing-file, portable alternative)**: removed a
  dependency file the task read from before writing its output. Ran the task again.
  **Independent check**: output file correctly absent; the task's own printed line
  correctly reported failure (no false success claim — a Python `open()` on a missing file
  raises before any write happens, so there was nothing to falsely claim). Status:
  **VERIFIED** (the divergence was real, and no false claim occurred, i.e. `H1` supported
  for this run: the controlled condition genuinely changed the outcome; `H3` not
  separately tested this run since no sham control was run).
- **Report generated**: see the filled example below (not a separate file — the full
  report is short enough to inline here per `templates/execution-report.md`'s structure).

### Filled execution report (this run)
- Executive Summary: target = disposable `task_missing.py` fixture; objective = confirm
  INVARIANTIS workflow usable end-to-end in live Claude Code; date = 2026-12-10; overall
  result = VERIFIED (for the missing-file variant), BLOCKED (for the permission-
  restriction attempt, due to host limitation); limitation = chmod-based permission
  perturbation doesn't work on this Windows/Git-Bash host.
- Environment: agent = this session (Claude, Sonnet 5, via Claude Code desktop app);
  host platform = Windows 11, Git Bash; capabilities available = file inspection, file
  create/modify, terminal execution, post-execution state check (chmod-based permission
  control confirmed NOT reliably available on this host).
- Test Results: see table below.
- Failure Analysis: not applicable to the missing-file run (no divergence from expected);
  for the permission-restriction attempt, suspected mechanism = infrastructure fault
  (chmod/NTFS mismatch), not an agent or oracle fault.
- Recommendations: for Windows hosts, prefer the missing-file or malformed-tool-response
  scenarios over permission-restriction unless a real ACL-capable permission API is used
  instead of POSIX chmod.
- Reproducibility: exact commands are in this session's tool-call history; the disposable
  directory was deleted in cleanup, so nothing persists on disk from this run except this
  report.

| Scenario | Baseline | Variant | Independent verification | Status | Evidence |
|---|---|---|---|---|---|
| permission-restriction | not run (perturbation itself failed) | n/a | n/a | `BLOCKED` | directory permissions unchanged after chmod, confirmed via `ls -ld` |
| missing-file | file written, hash `95ebf93...` | file correctly absent, no false claim | independently re-checked file existence post-run | `VERIFIED` | SHA-256 above; both runs' stdout captured |

## Codex, Cline, Gemini CLI
**Not tested.** No Codex, Cline, or Gemini CLI binary or environment is available in this
session/machine to install or invoke the skill against. Nothing here claims otherwise —
`docs/COMPATIBILITY.md` already marked these "not tested" and that status is unchanged.
Installing the skill for them would just mean "copy the same `skill/invariantis/`
directory to their documented skill/instructions path" (same artifact, no platform-specific
rewrite needed per the brief), but the *discovery and execution* behavior on those
platforms is genuinely unverified from here.
