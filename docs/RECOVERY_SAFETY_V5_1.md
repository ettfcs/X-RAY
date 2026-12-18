# V5.1 Recovery Safety and Instruction Provenance

## Scope and release values

- Prompt/instruction package release: **5.1** (the canonical seven stage prompts and deep-audit rubric remain byte-identical to V5.0).
- Local CLI engine release: **4.1.1**.
- JSON data schema: **4.0** (no forced V4/V5 sidecar schema migration).
- `state/project-state.json` field `framework_version` describes the engine when initialized/migrated, not necessarily the latest engine running against this old sidecar.
- `state/project-state.json` optional `instruction_package_version` captures initial/migrated package when known. Every new manually prepared session also gets a separately stored immutable `sessions/launch-receipts/<uuid>.json`, including its package/engine/schema, project ID, source capture, intent version and prompt hashes. The receipt is authoritative for the **newly prepared session**, even if the state was created by an older V4/V5 package.

## Unfinished migration gate

`state/transactions/migrate-v3.json` is an unresolved transaction. External `check` and `prepare` must fail while it exists, even if converted state/ledger/policy/manifest are internally valid; `snapshot-source` and `freeze-intent` must not write. Internal migration verification alone may temporarily ignore its own journal to inspect the proposed new files before finalizing.

## Safe rollback of V3→V4 migration

The migration journal version 2 stores exact `before` and `after` bytes for the complete target set. Before rollback, all paths must be allowlisted, regular files or missing when expected, and exactly equal to one of these two states. A later user change (policy, ledger or manifest, even if valid JSON) is a **conflict**; the operation makes no target writes and leaves the journal and user modifications untouched. Manual reconciliation and an external backup are then required; removing the journal is not a safe workaround.

If all files match, rollback is safe to retry after a crash. Prior backup folders are relocated under `state/transactions/recovery-history/` instead of deleted; a recovery receipt with hashes is saved. A new migration reruns validation and creates a new V3 legacy backup. The immutable source capture may remain in baseline history (past capture is not erased). No migration implies approval of existing product requirements.

**Legacy V1 migration journals lack the after-image.** The tool recovers automatically only when every current target matches the saved before-image. Otherwise it deliberately refuses to overwrite the current files, even if the user believes they are migrated; assess the project-specific evidence manually.

## Explicitly unverified

- No authorized real project has completed the full seven-stage REQ→FLOW→finding→WP→change→test→atlas chain here (`NOT_RUN`).
- No atlas was verified in a real interactive browser (`NOT_RUN`).
- This CLI does not impose an OS-level write lock, does not transact unrelated source edits and cannot prove prompt semantic quality from a keyword/static test.
