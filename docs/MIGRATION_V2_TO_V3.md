> Historical migration guidance for V2→V3. For direct V2→V4 use the V4 `migrate-v2` command and see `MIGRATION_V3_TO_V4.md` for V3 sidecars.

# Migration from V2 Sidecars (do not run on original without backup)

1. Keep the V2 package and every sidecar unchanged as a reference. Copy the sidecar to a safe local backup. Ensure the source path exists and the current local source content is what you intend to inspect.
2. Install `requirements.txt` with `python3 -m pip install -r requirements.txt` in an isolated Python environment, or reuse an existing compatible jsonschema installation.
3. Run `python3 tools/pipeline.py migrate-v2 --workspace /path/to/project.engineering` with the **V3** package. This preserves `state/legacy-v2-backup`, creates local source fingerprint records and converts `code_baseline` and state/ledger IDs.
4. Legacy integer gate records are mapped best-effort; any ambiguous `00B` transition is **BLOCKED** and marked MIGRATION_REVIEW_REQUIRED. Never silently approve a phase. Legacy coverage is translated into discovery status; review/verification/acceptance are explicitly NOT_INSPECTED.
5. Legacy snapshots are not modified. Historical approved intent is downgraded to PARTIAL until explicit owner reconfirmation/new V3 snapshot. The old snapshot manifest may not have project_id or exact file-set guarantees; this is an *expected check error* until re-frozen under a fresh version. Do not overwrite historical v2 baseline.
6. Run unified `check`, resolve source drift and migrated ledger inconsistencies; if a V2 record has invalid reference or version semantics, repair the copy with a documented migration note, never fabricate evidence. Create a new approved intent snapshot with a new version when ready.
7. Verify INV manifest compatibility: V2 `manifest_version` and `code_commit` alone are insufficient. Regenerate from X-Ray or explicitly migrate with `manifest_version=3.0`, source_id, code_fingerprint and correct project ID. Preserve investigation IDs and prior reports.

`migrate-v2` is a **schema/data conversion aid**, not a guarantee that old evidence or approvals remain valid. It never edits the source repository. The tool does not auto-migrate original files without an explicit manual command.
