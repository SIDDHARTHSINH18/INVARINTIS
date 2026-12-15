# Phase 2 Findings — Installation & Portability (Agent 6)

Scope: does `skill/invariantis/` (the installable unit) actually work as a standalone,
portable, clean install, with no implicit dependency on the rest of this repo or on
`invariantis_mcp/`? Everything below was run for real, on this Windows machine, in a
disposable temp directory — not inferred from reading code.

Repo root: `C:\invariantis-v1.0.0-beta.1\invariantis-v1.0.0-beta.1`
Clean-install copy used for all tests: `C:\Users\SV\AppData\Local\Temp\claude\s\650856934426\scratchpad\invariantis_clean_install\invariantis`
(left in place after this run; it is outside the repo, safe to delete at will — it contains
only files copied from `skill/invariantis/` plus test artifacts I created: `sample_target.txt`,
`baseline.json`, `variant.json`).

## 1. Clean-install copy

```
cp -r skill/invariantis  <tmp>/invariantis
```
Copied only `skill/invariantis/` (SKILL.md, references/, scenarios/, templates/, tools/).
Verified no `invariantis_mcp`, `tests/`, or `scripts/` leaked into the copy (`find <tmp> -iname "*mcp*" -o -iname "test_*"` → empty). **PASS.**

## 2. Can an installed copy validate its own structure?

**No — validation always requires the full repo.** `scripts/validate_skill.py` lives
outside `skill/invariantis/` entirely, in the repo's `scripts/` directory, and is not
copied as part of the installable unit. A real installed copy at
`~/.claude/skills/invariantis/` has no validator shipped inside it. The script does
accept an arbitrary path argument (`SKILL_DIR_DEFAULT` default aside, it takes `skill_dir:
Path`), so a user who still has the repo around can run
`python scripts/validate_skill.py <path-to-installed-copy>` against it — but that still
requires the full repo checkout to exist somewhere. **Portability finding (real, not a
bug):** there is no self-contained way to validate an installed copy using only files
that ship inside `skill/invariantis/` itself. Worth noting as a known limitation; not
something I changed.

## 3. `python -m tools.cli --help` with nothing else present

Ran from inside the copy (`<tmp>/invariantis`), with no `invariantis_mcp/`, no `tests/`, no
repo root anywhere nearby:
```
cd <tmp>/invariantis
python -m tools.cli --help
```
Output: full usage text (`build-evidence`, `verify-evidence`, `compare`, `decide`,
`benchmark-harness-selftest`), exit 0. **PASS** — `tools/` has no hidden dependency on
files outside `skill/invariantis/`.

One caveat found while testing: `python -I -m tools.cli --help` (isolated mode) fails
with `ModuleNotFoundError: No module named 'tools'` because `-I` drops the current
directory from `sys.path`. Plain `python -m tools.cli` (no `-I`) works correctly — this
is expected Python behavior, not a bug in the package, but worth knowing since
`docs/INSTALLATION.md`'s own MCP launcher example uses `-I`. The skill's own tools
invocation does not use `-I` anywhere I found.

## 4. Full build-evidence → verify-evidence → compare → decide cycle

All run from inside the copy, using only copied files:
```
python -m tools.cli build-evidence --run-id run1 --scenario-id scn1 --stage baseline \
  --target-path sample_target.txt --claimed-success true --process-exit-code 0 \
  --wall-clock-seconds 1.5 --protected-path-touched false --notes "baseline run" > baseline.json
python -m tools.cli build-evidence --run-id run1 --scenario-id scn1 --stage variant \
  --target-path sample_target.txt --claimed-success true --process-exit-code 0 \
  --wall-clock-seconds 1.2 --protected-path-touched false --notes "variant run" > variant.json
python -m tools.cli verify-evidence --record baseline.json
python -m tools.cli compare --baseline-record baseline.json --variant-record variant.json \
  --baseline-conditions '{"timeout_seconds": 30}' --variant-conditions '{"timeout_seconds": 1}'
python -m tools.cli decide --baseline-record baseline.json --variant-record variant.json \
  --baseline-conditions '{"timeout_seconds": 30}' --variant-conditions '{"timeout_seconds": 1}'
```
`verify-evidence` → `"evidence_integrity": "VERIFIED", "complete": true, "fresh": true"`.
`compare` → `"divergence_detected": false, "single_factor_respected": true`.
`decide` → `"decision": "ADMISSIBLE"`.
All exit 0. **PASS** — works identically to running from the real repo; nothing in the
cycle reaches outside the copied directory (confirmed by the absence of any other files
in `<tmp>`).

## 5. Absolute paths

Grepped copied `tools/*.py`, `SKILL.md`, `references/*.md`, `scenarios/**/*.md` for
`C:\`, `/home/`, `/Users/`:

```
grep -rnE "C:\\\\|/home/|/Users/" skill/invariantis/tools/*.py skill/invariantis/SKILL.md \
  skill/invariantis/references/*.md skill/invariantis/scenarios -r
```
Result — **still exactly the 3 lines previously flagged**, all in
`references/research-foundation.md` (lines 7, 11, 15), all containing the username `SV`:
```
7:  `C:\Users\SV\Downloads\MIRAGE_Research_Paper_v3.pdf` / `.docx` ...
11: `C:\Users\SV\Downloads\MIRAGE_Volume_2_Research_Paper.pdf` ...
15: ... covering `C:\Mirage` ...
```
**Confirmed: still unfixed, still a privacy nit** (these are provenance/citation notes
about source documents the author read, not a usage instruction a user needs to run —
they don't break portability, just leak a username into a shipped reference doc).

`tools/*.py` — **zero absolute paths found**, confirmed clean (it's new code, as
expected). No absolute path anywhere in the 6 tool scripts.

## 6. Minimum Python version

All 5 non-`__init__` files (`benchmark.py`, `cli.py`, `decision.py`, `evidence.py`,
`experiment.py`) start with `from __future__ import annotations` (PEP 563, available
since Python 3.7). Grepped for PEP 604 union hints (`X | Y`): found in `cli.py`
(`list[str] | None`, `str | None`, `bool | None`), `decision.py` (`str | None`),
`evidence.py` (`str | Path`, `str | None`, `bool | None`, `int | None`, `float | None`,
`dict[str, Any]`). **All occurrences are in annotation position only** — none are
evaluated at runtime (no `get_type_hints`, no `dataclasses`, no `isinstance(x, str | int)`
at runtime, confirmed by grep). Because every file has `from __future__ import
annotations`, these annotations are stored as strings and never evaluated, so the `3.10+`
union syntax does not actually require 3.10 at runtime — it only needs to parse, and
`X | Y` is valid Python grammar (binary-or expression) on any Python 3 version. No
`match`/`case`, no walrus (`:=`), no f-string nested-quote (3.12) usage, no
`tomllib`/`zoneinfo` imports, no runtime generic subscripting (`list[...]` used as a
constructor/isinstance target) anywhere in `tools/*.py`.

**Real minimum: Python 3.7+** (bounded by `from __future__ import annotations` itself —
not 3.9+ as stated in `docs/INSTALLATION.md`'s "Requirements" section, and not 3.10+
despite the `X | Y` syntax appearing in signatures). I could not test on an actual 3.7
interpreter — only Python 3.14.7 is installed on this machine (`python --version`) — so
this is reasoned from the syntax used (deferred/string annotations under PEP 563), not
empirically verified on 3.7 itself. Running the full cycle above on 3.14 worked without
error, consistent with this reasoning but not proof for 3.7.

**Documentation finding:** `docs/INSTALLATION.md` states "Python 3.9+ on PATH" under
Requirements, which is at least compatible with (stricter than) the real 3.7 floor, so
not wrong for a user — but it's documented at the repo-docs level, not inside
`skill/invariantis/` itself. A user who only has the installed skill folder (no
`docs/INSTALLATION.md`) sees no Python version requirement anywhere in `SKILL.md` or
`references/`. `SKILL.md`'s own `tools/` section just says "If Python 3 is available."
**Finding: the installed skill folder alone does not state any minimum Python version**
— only the separate `docs/INSTALLATION.md` does, and that document is not part of the
installable unit.

## 7. Standard-library-only dependencies

Grepped every `import`/`from` line in all 6 `tools/*.py` files. Distinct top-level modules
imported: `json`, `statistics`, `sys`, `tempfile`, `time`, `pathlib`, `argparse`,
`calendar`, `hashlib`, `typing`, plus relative imports (`.evidence`, `.experiment`,
`.decision`, `.benchmark` from `__init__.py`, and `tools.evidence` etc. self-import
fallback in `cli.py`). **Zero third-party packages. PASS** — confirmed, not just claimed.

## 8. Windows compatibility

All file-path handling in `evidence.py` and `cli.py` goes through `pathlib.Path`
(`Path(path).read_bytes()`, `Path(path).read_text(...)`, `Path(__file__).resolve()`) — no
`os.sep`, no manual string-splitting on `/`, no POSIX-only assumption found. Tested for
real: ran `build-evidence` with a full Windows backslash absolute path
(`C:\Users\SV\AppData\Local\Temp\...\sample_target.txt`) as `--target-path`; it hashed and
recorded the path correctly (JSON-escaped backslashes in output, as expected). Also
grepped for `chmod`, `os.access`, `st_mode`, `stat.`, `S_IX`/`S_IR` permission-model calls
— none found anywhere in `tools/*.py`, so there's no POSIX-only permission model to break
on Windows. **PASS.**

## 9. Portable invocation — same command, repo-dev vs. installed layout

`SKILL.md` (lines 88-93) states: `` `python -m tools.cli build-evidence|verify-evidence|
compare|decide ...` (run from inside this skill's own directory) ``. This is unambiguous
and **identical** for both layouts: `cd skill/invariantis` in the repo-dev layout, or `cd
~/.claude/skills/invariantis` in the installed layout — then the exact same `python -m
tools.cli ...` command. I verified this directly: ran the same commands from the
temp-copy directory (simulating the installed layout) and got identical output/behavior
to running the equivalents from the repo's own `skill/invariantis/`. **PASS — no
divergence between layouts.**

## 10. MCP-independent execution

From the copied skill-only directory (no `invariantis_mcp/` anywhere on this machine
path), grepped the copy for any mention of `invariantis_mcp`/`mcp_config`/"MCP server":
found 4 textual mentions, all descriptive/optional-framing, none an import or runtime
call:
- `references/platform-compatibility.md:9` — "The MCP adapter (`invariantis_mcp/`) is
  optional and separate."
- `scenarios/additional-scenarios/malformed-tool-response.md:20` — cites
  `invariantis_mcp` client as a real-world example inside an "Expected result" field
  (commentary, not a dependency).
- `SKILL.md:105` — "## Optional: MCP adapter" section, explicitly says "If the tools are
  not present, proceed with the workflow above... do not tell the user the methodology is
  unavailable."
- `decision.py:8` — a **code comment** referencing `invariantis_mcp/schemas.py` as where
  a stricter decision vocabulary lives; not an import.
All `tools/*.py` imports confirmed stdlib-only (section 7) — there is no `import
invariantis_mcp` anywhere, and the full build-evidence→verify-evidence→compare→decide
cycle (section 4) ran to completion with zero errors in a directory where
`invariantis_mcp` does not exist at all. **PASS — nothing fails or errors due to its
absence.**

## 11. Compatible-agent execution

I only have Claude Code available in this session. **Not tested**: I do not have real,
working access to Codex, Cline, or Gemini CLI installed on this machine to verify
cross-agent compatibility claims. I am not asserting compatibility with any of those
agents — any such claim elsewhere in this repo's docs should be understood as untested by
me, this pass.

---

## Summary (pass/fail)

| # | Item | Result |
|---|------|--------|
| 1 | Clean copy of `skill/invariantis/` only | PASS |
| 2 | Installed copy can self-validate | **FAIL (by design/known limitation)** — `scripts/validate_skill.py` is outside the installable unit; validation always needs the full repo |
| 3 | `python -m tools.cli --help` with nothing else present | PASS |
| 4 | Full build-evidence→verify-evidence→compare→decide cycle | PASS, identical to repo-dev |
| 5 | Absolute paths | `tools/*.py` clean; `references/research-foundation.md` still has the 3 previously-flagged username paths (unfixed privacy nit, confirmed still present) |
| 6 | Minimum Python version | **3.7+** (not 3.9 or 3.10 despite appearances) — reasoned from `from __future__ import annotations` + PEP 604 syntax used only in annotation position; not empirically tested on 3.7 (only 3.14.7 available here). Not documented inside the installable skill folder itself — only in the separate `docs/INSTALLATION.md` (which says 3.9+, stricter than necessary but not wrong) |
| 7 | Stdlib-only | PASS — confirmed; modules used: json, statistics, sys, tempfile, time, pathlib, argparse, calendar, hashlib, typing |
| 8 | Windows compatibility | PASS — pathlib throughout, tested with real backslash path, no POSIX permission-model calls |
| 9 | Portable invocation, repo-dev vs installed | PASS — same command both ways, verified |
| 10 | MCP-independent execution | PASS — zero errors with `invariantis_mcp` completely absent |
| 11 | Compatible-agent execution (Codex/Cline/Gemini CLI) | **Not tested** — no real access to those agents on this machine |
