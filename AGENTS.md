# MIRAGE Agent Contract (mandatory)

## Start of every session
1. Read `docs/PROJECT_STATE.md` and `docs/DECISIONS.md`.
2. Read `docs/PRD.md` and only the specific relevant sections of `docs/TRD.md` / `docs/ARCHITECTURE.md`.
3. Inspect actual repository and `git status` before changes. If Git is absent, report it; do not assume a clean baseline.
4. State task scope, files to touch, and acceptance checks concisely.

## Non-negotiable rules
- Never modify or delete existing root research PDFs/PPTXs.
- No Git push, deployment, production integration, or destructive cleanup without explicit approval.
- No live credentials, production side effects, unrestricted code execution, or unapproved outbound network calls.
- Default to standard-library Python plus pytest only when dependencies are approved; never install silently.
- Use deterministic fixtures, independent outcome oracles, typed/validated inputs, timeouts, and bounded logs.
- Record model/provider/version/settings and missing information; never claim perfect deterministic replay.
- Differentiate infrastructure faults, agent decisions, oracle errors, and unresolved causes.
- No claims of causation without controlled intervention and negative controls.
- Never invent tests, benchmark results, source evidence, or completed features.
- Fail closed on unknown or unsafe perturbations; secrets are redacted before evidence is persisted.
- Keep changes small; run focused checks, then wider checks when feasible.

## Token discipline
- Do not reread every document each turn; `PROJECT_STATE.md` is the compact handoff.
- Summarize command results, preserve exact failed commands and traceback location.
- Update `PROJECT_STATE.md` and `CHANGELOG.md` at the end of every meaningful checkpoint.
- Ask for clarification only when a decision affects safety, architecture, or scientific validity.

## Handoff format
**Implemented:** paths and behavior. **Verified:** exact commands/results. **Not verified:** limitations. **Next:** one bounded task. **Files changed:** list. **Risks:** unresolved issues.
