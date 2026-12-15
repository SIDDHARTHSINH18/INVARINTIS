# INSTALLATION_VALIDATION_REPORT.md — Phase 2

Source: Agent 6 (Installation/Portability audit), a `general-purpose` subagent that
performed a real clean-install simulation in a disposable temp directory (copying only
`skill/invariantis/`, no `invariantis_mcp/`/`tests/`/`scripts/`). Full agent output:
`audit/phase2_findings_installation_portability.md`. Scratch copy left at
`...\Temp\claude\...\invariantis_clean_install\invariantis` (safe to delete — contains only
the copied skill tree + test artifacts, no repo files were modified).

## Per-item results

| # | Check | Result |
|---|---|---|
| 1 | Copy `skill/invariantis/` only (no mcp/tests/scripts) | PASS |
| 2 | Installed copy can self-validate structure | **FAIL by design** — see below |
| 3 | `python -m tools.cli --help` with nothing else present | PASS (`python -I -m tools.cli` fails since `-I` drops cwd from `sys.path`; plain `python -m tools.cli` works) |
| 4 | Full build-evidence→verify-evidence→compare→decide cycle from the copy | PASS, identical output to repo-dev |
| 5 | Absolute paths | `tools/*.py` clean; `references/research-foundation.md` still has 3 previously-flagged local machine paths — privacy nit, not a functional break |
| 6 | Minimum Python version | **3.7+**, not 3.9/3.10 (see below) |
| 7 | Stdlib-only | Confirmed — zero third-party imports across `tools/*.py` |
| 8 | Windows compatibility | PASS — all paths via `pathlib`, tested with a real backslash absolute path, no POSIX-only calls found |
| 9 | Portable invocation | PASS — identical `python -m tools.cli ...` command works for both repo-dev and simulated-installed layout |
| 10 | MCP-independent execution | PASS — zero errors with `invariantis_mcp` completely absent; only textual/optional mentions found via grep |
| 11 | Compatible-agent execution (Codex/Cline/Gemini CLI) | **NOT TESTED** — no real access to those agents on this machine; only Claude Code verified |

## Item 2 — not a defect, now documented
`scripts/validate_skill.py` lives outside `skill/invariantis/` (in the repo root's
`scripts/`), so an installed copy of just the skill folder can never self-validate its own
structure with it — validation always requires the full repo checkout. This is architecture
as designed (`validate_skill.py` is a repo-dev convenience, not part of the installable
unit), not a bug to fix by duplicating the validator inside the skill folder (that would
create a second copy to keep in sync and risk drift). **Documented** this phase in
`docs/INSTALLATION.md` step 5, so an installer isn't left guessing why validation "fails."

## Item 6 — now documented inside the installable unit
Every `tools/*.py` file uses `from __future__ import annotations`, so the PEP 604 `X | Y`
type hints appearing in `cli.py`/`decision.py`/`evidence.py` are annotation-position only
(never evaluated at runtime) and don't raise the actual floor above 3.7. This could not be
empirically tested on a real Python 3.7 interpreter (only 3.14.7 was available) — reasoned
from syntax, not measured, and reported honestly as such. It was previously undocumented
inside the installable skill folder itself (only `docs/INSTALLATION.md`, outside the
installable unit, stated a version — 3.9+, stricter than actually needed but not wrong).
**Fixed**: `skill/invariantis/SKILL.md`'s tools section now states "Python 3.7+ ... stdlib
only, no install needed" directly in the installable unit.

## Verdict
The skill installs and runs correctly as a standalone copy, independent of the rest of the
repository and of the MCP client. Two documentation gaps found and closed (self-validation
scope, minimum Python version). Compatibility with agents other than Claude Code remains
genuinely untested — reported as such, not assumed.
