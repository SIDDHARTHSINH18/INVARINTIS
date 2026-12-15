# PHASE3_PRE_PUBLICATION_SECURITY_SWEEP.md

Independent pre-publication review for the first public release of INVARIANTIS. Read-only;
no files modified.

## 1. MUST FIX — stray personal-investigation files at repo root

Six files at the repo root are **not INVARIANTIS project documentation**. They are leftover
artifacts from an unrelated personal task (auditing the maintainer's own machine / GitHub
history) and must not ship in the public repo:

- `GITHUB_CONTRIBUTION_RECOVERY_PLAN.md` — contains the maintainer's real personal email
  address `siddharthsinhjvaghela@gmail.com` (line 12), GitHub username `SIDDHARTHSINH18`,
  and an inventory of unrelated private repos/projects (MeritOS/AI LISTER, QResolve,
  ENMA-LM, WhitePolar, Qfix) with their local paths and push status.
- `PROJECT_GIT_RECOVERY_REPORT.md` — same unrelated repo inventory, with local absolute
  paths (`C:\Users\SV\Downloads\AI LISTER`, `C:\Users\SV\Downloads\QResolve`, `C:\Mirage`,
  `C:\Whitepolar\work\wp-v1.0.7-src`, `C:\Users\SV\Downloads\Qfix`, etc.) and GitHub
  repo URLs for those unrelated projects.
- `MASTER_PROJECT_HISTORICAL_INVESTIGATION.md` (207 lines)
- `PROJECT_EVIDENCE_MATRIX.md` (46 lines)
- `JUNE_2024_DECEMBER_2026_ENGINEERING_TIMELINE.md` (91 lines)
- `INVARIANTIS_PHASE_2_AUDIT_REPORT.md` (189 lines) — also references the same
  unrelated-repo material.

**Recommendation: delete all six from the published tree before going public.** None of
them describe INVARIANTIS itself in a way `docs/` or `audit/` doesn't already cover; they
read as the maintainer's personal investigation notes that got left in this folder.

(Note: the maintainer's real name "Siddharthsinh Vaghela" is already intentionally public
in `BETA_NOTICE.txt`'s copyright line — that one is fine and not flagged. The email address
and the unrelated-repo inventory are not already disclosed anywhere else and are the actual
problem.)

## 2. Lower-severity: maintainer's local username in audit/docs paths

`audit/COMPATIBILITY_REPORT.md` (lines 69-70, 97, 99, 181), `docs/PC_AGENT_DISCOVERY.md`
(line 12), `audit/PROJECT_DISCOVERY.md` (line 81), `audit/KNOWN_ISSUES.md` (line 44), and
`skill/invariantis/references/research-foundation.md` contain real absolute paths under
`C:\Users\SV\...` and `C:\Mirage` from the maintainer's actual machine (e.g.
`C:\Users\SV\Downloads\MIRAGE_Research_Paper_v3.pdf`, `C:\Users\SV\.local\bin\claude.exe`).
These are much lower risk than §1 (just a short username, no email/full inventory, and
they're presented as provenance notes for compatibility testing, not secrets) — I'm not
recommending blocking on these, but flagging them so the maintainer can decide whether to
genericize the username. No action needed unless the maintainer wants extra caution.

## 3. Credentials / API keys / tokens — none found

Searched the full tree (`.py`, `.md`, `.json`, `.yaml`, `.yml`, `.txt`) for API-key-shaped
strings, AWS-style keys, bearer tokens, and `password=`/`secret=` literals. No hits. The
only "token" references are the documented `INVARIANTIS_TOKEN` / `INVARIANTIS_TOKEN_FILE`
env-var mechanism in `invariantis_mcp/server.py` — no example or placeholder value is
hard-coded anywhere, including `mcp_config.example.json` (confirmed it only has placeholder
structure, no real value).

## 4. Emails — only the one flagged in §1

Full-tree email regex scan found exactly one email address in the whole repo
(`siddharthsinhjvaghela@gmail.com`, `GITHUB_CONTRIBUTION_RECOVERY_PLAN.md:12`, covered
above). No other email addresses anywhere in `audit/`, `docs/`, `skill/`, `tests/`, or the
generated benchmark/demo artifacts.

## 5. `.gitignore` — does not exist; must be created before publishing

No `.gitignore` file exists anywhere in the repo. Generated/disposable directories that
currently sit in the working tree and should be excluded:

- `__pycache__/` — present at `./.pytest_cache`-adjacent locations:
  `invariantis_mcp/__pycache__/`, `skill/invariantis/tools/__pycache__/`,
  `audit/phase3_demo_app/src/tasktracker/__pycache__/`
- `.pytest_cache/` — present at `./.pytest_cache`, `audit/demo_project/.pytest_cache`,
  `audit/phase3_demo_app/.pytest_cache`
- Recommend standard Python ignores generally: `*.pyc`, `*.pyo`, `.pytest_cache/`,
  `__pycache__/`, `*.egg-info/`, `.venv/`/`venv/`, `.DS_Store`, `Thumbs.db` — none of the
  latter were found present, but they're worth ignoring proactively since this is a public
  Python repo that will get outside contributors.
- Did NOT find a `.env` file or similar secrets file anywhere — none to ignore, none to
  worry about already being tracked.

(Per instructions, I have not created a `.gitignore` myself — this is the orchestrator's
list to act on.)

## 6. `invariantis_mcp/server.py` + `schemas.py` — token handling traced, clean

Traced every use of `token` in `server.py`:
- Line 62-71 (`_config()`): read from `INVARIANTIS_TOKEN` env var or
  `INVARIANTIS_TOKEN_FILE`, held only in a local variable.
- Line 78 (`_request()`): used once, to build the `Authorization: Bearer {token}` header
  sent to the service — never concatenated into a log message, print statement, exception
  message, or returned value.
- Error paths (lines 90-99, `HTTPError`/`URLError`/`OSError`/`JSONDecodeError` handlers):
  all raise `ToolError` with static/hinted messages (e.g. "Access denied: token missing,
  invalid or revoked...") — none interpolate `token`, `headers`, or the raw request object.
- `_render_list`/`_render_run`/`_render_report` (lines 112-149) and the JSON-RPC response
  construction (lines 225-229) only ever touch `out` (the service's JSON response body) and
  pre-built text — the token variable is out of scope by the time any
  report/evidence/response content is assembled, so it cannot leak into a report file via
  this code path either.
- `schemas.py`: grepped for `token`/`print`/`log` — zero matches. It only validates JSON
  shapes; it never sees or handles the token at all.

No logging statement (`print`, `logging.*`, `sys.stderr.write`, etc.) touches the token
anywhere in this file. Clean.

## 7. Spot-checked 3 claims from the existing security reports — all confirmed

Re-ran rather than trusted `audit/SECURITY_TEST_REPORT.md` and
`audit/phase2_findings_security_adversarial.md`:

1. **"No shell-injection surface — zero `subprocess`/`os.system` calls anywhere in
   `tools/`."** Re-grepped `skill/invariantis/tools/` for `subprocess` and `os.system`:
   zero matches. Confirmed.
2. **"`build-evidence --target-path <a directory>` no longer raises an uncaught
   exception; returns the documented clean-error contract."** Ran
   `python -m skill.invariantis.tools.cli build-evidence --run-id r1 --scenario-id s1
   --stage baseline --target-path .` directly (`.` is a directory) — got a clean JSON
   object with `evidence_integrity: "UNVERIFIED"` / `execution_status: "NOT_TESTED"` and
   exit code 0, no traceback. Confirmed, matches the reported fix.
3. **"`python -m pytest tests/ -q` → 87 passed."** Re-ran it: got **89 passed**, not 87.
   Not a security issue, but the report's number is stale (two tests were evidently added
   after that report was written — `CLAUDE.md` itself has since been updated to say "89
   passing as of the public-release prep phase," confirming this is just a doc staleness
   issue, not a regression or a hidden failure). Recommend the orchestrator reconcile the
   "87" in `audit/SECURITY_TEST_REPORT.md` to 89, or note it's as-of an earlier commit, so
   a public reader isn't confused by the mismatch with `CLAUDE.md`.

## 8. Exploit-like / destructive-command content — none found

Searched for working-exploit-shaped content and destructive command examples (`rm -rf /`,
`DROP TABLE`, `shutil.rmtree` on an absolute root, fork bombs, `eval`/`exec` with
attacker-controlled input, etc.) across `.py` and `.md` files repo-wide, including
`audit/benchmark_dataset/`, `audit/phase3_demo_app/`, and `audit/demo_project/`. No matches.
The adversarial-test descriptions in `audit/phase2_findings_security_adversarial.md` and
`audit/SECURITY_TEST_REPORT.md` describe test *categories* (malicious paths, symlink swaps,
tampered JSON fields, control characters) without embedding a verbatim working payload —
these read as safe to publish as-is.

## Summary

**Must fix before publishing:** delete the six stray personal-investigation files listed in
§1 (headlined by the real personal email in `GITHUB_CONTRIBUTION_RECOVERY_PLAN.md`), and
add a `.gitignore` covering `__pycache__/`, `.pytest_cache/`, and standard Python ignores
(§5 — list provided for the orchestrator to apply).

**Cleared:** no API keys/tokens/passwords found anywhere; no other email addresses beyond
the one in §1; `invariantis_mcp/server.py`/`schemas.py` never log, print, or persist the
access token (traced in full, §6); three spot-checked security-report claims all
independently reproduced as true (§7), with one harmless stale test-count number noted; no
exploit-shaped or destructive-command content anywhere in the tree (§8); the maintainer's
local-username paths under `C:\Users\SV\...` (§2) are low-risk provenance notes, flagged
but not blocking.
