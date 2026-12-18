# Where should project documents live?

**Default recommendation:** a shared ZIP `framework-v4/`; next to each repo, `repo.engineering/`. These areas are the project's private, portable and reusable working memory. No personal/project data is created inside the framework.

- If existing product documents live in the repo or in supported linked sources, you read them in place and index them by local path/source fingerprint/Git commit if present/document ID.
- The `REQ`, `ADR`, `behavior`, `contract` documents of new interviews are first created in the sidecar. This ensures the source repo is not modified in Phase0–4.
- If the product owner chooses ``versioning approved documents in the project``, it is appropriate to bring the documents under `repo/docs/` in a PR/commit separate from the code, and thus review them explicitly in Git. This writing requires separate permission.
- When docs move into the repo, the single authoritative source address and sync direction are fixed in `DOCS_AUTHORITY.md`; two different 'accepted' versions, one in the sidecar and one in the repo, cannot both be counted as real. The `intent baseline` version stays linked to the source snapshot.
- Secret keys, users' personal data, credentials and production data dumps are not carried into any engineering report. If the .engineering folder is to be added to version-control or cloud sync, access/secret masking is checked.

**Copying a report to another project:** The framework is reusable; `project-context`, the ledger, accepted baseline and findings are **tied to the project identity**, and their contents cannot be automatically applied to another project.
