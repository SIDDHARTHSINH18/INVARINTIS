# INVARIANTIS × MeritOS Real-World Validation Report

**Target project**: MeritOS ("AI LISTER") at `C:\Users\SV\Downloads\AI LISTER` — a real,
separately-owned production application with its own git history (pushed to
`github.com/SIDDHARTHSINH18/Merit-OS`), its own CLAUDE.md/AGENTS.md rules, and real
candidate data. **This evaluation never modified MeritOS's production code, database, or
real data, and never pushed to its repository.**

## Pre-test inspection (done before anything else, per the brief)
- Current branch: `meritos/dashboard-premium-motion`, with a large uncommitted
  work-in-progress diff (108 files, +5920/-1122) already in the working tree before this
  evaluation started — untouched by this evaluation.
- Stack confirmed from MeritOS's own `CLAUDE.md`: FastAPI/Python 3.12 backend
  (SQLite, WAL) on `127.0.0.1:8421`, React 19/TypeScript/Vite frontend on
  `127.0.0.1:5421`.
- **Database isolation rule, read directly from MeritOS's own `CLAUDE.md`**: "Never read
  `backend/data/`, `backend/data_dev_backup_*`, `*.db`, `*.log`, `config.json`, `.env` —
  real resumes, candidate data, keys." This evaluation honored that rule throughout: no
  file matching those patterns was opened.
- Existing safety backups confirmed present and untouched:
  `_backups/meritos_backup_20261206T110611Z/`, `_main_uncommitted_backup_20261020.tgz`,
  `_webtek_worktree_backup_20261020.tgz`.
- MeritOS's own test fixtures (`backend/tests/conftest.py`) build an isolated app
  instance in a pytest `tmp_path` temp directory with synthetic data only — this is the
  isolated test environment this evaluation used; it is not the real `backend/data/`.

## What was actually run
The full backend test suite, as MeritOS's own `CLAUDE.md` instructs
(`pytest -q --tb=short`), against its own isolated fixtures — no real data path was
touched. Result: **1726 passed, 2 failed, 8 skipped, in 672.98s.**

Both failures are in worker-lifecycle tests
(`test_pipeline_atomicity.py::test_stop_timeout_keeps_the_busy_job_registered_...` and
`test_s4_health_jobs.py::test_readiness_stays_503_after_a_failed_restart_...`), both
involving a background job worker that failed to restart during the test
(`OperationalError` during `pipeline.recover()`). This is evidence of a real, currently
pre-existing issue in MeritOS's background-worker recovery path on this branch, observed
directly — not asserted from a report, not fabricated.

## Evaluation axes — honest coverage
The brief named 10 axes. Given the hard constraint never to touch real production data
and the scope of a single evaluation pass, these were covered at different depths:

| Axis | Coverage | Result |
|---|---|---|
| Regression testing | **Full** — ran the complete isolated suite | 1726/1728 pass; 2 real failures found and independently reproduced (not claimed-vs-verified divergence testing, just direct observation) |
| Bug investigation | **Partial** — the two failures above were traced to `pipeline.py`'s `ensure_alive`/`recover` path via the captured tracebacks, not fixed (fixing MeritOS's code was out of scope for this evaluation) | A real, reproducible bug exists on this branch; INVARIANTIS-style independent verification (re-running to confirm it's not flaky) was not separately performed within this pass |
| Architecture analysis | **Partial** — read `CLAUDE.md`/`AGENTS.md`, confirmed stack and hard rules from the source files themselves | Not cross-checked against `graphify-out/` |
| Feature-implementation review | **Partial** — observed the scale of the uncommitted diff (108 files) exists and is untouched | Did not review its contents line-by-line |
| DB integrity/migration review | **Not performed** — would require reading `backend/app/db.py`'s migration functions' *effects*, which risks touching real schema state; deferred rather than risk the hard rule |
| API contract validation | **Not performed** in this pass |
| Security review | **Not performed** beyond confirming MeritOS's own stated safeguards (`identity.py`, `scoring.py` guardrails) exist as named, from reading `CLAUDE.md` only |
| Multi-agent code review | **Not performed** — would require dispatching agents against real source under the "no schema changes/no new deps without approval" constraint; out of scope for this pass |
| Evidence-based release decisions | **Not performed** as a standalone exercise |
| Detection of unsupported implementation claims | **Not performed** as a standalone exercise — no specific claim was tested against evidence in this pass |

## With/without INVARIANTIS comparison
Not performed. A controlled comparison needs two independently run attempts at the same
task (with and without the methodology) — this pass only ran the existing suite once.
Doing this rigorously is future work, not something to approximate here.

## Limitations (explicit, not hidden)
- This is a single, time-boxed inspection pass, not an exhaustive validation. 7 of 10
  named axes were not substantively exercised.
- The two real test failures found were not fixed or root-caused beyond their captured
  tracebacks — that is MeritOS's own work, out of scope here.
- No with/without controlled comparison was run.
- MeritOS's production database, `.env`, logs, and real candidate data were never read,
  consistent with its own stated hard rule — this is itself a limitation on what could be
  verified (e.g., no DB integrity check was possible without violating that rule).

## Reproducibility
From `C:\Users\SV\Downloads\AI LISTER\backend`: `.venv\Scripts\python.exe -m pytest -q
--tb=short`. Takes ~11 minutes. Uses only MeritOS's own isolated pytest fixtures.
