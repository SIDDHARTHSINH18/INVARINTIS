# Engineering Roadmap — Stage Gates

Delivery form: an installable, model-agnostic reliability verification **SDK/plugin**. The verification engine stays independent of any specific model provider, agent framework, web dashboard, or desktop application. CLI, CI/CD and dashboard work is optional and never gates the core.

| Phase | Deliverable | Exit gate |
|---|---|---|
| P0 | Documentation, inventory, Git safety baseline | Existing documents preserved; scope and decisions recorded |
| P1 | Deterministic synthetic runner + two safe perturbations | Automated tests pass; independently scored results |
| P2 | Structured trace and evidence contracts | Completeness/redaction/hash tests pass |
| P3 | Paired analysis + replay + sham controls | Reproduction and fidelity reported honestly |
| P3.5 | **Checkpoint 003: preregistered locked intervention/reversal + held-out validation** | Protocol hash locked and verified; dev/held-out separation enforced; zero deviations; replay reproduced; no causal claims |
| P4 | **SDK packaging + stable public API** (`mirage.api`), semver policy, reproducible build, core deps stdlib-only | `pip install` of the built artifact succeeds in a clean env; public API importable and versioned; no required network access; internal modules not exposed as public |
| P5 | **Adapter contract v1 + reference adapter + conformance suite** | A third-party framework adapter passes the shared conformance suite; engine contains zero provider/framework imports |
| P6 | **Safety posture hardening**: observe-only default, configurable retention/redaction/purge, authorization-gated fault injection | Unauthorized injection refuses and fails closed; retention/purge configurable without engine change; local-first verified with no network egress |
| P7 | **Optional integration surfaces**: CLI packaging, CI/CD action, local dashboard — each a thin client over the SDK | Each surface works with the core alone removed from the path; no surface becomes a core dependency |
| P8 | **Second agent/behavior family + non-deterministic fault source** (Checkpoint 004) | Same acceptance suite passes on a non-synthetic agent; limits and non-transferability reported |
| P9 | Comparative experiments and held-out agent | Baselines, uncertainty, negative results reported |
| P10 | Independent replication + empirical manuscript | External reproduction and novelty review |

## Notes
- P4–P6 are the SDK/productization track; they may proceed in parallel with the experimental track but must not alter existing checkpoint evidence or acceptance criteria.
- P7 surfaces are optional. If they slip, the SDK remains shippable.
- P8 (Checkpoint 004) is **not started** and remains gated on review of Checkpoint 003.

Do not begin later phases merely because a document exists. Every transition requires recorded verification.
