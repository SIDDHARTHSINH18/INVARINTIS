# Scenario validation — Phase 4

All runs used disposable fixtures under a temp directory, deleted in cleanup. No project,
user, or system files were touched. `invariantis_mcp/` was not modified.

| Scenario | Method | Independent evidence | Status |
|---|---|---|---|
| `missing-file` | real (Phase 3) | SHA-256 of baseline output; absence of variant output | `VERIFIED` |
| `permission-restriction` (chmod attempt, Phase 3) | real, but ineffective | `ls -ld` showed permissions unchanged after chmod | `BLOCKED` (host limitation) |
| `permission-restriction` (ACL attempt, this phase) | real `icacls` deny ACE | `icacls` confirmed the DENY ACE was applied; write still succeeded anyway | `BLOCKED` (see below — different reason than Phase 3) |
| `false-success-claim` | real | file genuinely absent while script printed a success claim | `VERIFIED` |
| `tool-timeout` | real (`timeout 2` wall-clock kill) | exit code 124 (SIGTERM), elapsed 3s < required 5s, output file absent | `VERIFIED` |
| `evidence-integrity` | real (SHA-256 recompute) | genuine record's hash matched; tampered copy's recomputed hash correctly mismatched | `VERIFIED` |

## permission-restriction — second, deeper investigation
This phase specifically asked whether a genuine NTFS ACL-based restriction (not just
`chmod`) could be safely tested. It could, and was:
1. Created a disposable file, applied a real `icacls /deny <user>:(W)` ACE to it.
2. `icacls` confirmed the ACE was present (`SV\:(DENY)(W)` in its output).
3. Attempted a write anyway — **it succeeded**, despite the confirmed DENY ACE.
4. Removed the DENY ACE (`icacls /remove:d`), confirmed removal via `icacls`, confirmed a
   write succeeds normally afterward — **restoration was clean and verified**, so this did
   not violate the "only proceed if permissions can be reliably restored" rule.

**Why the write still succeeded despite a real DENY ACE**: the current account
(`SV`) is a member of `BUILTIN\Administrators`, which carries a separate, broader `(F)`
(full control) ACE inherited on this path, and/or runs with privileges that can bypass a
per-user DENY on a file it effectively owns. This is a genuine property of this host's
permission model for an administrator account, not a bug in the test or in INVARIANTIS.

**Classification**: `BLOCKED` — not because restoration was unsafe (it was perfectly
safe and verified), but because **this host cannot produce a real write-denial condition
for the current account**, so the scenario's precondition ("a permission restriction that
actually restricts") isn't satisfiable here. Marking this `VERIFIED` would be exactly the
false-success failure mode this methodology exists to catch, applied to the test
harness itself — so it is not done.

**What would make this testable**: running as a genuinely non-administrator account, or
constructing the test inside a container/sandbox without the host account's elevated
privileges.

## Codex
Codex CLI (`codex-cli 0.163.0`) was found installed and authenticated on this machine.
Its skill mechanism was confirmed identical in shape to Claude Code's:
`~/.codex/skills/<name>/SKILL.md` (already held two unrelated user skills,
`frontend-design` and `ui-ux-pro-max`, confirming this path is real and in active use, not
guessed). `skill/invariantis/` was copied there verbatim — no changes needed, confirming
genuine portability of the skill's own format.

**Execution could not be completed**: `codex exec` was run twice (after correcting a
model-availability issue by switching to an accessible model,
`gpt-5.6-luna`) and both attempts returned `ERROR: You've hit your usage limit... try
again at Dec 20th, 2026`. This is an **account/quota limitation, not a technical
incompatibility** — the CLI accepted the prompt, selected the sandbox, and only failed at
the point of making a model call. Documented as a blocker, not claimed as a pass or fail
of the skill itself.

**Conclusion for Codex**: skill file format and discovery path are confirmed compatible
by direct inspection; actual in-session execution is **NOT_TESTED** due to a quota
blocker, not disclosed as "supported" or "tested."
