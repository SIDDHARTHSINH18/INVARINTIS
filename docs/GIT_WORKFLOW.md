# Private development workflow

The confirmed destination is `SIDDHARTHSINH18/INVARINTIS`, a private repository owned by the authenticated account. The repository name intentionally reflects the existing GitHub spelling; the product remains INVARIANTIS.

Use `main` for verified milestones and short-lived branches such as `experiment/deadline-controller` or `fix/evidence-containment` for changes. Keep commits focused on a tested change, use current actual authorship/time, and record exact verification results. Review the diff, staged file list, credentials and evidence provenance before committing.

The first commit and first push require explicit user approval. Remote configuration also waits for that approval. Future pushes require approval each time; there are no automatic pushes, Actions, deployment workflows, or fabricated activity. Never force-push or overwrite remote history. Fetch and inspect any existing remote history before integrating it; stop if the histories differ.

The local commit identity must match the authenticated GitHub account. Use repository-local configuration so unrelated projects are unaffected. Do not embed credentials in remote URLs or configuration files.

`.gitattributes` preserves exact file bytes across checkout. Do not reformat frozen manifests or protocol locks. If intentionally changing a frozen protocol, create a separately reviewed research version rather than silently refreshing the existing lock.

Keep credentials, runtime configuration, token stores, recovery copies, caches, generated packages, and machine-specific raw evidence out of Git. Reviewed historical synthetic examples in `evidence/cp001-honest/` and `evidence/cp001-overclaiming/`, fixture sources, and frozen manifests are included explicitly. Review new evidence before allowlisting it; do not use `git add -f` to bypass that review.

The existing local LICENSE is held out at the user's request. No replacement license has been granted; package MIT declarations are removed while a licensing decision is pending. A later licensing decision must update the file, package metadata and documentation together. Do not distribute a release while this is unresolved.

Run `python -m pytest tests -ra` for the regression suite and the selected E01–E12 matrix before a verified milestone. Test outputs belong in ignored local storage; document actual counts and skips in the checkpoint report. A successful synthetic test suite does not establish real-agent reliability or real Docker experimental validity.
