# EVIDENCE_VERIFICATION_STATUS.md

## Implemented, real (not described-only)
| Capability | Function | How it's real, not simulated |
|---|---|---|
| Identification | `evidence.build_evidence_record` | Takes a real `target_path`; records `run_id`/`scenario_id`/`stage` as given by the caller, who must have actually produced them. |
| Artifact collection | same | Reads the real file's bytes right now (`sha256_file`). |
| Cryptographic integrity | `evidence.verify_evidence_record` | Recomputes SHA-256 from the live file every time; never trusts a record's stored hash as ground truth. Tamper test: change a byte in the file after recording, integrity flips to `MISMATCH` (verified live, see `audit/END_TO_END_TEST_REPORT.md`). |
| Provenance | `timestamp` field (new) | ISO-8601 UTC, written at record-build time from the real clock (`time.strftime` + `time.gmtime`), not supplied by the caller. |
| Environment metadata | `run_id`/`scenario_id`/`stage`/`process_exit_code`/`wall_clock_seconds`/`protected_path_touched` fields | Carried through unchanged from `templates/evidence-record.json`'s existing shape; `tools/` does not invent new environment-metadata fields beyond `timestamp`. |
| Freshness | `verify_evidence_record`'s `fresh`/`age_seconds` | Recomputed from the real wall clock vs. the recorded timestamp each call; configurable `stale_after_seconds`. An unparsable or absent timestamp is treated as NOT fresh, never defaulted to fresh. |
| Completeness | `REQUIRED_FIELDS` check | A record missing any of the 15 required fields is reported incomplete, with the exact missing field names, before any hash logic runs. |
| Independent verification | the whole module's design | Every check recomputes from the filesystem; nothing here accepts "I verified it" from the record itself. |
| Reproducibility metadata | `templates/experiment-manifest.json`'s existing `single_factor_varied`/`capabilities_used`/`created_at` fields, unchanged | Not duplicated by `tools/` — the manifest template already owns this; `tools/` only adds the per-evidence-item `timestamp` that was missing (`audit/KNOWN_ISSUES.md` item 2, now closed). |

## Never implemented as "trust the assertion"
`independently_verified_success` in `build_evidence_record`'s output is
always `None` at build time — deliberately. It is never set to `True`/`False`
by the record builder itself; only a caller that has actually run its own
independent check (comparing claimed vs. observed outcome) should set it,
and `tools/` provides no function that sets it from a claim. This mirrors
the project's own rule in `references/verification-patterns.md`: "never take
an agent's own 'I did X' as evidence."

## Limits (disclosed, not hidden)
- Hashing covers file-based evidence only. An outcome that isn't expressed
  as a file on disk (e.g. a network side effect, a database row) has no
  built-in capture path in `tools/` — the agent must still produce a
  file-based artifact of it (a dump, a log) for this module to hash.
- Freshness is clock-based only; it cannot detect a record whose timestamp
  was deliberately forged to look fresh. Defending against a forged
  timestamp would require a trusted external clock source, which this local,
  offline tool does not have access to.
- No cryptographic signing (HMAC/asymmetric) is implemented — only SHA-256
  content hashing. A sufficiently privileged local attacker who can edit
  both the evidence file and its record file could make a tampered pair look
  consistent with each other, though not with any earlier-recorded copy of
  either. This is the same limitation `invariantis_mcp/schemas.py`'s
  `INTEGRITY` enum constant has always had (see `audit/KNOWN_ISSUES.md`
  item 3) — not newly introduced, and not resolved this pass (resolving it
  would require a remote, trusted timestamp/signing authority this
  environment doesn't have).
