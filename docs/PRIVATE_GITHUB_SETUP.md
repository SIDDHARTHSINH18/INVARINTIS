# Private GitHub setup — pre-commit review

Date: 2026-11-02. Local project: `C:\Mirage`. **Status: prepared for review; no commit, push or remote configuration performed.**

## Destination and history

- Confirmed by the user: [SIDDHARTHSINH18/INVARINTIS](https://github.com/SIDDHARTHSINH18/INVARINTIS). The spelling is the existing repository name; the product remains INVARIANTIS.
- Authenticated GitHub account: `SIDDHARTHSINH18`, account ID `179848152`.
- Repository ID `1443105010`; connector metadata verifies owner `SIDDHARTHSINH18`, visibility **private**, and admin/push access. No visibility/settings changes were requested or made.
- Remote `main` already exists at `360e2ab3fc37a0f5e9fa8119945a997dfe7303ea`, message `Initial commit`. Its inspected change is a one-line starter `README.md` (`# INVARINTIS`). Size zero in repository metadata did not establish an empty repository; branch/commit/file inspection confirmed the existing history.
- Git was absent locally. `git init -b main` created an **unborn main branch**, with no local commits, tracked files or pre-existing remote to replace. Nothing has been fetched, merged, reset, committed or pushed.
- Repository-local author name/email are configured. The email matches the authenticated GitHub profile; global configuration and unrelated projects were not changed. `user.useConfigOnly=true` and `push.default=simple` are local safeguards. No active repository hooks or configured hooks path were found.

The existing remote commit must be preserved. **Do not create an unrelated local root commit and force-push it.** After approval, configure the verified private origin, fetch and check that remote main is still the reviewed commit, seed the unborn local main from that existing remote history without overwriting the working files, and re-review the staged diff against that parent. If new commits or different files appear, stop for an updated integration review. Then commit the approved content and use an ordinary fast-forward push; never force-push. Git transport authentication itself has not yet been exercised; authenticated connector access is verified.

Proposed message: `chore: initialize private INVARIANTIS repository`. Use actual current authorship/time; do not backdate or manufacture history.

## Changes made for repository preparation

- Replaced the stale README with the current private research purpose, independent invariant evaluation, evidence/replay model, four MCP tools, development commands, current implementation status and explicit methodological limits. It distinguishes historical results from this new verification.
- Expanded `.gitignore` for credentials/configuration, databases, caches/environments, generated packages/logs, recovery material, stale repair scripts/duplicate module variants, and machine-specific evidence. Nothing excluded was deleted.
- Added `.gitattributes` with `* -text`: Git text diffs remain available, but automatic end-of-line conversion is disabled so frozen manifest/protocol and source byte hashes survive checkout. The existing global `core.autocrlf=true` was not changed.
- Added `docs/GIT_WORKFLOW.md`, `evidence/README.md` and the complete proposed file inventory in `docs/PRIVATE_GITHUB_FILES.md`.
- At the user's explicit direction, held the existing local LICENSE out of the commit. Its original bytes are preserved. Removed only the package's `license = {file = "LICENSE"}` and MIT classifier declarations from `pyproject.toml`; all functional package configuration and source remain unchanged. No replacement license or new grant was added. Original metadata is backed up.
- Updated project state/changelog with this checkpoint. No CI/CD, GitHub Actions, deployment configuration or automatic push was added.

Licensing remains unresolved. Existing local distributions and the held local LICENSE were not rewritten. Do not distribute/rebuild a release for others while the licensing decision is pending; local build tools may still discover the held LICENSE on disk. Historical documentation/notices are preserved rather than treated as a new licensing decision.

## Security audit

Initial local scan inspected 754 decodable text files without printing matched values; high-confidence GitHub/provider/service-token, credential-URL and private-key rules found **zero matches**. No `.env`, local token store, private key/certificate, SQLite/database or Docker credential file was found in the sensitive-filename inventory. Additional literal credential-assignment inspection found no matches. The one candidate file matching an email-shaped string is a reserved `.invalid` URL userinfo negative test, not personal data.

The final staged snapshot is separately scanned and inventoried before approval. No secret was previously tracked because no Git index/history existed. Pattern scanning is not proof that every possible secret encoding is absent; binary research originals and generated archives were not certified by a text scan and remain excluded.

Research evidence is reviewed by dataset, not excluded indiscriminately. The twenty unchanged JSON files in `evidence/cp001-honest/` and `evidence/cp001-overclaiming/` contain synthetic examples with no scanned credential patterns, personal email addresses or absolute machine paths. They are legacy schema 0.1, not newly cryptographically verified experimental results. Meaningful tests, fixture source, frozen manifests and protocol locks are included. Raw Sprint 1.5 machine/readiness diagnostics and other unreviewed raw evidence remain local.

Held out of the first commit:

- Existing LICENSE, pending the user's licensing decision.
- Root PDF/PPTX research originals, pending binary-content review. They remain untouched; Markdown research documents remain included.
- `.recovery/`, generated `build/`, `dist/`, package metadata, caches, virtual environments, logs, databases and local secrets/configuration.
- Root repair/debug scripts and duplicate/broken backup modules, retained on disk. Production entry points and meaningful tests remain included; no source was moved or deleted.
- Other machine-specific/unreviewed evidence and the generated Sprint 1.3 bundle with temporary filesystem references.

Exact candidate paths are listed in `PRIVATE_GITHUB_FILES.md`; complete ignored-path and SHA-256 audit manifests are retained locally under `.recovery/github-setup-20261102T150447/`. No proprietary source or evidence has been sent to GitHub in this preparation phase; only authenticated repository/profile/branch/commit/file metadata was read.

## Preservation and new test execution

Before editing, SHA-256 hashes were recorded for 535 non-generated project files, and originals of the README, ignore file, package metadata, state, changelog and LICENSE were copied under `.recovery/github-setup-20261102T150447/original/`.

Only repository documentation/configuration changed. Existing Python source, test code, fixtures, experiment definitions and research data are byte-for-byte unchanged. The frozen manifest remains:

`617bc9ac67de052037a66cf8d263c1cac94a2654626dbf67d7302420431aa0f0`

Actual new execution, working directory `C:\Mirage`:

| Command | Passed | Failed | Skipped | Errors | Exit |
|---|---:|---:|---:|---:|---:|
| `python -m pytest tests -ra` | **248** | 0 | **2** | 0 | 0 |
| `python -m pytest tests/test_sprint142_classification.py -k "test_e0 or test_e1" -vv -ra` | **12** | 0 | 0 (30 deselected) | 0 | 0 |

The suite reports 58.95 seconds (wrapper elapsed 59.32 seconds). The skips are actual Windows symlink privilege error 1314 and the POSIX-specific descriptor test on Windows. TLS and Windows junction checks pass in the newly executed suite. Logs and exact argv/exit records are `regressions.log`, `test-command.json`, `matrix.log`, and `matrix-command.json` in the local setup recovery directory.

No Docker diagnosis, startup, image download, container experiment or real replay was performed during repository setup. Earlier real paired deployment execution remains NOT RUN; this work does not upgrade that research claim.

## Approval boundary

The index contains reviewed content for inspection, not an authorized commit. The local repository has **no commit and no configured remote**. Remote private main's existing history remains unchanged.

The user's setup brief explicitly says: **"Wait for my approval before the first commit or push."** Approval must cover the concrete staged file list, the license exclusion, use of the existing remote main as parent, the proposed commit, and the private push. Before acting on approval, recheck visibility, ownership, remote head, staged hashes and unchanged source. Stop if any of these differ from this review.
