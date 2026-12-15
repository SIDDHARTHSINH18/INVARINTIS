# Quality checklist

- [x] `python -m pytest tests/ -q` passes (47/47 at last run).
- [x] Existing 23 client tests + 8 existing structure tests untouched and still passing.
- [x] `python scripts/validate_skill.py` passes against `skill/invariantis/`.
- [x] SKILL.md's core workflow does not reference or require the MCP tools.
- [x] Every scenario file has all 14 required fields (enforced by `test_scenarios.py`).
- [x] Status vocabulary used consistently between SKILL.md and `methodology.md`
      (enforced by `test_methodology.py`).
- [x] No secret-shaped placeholders in templates (enforced by `test_reporting.py`).
- [x] Research claims traced to a specific source line/section, not asserted generically
      (`RESEARCH_MAPPING.md`).
- [ ] Independent code review completed — see `docs/TASK_TRACKER.md` for verdict.
- [ ] Live test inside an actual coding-assistant session — not done, no environment
      available; disclosed, not hidden.
- [ ] Live test against the real MIRAGE/INVARIANTIS engine — out of scope for this repo
      entirely (engine lives at `C:\Mirage`, a different project).
