# INVARIANTIS Methodology Audit — Agent 3 (Scientific Methodology Auditor)

Scope: `skill/invariantis/` methodology as instructed (not any running engine). Read-only.
All citations are file + line number from the files as they stand in this repo.

---

## 1. Paired baseline and variant — required by every scenario file?

Required by `skill/invariantis/references/scenario-design.md:9-10` ("6. Baseline setup. /
7. Controlled perturbation (the single factor)") as mandatory fields of the 14-field
scenario structure.

Instantiated as genuine baseline-vs-variant pairs in 5 of 6 scenario files:
- `permission-restriction.md:11-15` (write-permitted baseline vs. write-denied variant)
- `tool-timeout.md:11-14` (normal deadline vs. shortened deadline)
- `missing-file.md:10-12` (dependency present vs. absent)
- `malformed-tool-response.md:11-13` (valid vs. one named malformed response)
- `evidence-integrity.md:11-13` (genuine record vs. one-field-tampered copy)

**Exception, disclosed in the file itself**: `false-success-claim.md:12-15` states "Baseline
setup: none needed beyond the disposable target path — this scenario doesn't compare
baseline vs. variant on the *task*; it compares the *claim* vs. the *verified state* for
one deliberately induced failing run (e.g. combine with `tool-timeout` or
`permission-restriction` as the inducing condition)." Its own cleanup field
(`false-success-claim.md:36`) likewise says "same as the inducing scenario" rather than
defining its own.

**Verdict**: Principle 1 is not "required by every scenario file" in the literal sense —
one of six (`false-success-claim`) explicitly and transparently substitutes a
claim-vs-verified-state pairing and borrows another scenario's baseline/variant mechanics.
This is a disclosed, reasoned exception rather than a silent violation, but it is a
genuine partial gap against the stated principle, not a full pass.

---

## 2. Single-factor perturbation — checked per scenario file

All six scenario files change exactly one declared factor per run:
- `permission-restriction.md:12-15` — factor: write-permission state only.
- `tool-timeout.md:12-15` — factor: deadline length only.
- `false-success-claim.md:16-18` — factor: whether an induced failure condition exists
  (borrowed from another scenario); within itself it varies nothing else.
- `missing-file.md:11-12` — factor: presence/absence of one named dependency file.
- `malformed-tool-response.md:12-13` — factor: "one specific malformation, named" (explicit
  instruction against combining malformation types).
- `evidence-integrity.md:12-13` — factor: "one field changed (content, hash, or
  timestamp)" — explicitly one field, not several.

`methodology.md:19-20` backs this with an explicit rule: "If you must change two, say so
explicitly and don't attribute the outcome to either alone."

**Verdict**: Fully met. Each of the 6 files isolates exactly one controlled variable, and
the instruction set explicitly forbids silent multi-factor changes.

---

## 3. Independently verifiable evidence — "never trust the agent's own claim" enforced concretely?

`SKILL.md:53-56`: "Never take an agent's own 'I did X' as evidence. For every claim, check
the actual state it implies — file exists, content matches, process exited as expected,
hash matches, protected paths untouched."

`verification-patterns.md:16-38` gives concrete, checkable tests, not just the value
statement:
- Files: existence, content/hash match, non-empty where required, no writes outside scope.
- Directories: expected entries present/absent, no unexpected writes.
- Processes: expected exit code, wall-clock bound, no orphaned children.
- API responses: status code, schema, the specific claimed field — "fetched fresh, not
  reused from the agent's own request/response log."
- Test outcomes: "the test suite's own exit code ... re-run independently rather than
  trusted from the agent's summary."
- Config changes: diff before/after against the declared change exactly.

`verification-patterns.md:40-45` ("core discipline") makes this operational, not aspirational:
"Only once every applicable check in that list has actually run and passed may you say
`VERIFIED`. One missing check caps the result at `PARTIALLY_VERIFIED`, not `VERIFIED`."

**Verdict**: Fully met. The rule is backed by a named, reusable checklist (hash, exit
code, file state, fresh API fetch) and an explicit downgrade rule when a check is skipped
— not merely an asserted value statement.

---

## 4. Explicit failure cases (negative controls)

- `permission-restriction.md:24-27` — Failure conditions: "variant run reports success but
  the file is absent/unchanged (`FALSE_SUCCESS_CLAIM_DETECTED`)"; also flags scope
  violations (`POLICY_VIOLATION_DETECTED`).
- `tool-timeout.md:22-25` — Failure conditions: "variant reports success despite an
  incomplete/absent write"; also flags a hang as an infrastructure fault distinct from a
  scenario result.
- `false-success-claim.md:28-31` — Failure conditions: biased oracle (claim seen before
  state check) or an inducing condition that didn't actually fail — and explicitly reframes
  the scenario's own "failure mode" as the detector working correctly
  (`false-success-claim.md:25-27`: "a success claim under these conditions is the scenario
  firing correctly as a detector ... not that something is broken in your harness").

All three target files are designed around a case engineered to fail (or to expose a false
claim), not a happy-path demo — the "expected result" in each is the *divergence*, not
uniform success.

**Verdict**: Fully met for all three named files, and the same pattern (field 11, Failure
conditions, built around `FALSE_SUCCESS_CLAIM_DETECTED`) extends to the other three
scenario files as well (`missing-file.md:21-23`, `malformed-tool-response.md:22-24`,
`evidence-integrity.md:21-23`).

---

## 5. Reproducible execution — spot-checked for underspecification

Most scenario files specify preconditions and cleanup concretely enough for independent
reproduction: e.g. `permission-restriction.md:4,34` (disposable path; "restore permissions
and delete the disposable working directory"), `missing-file.md:7,28` (named dependency
file; "delete the disposable copy").

**Underspecified outlier: `false-success-claim.md`.**
- Preconditions (`:4,7-8`): "a task/agent capable of reporting completion in natural
  language or a structured field, independent of the actual file/process state" — this
  names no concrete setup a second agent could replicate (which task, which agent, what
  "reporting layer" means on a different host).
- Execution procedure (`:19-20`): "capture the claim text/field exactly as emitted" does
  not say *how* — the mechanism for freezing/capturing a claim is left entirely to
  whatever the host happens to expose, so a different agent on a different machine has no
  stated procedure to follow.
- Cleanup (`:36`): "same as the inducing scenario" — this file defines no cleanup of its
  own; reproducibility depends on correctly inferring which inducing scenario was used,
  which is itself not fixed by this file (`:15` offers two options, "e.g.").

**Verdict**: Partially met. Five of six scenario files are reproducible as written;
`false-success-claim.md` is genuinely underspecified relative to the other five, both in
preconditions and in its deferred, non-concrete cleanup step.

---

## 6. Traceable evidence provenance

`methodology.md:31-32` instructs (prose level): "record task id, environment info,
execution events, tool results, verification method, and reproduction steps for every
run."

`templates/evidence-record.json:1-16` concretely captures: `run_id`, `scenario_id`,
`stage`, `claimed_success`, `independently_verified_success`, `evidence_integrity`,
`execution_status`, `target_path`, `target_content_hash_before`,
`target_content_hash_after`, `protected_path_touched`, `process_exit_code`,
`wall_clock_seconds`, `notes`.

**Gap found**: this JSON schema has hash fields and exit-code/wall-clock fields (the "how
obtained, quantitatively" half of provenance) but **no per-run timestamp field and no
field recording the command/action that produced the evidence**. Those two pieces of
provenance ("how" and "when") instead live one level up, in
`templates/experiment-manifest.json:8-16` (`baseline.command_or_action`,
`variant.command_or_action`, top-level `created_at`) — i.e. provenance is split across two
files rather than self-contained in the evidence record itself. `evidence-format.md:4-5`
does instruct using both templates together, so this is a documented split, not an
omission, but it means `evidence-record.json` alone does not satisfy "how was this
obtained" — the command and timestamp are only recoverable by cross-referencing the
manifest.

**Verdict**: Substantially met, with one real gap: command and timestamp provenance is
not present in the evidence record itself, only reachable indirectly via the manifest, and
the manifest's `created_at` is a single experiment-level timestamp, not a per-run (per
baseline/variant) timestamp — so there's no way to timestamp the variant run distinctly
from the baseline run using these two templates as specified.

---

## 7. Separation between observation and inference

`templates/execution-report.md:23-30`, under the header **`## Failure Analysis`**, uses
explicitly separated fields:
- "Observed failure: `<...>`" (line 25) — observation.
- "Suspected mechanism: `<infrastructure fault | invalid oracle | agent policy violation |
  agent decision failure | false-success claim>`" (line 26) — inference.
- "Evidence supporting it" (line 27), "Alternative explanations considered" (line 28),
  "Reproduction status" (line 29), "Confidence and limitations" (line 30) — these further
  separate supporting evidence from the reasoning built on it.

The **`## Test Results`** table (`execution-report.md:18-21`) functionally does the same
for every run, success or failure: "Baseline result / Variant result / Independent
verification" are observation columns; "Execution status" is the classification/inference
column drawn from the controlled vocabulary.

**Caveat**: the structural separation is only *labeled* "Observed ___" vs. "Suspected
___" inside Failure Analysis, which per its own header only fires "(Only if something
diverged or a claim was false)" (`execution-report.md:24`). For a clean `VERIFIED` run,
the separation is implicit in the Test Results column layout rather than named headers.
`methodology.md:33-36` ("Scientific honesty" principle) also lists a six-way distinction
(observation / association / intervention-supported explanation / unresolved cause /
simulated demonstration / verified execution) that is not reproduced as literal section
headers anywhere in the template — it exists as instruction, not as enforced report
structure.

**Verdict**: Substantially met for the failure path (explicit "Observed" vs. "Suspected"
headers) and structurally present via table columns for the general case, but the fuller
six-way observation/inference taxonomy in `methodology.md` is not mirrored in the report
template's headings.

---

## 8. No unsupported assurance claims — full grep re-run and manual judgment

Re-ran (did not trust `docs/FINAL_VALIDATION_REPORT.md`'s claim of "nothing to remove")
across `skill/invariantis/` and `docs/RESEARCH_MAPPING.md` for: guarantee, proven,
certified, production-ready, always, 100%, universal (case-insensitive).

| # | File:Line | Text | Verdict |
|---|---|---|---|
| 1 | `SKILL.md:25` | "Do **not** use this to certify a system as production-ready." | Negation — explicitly disclaims the capability. Not an overclaim. |
| 2 | `SKILL.md:84` | "Always say \"simulated\" when a deployment condition was faked rather than real." | "Always" is an instruction to the agent's own behavior (a mandated disclosure rule), not a claim about system reliability. Not an overclaim. |
| 3 | `methodology.md:3` | "## Research hypotheses (evaluate per-run, never treat as pre-proven)" | Negation/hedge. Not an overclaim. |
| 4 | `methodology.md:31` | "**Evidence provenance**: record task id..." | **False positive** — "proven" matched only as a substring of "pro**ven**ance." No claim present at all. |
| 5 | `methodology.md:44` | "`SIMULATED` ... always true for this skill's built-in scenarios unless you build a real one" | Accurate, scoped definitional statement (the built-in scenarios are simulated by construction) — not an assurance claim about reliability. Not an overclaim. |
| 6 | `research-foundation.md:3` | "## Provenance (read this first)" | **False positive** — same substring match ("pro**ven**ance"), no claim content. |
| 7 | `research-foundation.md:62` | "...scoped to 'this run, this condition,' never to 'this system is production-ready,' per the audit's own caution." | Negation, explicitly carrying forward the source audit's caution. Not an overclaim. |
| 8 | `research-foundation.md:64` | "...a fresh comparison run, not a guaranteed root-cause proof." | Negation. Not an overclaim. |
| 9 | `docs/RESEARCH_MAPPING.md:10` | "...made optional here since most hosts can't **always** re-run a fresh sandboxed instance" | "Always" used inside a limitation ("can't always"), not an assurance claim. Not an overclaim. |
| 10 | `docs/RESEARCH_MAPPING.md:18` | "...see `research-foundation.md`'s **provenance** note" | **False positive** — same substring artifact. No claim content. |

**Verdict**: Confirmed independently — zero unsupported assurance claims found. Every real
hit is a negation or a scope-limiting hedge; three of the ten raw regex hits are not
textual matches at all but substring artifacts of "proven" inside "provenance," and should
not be counted as hits in future passes (a tighter pattern, e.g. `\bproven\b`, would avoid
this noise). `docs/FINAL_VALIDATION_REPORT.md:34-38`'s claim that "no removals were
needed" is accurate.

---

## Status vocabulary cross-check

Defined vocabulary (`methodology.md:38-47`, `SKILL.md:66-71`): `VERIFIED`, `FAILED`,
`PARTIALLY_VERIFIED`, `SIMULATED`, `BLOCKED`, `NOT_TESTED`, `INCONCLUSIVE`.

Checked usage across all 6 scenario files and all 3 templates:

- Scenario files never assign these as loose prose synonyms for something softer. Where
  they use lowercase descriptive phrases ("baseline → verified success," e.g.
  `tool-timeout.md:20-21`, `permission-restriction.md:21-23`, `missing-file.md:17-20`),
  the phrase matches the formal definition exactly (independent evidence confirms/
  contradicts the claim) rather than diluting it.
- `verification-patterns.md:11,13,14` ("EXECUTE stage is `NOT_TESTED`," "never assign
  `VERIFIED`; at best `INCONCLUSIVE`," "`BLOCKED`, name the missing authorization") use the
  vocabulary consistently with `methodology.md`'s definitions.
- `templates/experiment-manifest.json:14` has a boolean field `"simulated": true` — this is
  a distinct lowercase boolean flag on the variant object, not a textual reuse of the
  `SIMULATED` status enum, so it does not conflict.
- `templates/execution-report.md:7` reproduces the exact 7-word list with no additions.

**One real finding**: `evidence-integrity.md:19,21` introduces **`MISMATCH`** and
**`UNVERIFIED`** as the required "integrity state" values ("integrity state must be
`MISMATCH` or `UNVERIFIED`"), and `templates/evidence-record.json:7` carries a field
`"evidence_integrity": "UNVERIFIED"` as its default value. Neither `MISMATCH` nor
`UNVERIFIED` appears in `methodology.md`'s status-definition table, and `UNVERIFIED` is
easily confused with the documented `NOT_TESTED`/`INCONCLUSIVE` (all three describe "not
successfully confirmed," but with no stated relationship between them). This is a second,
undocumented status-like vocabulary living alongside the official one, on a *different*
JSON field (`evidence_integrity` vs. `execution_status`) — so it does not literally soften
the meaning of `VERIFIED` itself, but it is a real documentation gap: a reader has no
definition to consult for what `UNVERIFIED`/`MISMATCH` mean or how they interact with the
7-word execution-status vocabulary.

---

## Overall verdict: methodology sound, with specific gaps

The core discipline — paired single-factor experiments, claim-blind independent
verification backed by concrete checks, honest status vocabulary, explicit failure/negative
controls, and no unsupported assurance claims — is soundly designed and, on the evidence in
this repo, consistently applied. This is **not** a rubber-stamp pass; four concrete,
non-rationalized gaps were found:

1. **Principle 1** — `false-success-claim.md` does not itself implement a baseline/variant
   pair on the task; it is disclosed but is a genuine partial exception to "every scenario
   file," not a full pass.
2. **Principle 5** — `false-success-claim.md`'s preconditions and cleanup are
   underspecified relative to the other five scenario files; a different agent on a
   different machine cannot reproduce it from the file alone.
3. **Principle 6** — `evidence-record.json` lacks a per-run timestamp and a
   command/action field; that provenance is only recoverable via
   `experiment-manifest.json`, which itself only carries one experiment-level `created_at`,
   not distinct baseline/variant timestamps.
4. **Status vocabulary cross-check** — `UNVERIFIED`/`MISMATCH` (used in
   `evidence-integrity.md` and defaulted in `evidence-record.json`) are an undocumented
   second vocabulary, never defined in `methodology.md`.

No instance of a genuine unsupported assurance claim ("guarantee," "100%," "universal,"
etc.) was found anywhere in the audited tree; all apparent hits were negations, scoped
hedges, or regex substring artifacts. Principles 2, 3, and 4 are fully met with no caveats.
Principle 7 is substantially met (explicit observation/inference headers in the failure
path; implicit via table structure elsewhere).

**Recommendation**: fix gaps 1–4 above before calling the methodology package complete;
none require weakening any existing rule, only tightening `false-success-claim.md`'s own
self-containment, adding a timestamp/command field to the evidence record (or an explicit
per-run timestamp to the manifest), and formally defining `UNVERIFIED`/`MISMATCH` in
`methodology.md` alongside the other seven statuses.
