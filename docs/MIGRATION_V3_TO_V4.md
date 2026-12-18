## V5.1 interrupted-migration recovery safety

An unfinished migration is **not ready** even when all migrated JSON records appear valid. `check` fails with `TRANSACTION: PENDING_MIGRATION` and `prepare` refuses to issue a new start prompt until `state/transactions/migrate-v3.json` is resolved.

The new version-2 journal contains the exact previous (`before`) and intended (`after`) bytes for every file being migrated. Recovery checks **every file** before writing anything. If any target has bytes different from both recorded states (including user edits made after a crash), `migrate-v3` stops with `MIGRATION_RECOVERY_CONFLICT` without modifying those targets or deleting the journal. Preserve the sidecar and resolve such conflicts manually; never delete the journal to silence the error.

If there is no conflict, `migrate-v3` restores the earlier state and retries the migration. The prior migration backup and a recovery record are saved under `state/transactions/recovery-history/`; the successful fresh migration backup remains in `state/legacy-v3-backup/`. Older version-1 journals have no intended after-bytes, so recovery is deliberately blocked where safe restoration cannot be proven. This migration remains for V3 project *data*, even though the shipped instructions are V5.1; JSON schema stays 4.0.


# V3 → V4.1 migration (canonical data schema `4.0`)

A V3 sidecar may contain four live versioned records: state, ledger, `state/project-policy.json`, and `01-system-xray/phase2/investigation-manifest.json`. Approved document snapshots (`00-product-truth/accepted-baselines`) and V3 source manifests must remain immutable.

## Procedure

1. Back up the entire `.engineering/` folder and confirm the local source directory and submodules are accessible. Do not use a GitHub checkout as a substitute for the actual local working tree.
2. Install Python requirements for the **V4.1 framework** and invoke `python3 tools/pipeline.py migrate-v3 --workspace /absolute/project.engineering`. The migration uses bundled `schemas/legacy-v3/` to validate actual V3 inputs **before modification**.
3. Conversion updates state, ledger, policy `version=4.0`, and existing investigation manifest `manifest_version=4.0`. **Every other policy value** is retained; existing investigation questions, scopes and IDs are retained. V3 original bytes for all present versioned records are backed up to `state/legacy-v3-backup/`. Approved snapshot contents and original V3 source capture remain unchanged.
4. Migration performs combined validation **before declaring success**. The new source capture represents the current local working tree, and prior evidence may need reconciliation if content changed.
5. Verify with `python3 tools/pipeline.py check --workspace /absolute/project.engineering`. On a successful migration, running `migrate-v3` again validates and returns `ALREADY V4`; it does not rewrite current records.

If an **earlier incomplete V4** left policy or manifest at `3.0` but backed-up V3 data is present, `migrate-v3` can now upgrade these leftover files, validate, and return `REPAIRED`. It refuses unsupported, ambiguous or mismatched versions, missing backups, invalid legacy files or project identity conflicts instead of silently certifying the sidecar. If a migration crashes mid-write, the `state/transactions/migrate-v3.json` journal is used on the next invocation to restore pre-migration bytes before retry. Never manually delete that journal to force success.

Historical approval scope is not broadened by migration; neither old tests nor old decisions are automatically re-approved for modified behavior. **Real authorized project pilot and browser atlas acceptance remain NOT_RUN.**
