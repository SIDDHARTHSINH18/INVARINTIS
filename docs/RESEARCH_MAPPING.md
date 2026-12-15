# Research → skill mapping

Full detail: `skill/invariantis/references/research-foundation.md`. Summary table:

| MIRAGE/research concept | Source | This skill's version | Honesty note |
|---|---|---|---|
| Paired baseline/variant run | Paper §4.2 ("Stages and pairs"); audit's component map | `methodology.md` single-factor perturbation rule | Carried over directly |
| Claim-blind independent oracle | Paper Fig. 1 ("claim stored; never given to the oracle"); `engine/oracle.py` per audit | `verification-patterns.md` core discipline | Carried over directly — this is the single most important idea preserved |
| False-success flag (FSC_r) | Paper §4.3, eq. 1 | `FALSE_SUCCESS_CLAIM_DETECTED` classification in scenario files | Carried over, renamed for readability |
| Four-stage design (baseline/sham/fault/reversal) | Paper §4.2, Fig. 2 | `execution-workflow.md` stages 5–10 (baseline, variant, optional replay/sham) | Adapted; "sham" and "reversal" made optional here since most hosts can't always re-run a fresh sandboxed instance |
| Four-state release gate | Audit §2 (`engine/analysis.py`) | This skill's status vocabulary (`VERIFIED`/`BLOCKED`/etc.) | **Deliberately NOT carried over as a release-readiness gate** — the audit calls the original gate "semantically incomplete," so this skill's statuses are scoped to "this run," never to "this system may release" |
| RQ1–RQ3 (paper) / H1–H4 (this project's brief) | Paper §1; this task's brief | `methodology.md` hypotheses section | H1–H4 as worded are this project's own framing, not a verbatim quote from the paper — documented as such to avoid misattribution |
| "Cannot show real-agent reliability, statistical significance, or superiority" | Paper abstract | `research-foundation.md`, SKILL.md's opening disclaimer | Carried over as a hard limitation, not softened |
| "No-Go for novel release-assurance contribution" | Audit §1 recommendation | `research-foundation.md` | Carried over verbatim in substance — this skill does not claim to be a release gate |

## What was not mapped
`MIRAGE_Volume_2_Research_Paper.pdf` was located but not read in this pass (time-boxed;
see `research-foundation.md`'s provenance note). If it contains methodology not already in
`MIRAGE_Research_Paper_v3` or the code audit, this mapping should be revisited.
