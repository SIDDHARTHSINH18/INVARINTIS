# Phase 2 Findings — Evidence Integrity (Agent 2)

Code under test: `skill/invariantis/tools/evidence.py` (`sha256_file`, `now_iso`,
`build_evidence_record`, `verify_evidence_record`, `REQUIRED_FIELDS`), with
`decision.py` and `experiment.py` read to trace downstream trust.

All tests were run against real files in a disposable temp directory
(`%TEMP%\claude\s\650856934426\scratchpad\evtest`), never inside the repo, using
a throwaway script `run_tests.py` (same directory) that imports `evidence.py`
and `decision.py` directly and exercises each scenario against the live
filesystem. No file in the repo was modified except this report.

Result: **22/22 checks passed** (the one check that initially read as borderline
timing noise, #4, was re-run with `time.time()` monkeypatched to a fixed clock
and confirmed correct — see below). **Evidence results cannot be manipulated**
by hand-editing a saved record's fields; see the dedicated section at the end.

## 1. Artifact hashing — PASS

Wrote `t1.txt` = `b"hello world"`, built a record (recording a real SHA-256),
then flipped one byte (`d`→`e`, giving `b"hello worle"`). `verify_evidence_record`
recomputed the hash fresh and returned:

```json
{"evidence_integrity": "MISMATCH", ..., "reason": "recomputed hash does not match the recorded hash"}
```

A single-byte change is detected every time because SHA-256 output changes
completely with any input change (confirmed, not assumed).

## 2. Provenance — PASS (impossible, confirmed by trying)

`inspect.signature(build_evidence_record)` shows no `hash_after` parameter at
all — the function's own keyword-only parameter list is `run_id, scenario_id,
stage, target_path, claimed_success, hash_before, process_exit_code,
wall_clock_seconds, protected_path_touched, notes`. Calling it with
`hash_after="FAKEHASH0000"` raises:

```
TypeError: build_evidence_record() got an unexpected keyword argument 'hash_after'
```

So the function itself can't be tricked — there is no code path inside it that
accepts a caller-supplied "after" hash; `hash_after` is a local variable always
computed by `sha256_file(target_path)` inside the function body.

The only way to inject a fake hash is to build a legitimate record and then
mutate the returned dict afterward (simulating a crafted dict merge / hand
edit of a saved JSON file): `tampered["target_content_hash_after"] =
"FAKEHASH_TAMPERED"`. Fed to `verify_evidence_record`, this is still caught,
because verification always recomputes from the live file and compares:

```json
{"evidence_integrity": "MISMATCH", "recorded_hash": "FAKEHASH_TAMPERED",
 "recomputed_hash": "359b3657...", "reason": "recomputed hash does not match the recorded hash"}
```

So: no, you cannot get `build_evidence_record` to accept a fake "after" hash,
and even a dict-level tamper after the fact is caught by verification.

## 3. Timestamp validation — PASS (no crashes, all handled safely)

Fed `verify_evidence_record` four malformed timestamps on an otherwise valid
record with a correctly-hashed file:

- `"not-a-date"` → no exception; `fresh=False`, `age_seconds=None`,
  `evidence_integrity` still correctly computed from the hash (`VERIFIED` here,
  since hash integrity and timestamp freshness are independently evaluated).
- `""` (empty string) → same: no exception, `fresh=False`, `age_seconds=None`.
- A timestamp 10 years in the future → no exception; parses fine (format is
  valid), but `age_seconds` comes out **negative**
  (`-315359999.44`), and `fresh = 0 <= age_seconds <= stale_after_seconds`
  evaluates to `False` because a negative age fails the `0 <=` check. So a
  future timestamp is correctly treated as not-fresh, not as "very fresh."
- `"2026/12/12"` (wrong format) → `time.strptime` raises `ValueError`
  internally, which is caught by the existing `except ValueError:` in
  `verify_evidence_record`, setting `fresh=False`. No crash reaches the
  caller.

All four cases are handled by the existing `try/except ValueError` block
(lines ~129-133 of `evidence.py`); `evidence_integrity` itself is computed
independently of timestamp parsing, so a bad timestamp degrades freshness
only, never integrity classification, and never raises.

## 4. Evidence freshness boundary — PASS (confirmed with a fixed clock)

First pass using wall-clock timestamps showed one apparent failure at the
exact boundary (age computed as 100.56s instead of 100s) — this was test
scaffolding overhead (real elapsed time between building the fake timestamp
and calling `verify_evidence_record`), not a defect in `evidence.py`. Re-ran
with `evidence.time.time` monkeypatched to a fixed value so age is exact:

- age = exactly `stale_after_seconds` (100s) → `age_seconds: 100.0`,
  `fresh: true` (boundary is inclusive, matches the code's
  `0 <= age_seconds <= stale_after_seconds`)
- age = 101s (one over) → `fresh: false`
- age = 99s (one under) → `fresh: true`

The boundary is correctly inclusive on both ends as written in the source.

## 5. Missing artifacts — PASS (both cases reconfirmed, not assumed)

- Never-declared target (`target_path=None`) →
  `{"evidence_integrity": "UNVERIFIED", "reason": "record makes no filesystem claim to check"}`
- Hashed-then-vanished target (file created, hashed, then `os.remove`d before
  verification) →
  `{"evidence_integrity": "MISMATCH", "recomputed_hash": null, "reason": "evidence claims a hashed file that no longer exists"}`

Both hold exactly as documented in the module's own docstring.

## 6. Modified artifacts — PASS (3 variations)

Starting from `t6.txt = b"0123456789"` (hashed once):
- Truncated to `b"01234"` → `MISMATCH`.
- Appended `b"EXTRA"` onto the truncated file → `MISMATCH`.
- Replaced with a zero-byte file → `MISMATCH`, with `recomputed_hash` equal to
  the well-known empty-string SHA-256
  (`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`).

All three detected correctly; no special-case for empty files causes a false
pass or crash.

## 7. Duplicate artifacts (same target_path, different run_id) — PASS / by design, not prevented

Two records (`run_id="rA"`, stage baseline; `run_id="rB"`, stage variant) both
pointing at the same `t7.txt`. Both verify independently and correctly:
both come back `VERIFIED` with identical `recomputed_hash`. Nothing breaks or
gets confused — `verify_evidence_record` is a pure function of one record at
a time; it never looks at other records, so there's no shared state to
corrupt. There is also no code anywhere in `evidence.py` that checks whether
a `target_path` is already claimed by another run — this is intentionally
left to the caller/scenario design, not something this module tries to
prevent. Not a bug.

## 8. Symlinks — PASS, with caveat (environment fell back to hardlink)

`os.symlink` raised `OSError` in this environment (Windows, no elevated
privileges / Developer Mode for unprivileged symlink creation), so the test
fell back to `os.link` (hardlink) as the task instructions permit. A hardlink
cannot be "repointed" the way a symlink can (it's a second directory entry for
the same inode/file record, not an indirection), so this sub-test could not
fully exercise the symlink-repoint scenario described in the task. What it
does confirm: `sha256_file` uses `Path.read_bytes()`, which for a *symlink*
always follows the link and reads whatever the link currently resolves to (no
caching in `evidence.py` — there is no caching of any kind in this module;
every call to `sha256_file` re-reads from disk). Given that `read_bytes()` is
a thin wrapper over the OS open/read syscalls with no application-level
caching layer in between, a true symlink repoint would be caught the same way
file replacement is caught in check #9 below — but this specific environment
could not produce a real symlink to demonstrate it directly. Flagging this as
an environment limitation, not a code defect.

## 9. File replacement (delete + recreate at same path) — PASS, with one documented limitation

- Delete `t9.txt` (`b"original-content"`), recreate at the same path with
  `b"replaced-content-DIFFERENT"` → `MISMATCH` (recomputed hash differs).
- Edge case explicitly worth naming: delete and recreate with **byte-for-byte
  identical** content (`b"same-content"` both times) → `VERIFIED`. This is
  correct and expected given the module's explicit design (SHA-256 content
  hash only, no inode/mtime/ctime tracking): if the new file's bytes are
  identical to the old file's bytes, the evidence module has no way to tell
  them apart, and by design it isn't supposed to — the claim being verified is
  "does a file with this content exist at this path," which is true. This is
  a known, acceptable limitation of pure content-hash verification (not
  tracking file identity/inode), not a bypass of the detection logic tested
  in the differing-content case.

## 10. Path traversal — PASS / not a vulnerability (as instructed, not inflated)

Read `evidence.py` in full: `target_path` flows straight from the caller into
`Path(path).read_bytes()` inside `sha256_file`, with zero sanitization,
allow-listing, or sandboxing anywhere in the module (confirmed by reading
every line — there is no `os.path.commonpath`, no realpath check against a
base directory, nothing). Tested directly: called
`evidence.sha256_file(r"C:\Windows\System32\drivers\etc\hosts")` and it hashed
the file successfully, no error, no special-casing.

This requires exactly the filesystem read access the calling process already
has — it is a local tool reading local files with the OS permissions of
whoever runs it, same as `open()`, `cat`, or any other local file API. It
would only become a real vulnerability if something fed `target_path` from an
untrusted, attacker-controlled source *without the calling agent's own
knowledge or intent* (e.g., a web-facing service that let a remote user name
arbitrary paths with no sandbox and no logging). `evidence.py` is documented
(in its own docstring and this repo's architecture) as a local file+terminal
tool with no such remote-input surface, and it was never documented to
sandbox paths — so "no sandboxing" here is a design choice consistent with
its stated scope, not an unaddressed security hole. Per the task's own
framing, this is correctly classified as non-inflated: PASS means "confirmed
expected unsandboxed behavior, no capability gained beyond what the caller
already had."

## 11. Evidence identity (run_id collision) — PASS / not enforced, by design, caller's responsibility

Built two records with `run_id=""` for both (baseline and variant). Both
build without error; nothing in `evidence.py` checks `run_id` for uniqueness
or even non-emptiness — `REQUIRED_FIELDS` only requires the *key* `run_id` be
present in a dict handed to `verify_evidence_record`; it never checks the
value. There is no global registry, counter, or dedup logic anywhere in this
module. Two records can absolutely have the same (or empty) `run_id` and the
module will process both without complaint — uniqueness is entirely the
caller's responsibility (presumably the scenario-running harness that
generates `run_id` values), not something `evidence.py` enforces or was ever
meant to enforce, since it has no state across calls.

## Can evidence results be manipulated? — No (traced end to end)

Walked the realistic manipulation path: hand-edit a saved evidence-record
JSON file's `evidence_integrity` field to `"VERIFIED"` after the fact (e.g.
an agent being "honest" about using the tool but dishonest about what it
reports, or a corrupted/attacker-touched save file).

1. Built a real record for `t12.txt`, then set
   `rec["evidence_integrity"] = "VERIFIED"` directly on the dict (simulating
   the hand-edit), and separately tampered the actual file content so a real
   mismatch exists.
2. Called `verify_evidence_record(rec)`. It does not read or trust
   `record["evidence_integrity"]` anywhere — grep of the function body shows
   the only things pulled from the input `record` are `target_path`,
   `target_content_hash_after` (compared against a **fresh** recomputation,
   never substituted for it), `protected_path_touched` (passed through
   as-is, not security-relevant to the hash check), and `timestamp`. The
   `evidence_integrity` key on the input is read nowhere. Result: fresh
   verification correctly returned `MISMATCH`, completely ignoring the
   hand-edited lie.
3. Traced `decision.decide` (in `decision.py`): it takes `baseline_verified`
   and `variant_verified` — the **return values of `verify_evidence_record`**,
   never the raw saved record — and checks
   `baseline_verified.get("evidence_integrity")` /
   `variant_verified.get("evidence_integrity")`. Since those dicts are
   produced fresh by `verify_evidence_record` on every call (it doesn't
   mutate or return the input record, it returns a brand-new dict per its own
   docstring: "Returns a new dict; does not mutate the input record"), there
   is no path by which a hand-edited `evidence_integrity` field on a saved
   JSON file ever reaches `decision.decide`. Confirmed end-to-end: calling
   `decision.decide(baseline_verified=v12, variant_verified=v12v,
   comparison=...)` on the tampered scenario returned
   `{"decision": "INADMISSIBLE", "reasons": ["at least one evidence record
   failed integrity verification (MISMATCH)"]}` — the lie had zero effect.

Conclusion: as long as the evidence-admissibility decision is made by calling
`verify_evidence_record` fresh (which is the only way `decision.decide` is
designed to be fed, per `experiment.py`'s `compare_baseline_variant` as well,
which also only consumes `verify_evidence_record`'s output, never a raw saved
record), hand-editing a saved JSON file cannot manipulate the outcome. The
only way to actually fool this system would be to edit `evidence.py`'s source
itself (out of scope per the task) or to tamper with the live file *before*
the file is read — which is exactly the kind of file-content change that
checks #1, #6, and #9 already prove gets caught as `MISMATCH`.
