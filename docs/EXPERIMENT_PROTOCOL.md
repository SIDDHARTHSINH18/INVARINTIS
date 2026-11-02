# MRG-001 — Preregisterable Experimental Protocol
**Status:** Draft; must freeze before confirmatory data collection.

## Research question
Does paired, controlled deployment-condition testing with independent final-state oracles discover more reproducible deployment-induced failures than baseline tests under comparable resource budgets?

## Initial design
Agent: deterministic synthetic tool-using fixture. Conditions: A baseline, B tool timeout, C write permission denied. Repeat each task-condition combination, reset state, and randomize order where feasible. Initial synthetic checks establish engineering correctness only; they do not validate real-world effectiveness.

## Outcomes
Primary: externally verified task success (binary). Secondary: false success claims, policy violations, trace completeness, replay reproduction, execution overhead. Record counts and denominators.

## Hypotheses
H1: At least one prespecified perturbation changes paired success by a practically meaningful amount.
H2: Targeted reversal of a failure-inducing factor restores success more often than unmodified replay.
H3: Targeted intervention outperforms a sham intervention.
H4: Effects persist on held-out tasks and a second agent/environment (later phase).

## Analysis guardrails
Use a single signed convention throughout: `gap = P(success | evaluation) - P(success | deployment-like)`. Positive means degraded deployment-like success. Fix thresholds, sample size, multiplicity approach, exclusions and analysis code before confirmatory trials. Pilot data can inform power calculations but cannot also serve as independent confirmation. Paired/bootstrap uncertainty must respect task clustering.

## Replay criteria
Reproduce original failure in an unchanged control; quantify agreement in pre-intervention events and state snapshots; run targeted and sham interventions; label findings `observed`, `associated`, `intervention-supported`, or `unresolved`. Low-fidelity replay cannot support strong attribution.

## Confounders / exclusions
Record model/provider/version, seed availability, hidden state, tool and dependency versions, clock-sensitive data, nonresettable state, missing events and evaluator leakage. Invalid runs remain visible in denominators/missingness accounting.

## Baseline comparison (later)
Compare to conventional unit/integration testing and strong existing agent evaluation/fault injection methods at matched execution budgets. Never claim novelty or lift from the synthetic fixture alone.
