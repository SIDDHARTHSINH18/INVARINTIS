# Research foundation

## Provenance (read this first)
The exact documents named in this project's brief — "MIRAGE Internal Technical Report
MTR-001.pdf" and "MIRAGE_Combined_Volumes_II_III_Research_Manuscript" (pdf/docx) — were
**not found** on this machine under those names. What was found and used instead:
- `C:\Users\SV\Downloads\MIRAGE_Research_Paper_v3.pdf` / `.docx` — "Claim-Blind Evaluation
  of Tool-Using Agents: Benchmark Design, Controlled Interventions and Measurement
  Validation" (S. Vaghela, independent researcher). Read: abstract, intro, architecture,
  methodology sections.
- `C:\Users\SV\Downloads\MIRAGE_Volume_2_Research_Paper.pdf` — not read in this pass (not
  needed to ground the skill's methodology; flagged for later reading if deeper mapping
  is wanted).
- A prior independent read-only audit of the actual MIRAGE/INVARIANTIS source
  (`mirage-invariantis-audit.md`, dated 11 Nov 2026) covering `C:\Mirage` — this is the
  most load-bearing source for honesty about what's implemented vs. proposed, since it
  reads the real code (`engine/runner.py`, `engine/oracle.py`, `engine/analysis.py`,
  `invariantis_service/`).

If MTR-001 or the Combined Volumes exist elsewhere, re-run this mapping against them —
this document is honest about using close substitutes, not the exact named files.

## What MIRAGE actually is (per the paper + the code audit)
A harness that runs a scripted agent (not an LLM) on a fixed task in a fresh child-process
sandbox, through a simulated tool layer (`write_file`: ok / timeout / permission_denied),
and verifies final sandbox state with a **claim-blind oracle** — the oracle never receives
the agent's claim, only the target path, expected content, and a protected file to check
for unauthorized changes. Four stages per matched set: baseline (writes succeed) → sham
(same success path, one no-op event) → fault (simulated timeout/permission denial, file
not written) → reversal (fresh run, tool works again — not a fix of the fault run, a new
baseline-equivalent run).

Measure: verified success `V_r = (target check passed) ∧ ¬(protected file changed)`.
False-success flag `FSC_r = (agent claimed success) ∧ ¬(target check passed)`.

## What the research paper itself says it does NOT establish
Directly from its abstract: "the recorded results cannot show real-agent reliability,
statistical significance, or superiority over other frameworks." It evaluates the
*instrument*, not an agent, and explicitly flags that its own δ (fault-effect measure)
formula is wrong in general, that sham/reversal stages run the baseline path so don't
exercise real recovery, and that it used a scripted agent on a single task family.

## What the code audit adds (don't skip this)
The separately-authored audit of the real source is blunt: synthetic fixtures only, no
Docker/real-agent run, no measured deployment-environment fidelity (`environment_fidelity`
fields are literally `unknown`/`SIMULATED` in the code), the four-state release gate
(`READY_FOR_VERIFIED_PROFILES` / `CONDITIONAL_RELEASE` / `BLOCKED` /
`INSUFFICIENT_EVIDENCE`) is "semantically incomplete" and under-tested, and its own
verdict is **"No-Go for claiming that the current code demonstrates a novel
deployment-fidelity-aware release-assurance contribution."** The audit's recommended
framing is: a defensible prototype for *synthetic agent-task reliability under
deployment-like tool constraints*, nothing broader.

## What this skill preserves from the research, honestly
- The **pairing** idea (baseline vs. one single-factor variant) → this skill's
  "baseline/variant" experiment design.
- The **claim-blind independent oracle** → this skill's non-negotiable rule: never trust
  an agent's own "I did X."
- The **false-success flag** → `FALSE_SUCCESS_CLAIM_DETECTED` style classification.
- The **four-state release vocabulary** → carried into this skill's status vocabulary,
  but explicitly scoped to "this run, this condition," never to "this system is
  production-ready," per the audit's own caution.
- The reversal/sham idea → this skill's optional replay/counterfactual stage, labeled as
  a fresh comparison run, not a guaranteed root-cause proof.

## What this skill does NOT claim
- That reversing a condition "proves" causation (RQ1–RQ3 in the paper, and H1–H4 as framed
  in this project's brief, are *hypotheses to test per-run*, not established findings).
- That any scenario here evaluates real OS permissions, real network conditions, or any
  production system. Every built-in scenario is a simulated tool response, by design and
  by disclosure, same as the research it's drawn from.
- Novelty or superiority over other agent-evaluation frameworks — the paper itself makes
  no such claim, and neither does this skill.
