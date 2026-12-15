# Skill installation audit — every INVARIANTIS copy on this PC

## Canonical source
`C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1\skill\invariantis\` — the only
copy ever edited by this project's work. All other copies are either installs of it or
unrelated prior artifacts.

## Every copy found, with SHA-256 of `SKILL.md`
| Location | SHA-256 of `SKILL.md` | Relationship to canonical | Platform recognizes it? |
|---|---|---|---|
| `skill/invariantis/SKILL.md` (canonical) | `bbdc30c8a2fc45fab64c47d8bbc8919e2c9c6008656ed3cdca852794e9af4360` | — | — |
| `~/.claude/skills/invariantis/SKILL.md` | `bbdc30c8a2fc45fab64c47d8bbc8919e2c9c6008656ed3cdca852794e9af4360` | **Identical** (installed Phase 3, re-synced Phase 5) | **Yes** — confirmed live via the `Skill` tool in this and prior sessions |
| `~/.codex/skills/invariantis/SKILL.md` | `bbdc30c8a2fc45fab64c47d8bbc8919e2c9c6008656ed3cdca852794e9af4360` | **Identical** (installed Phase 4, re-synced Phase 5) | Discovery path confirmed by direct inspection; execution untested (quota) |
| `C:\Users\SV\AppData\Local\Cline\skills\invariantis\SKILL.md` | `89a96bbe704b1e0a6118eee8fb157630c212edc3d14d46984561107f17b30b7a` | **Different — an old, pre-Phase-2 copy.** This hash matches the *original* MCP-client-era SKILL.md recorded in this repo's `MANIFEST.sha256.json` from before any of this project's phases, not the current agent-independent rewrite. | Unknown — no Cline application was found installed on this PC (see `docs/PC_AGENT_DISCOVERY.md`), so there is nothing to recognize it |
| `C:\Users\SV\AppData\Local\Cline\skills\SKILL.md` (top-level, not under `invariantis/`) | same `89a96bb...` content | Same stale copy, duplicated at a different path | Same — no app found to use it |
| `C:\Users\SV\AppData\Local\Cline\skills\test\` | (not INVARIANTIS; a differently-named entry, not inspected further — out of scope for this skill's audit) | n/a | n/a |

## What this means
- The Claude Code and Codex installs are genuine, current, and verified byte-identical to
  canonical — nothing to fix.
- The `AppData\Local\Cline\...` directory is **not** touched or overwritten by this phase.
  Per this phase's explicit instruction ("do not overwrite a different skill without
  inspecting it first" and "do not assume an application is installed merely because its
  directory exists"): it was inspected, found to be a stale pre-Phase-2 copy, and found to
  belong to no verified installed application. Overwriting or "fixing" it would mean
  writing into another product's user-data directory on the strength of a guess about
  what put it there — not done. It is reported here, not modified.
- No other INVARIANTIS skill copies were found anywhere else on the PC (see the discovery
  commands in `docs/PC_AGENT_DISCOVERY.md` — same search covered `.agents`, broader
  `AppData`, and `.codex`/`.claude` trees).

## Consistency check (this phase)
Re-ran `diff -rq skill/invariantis ~/.claude/skills/invariantis` and
`diff -rq skill/invariantis ~/.codex/skills/invariantis` — both clean (byte-identical,
all 17 files), confirming Phase 5's re-sync is still intact and nothing has drifted.
