# WP-<ID> — <title>

Canonical ledger field names (see `schemas/project-ledger.schema.json` `$defs.workPackage`):

- `id`: WP-...
- `title`: concise title
- `status`: `PROPOSED | APPROVED | IN_PROGRESS | DONE | BLOCKED | CANCELLED` (WP lifecycle, **not** a stage gate)
- `approved_by`: explicit owner approval reference (required for approved/in-progress/done)
- `finding_ids`: [...]
- `requirement_ids`: [...]
- `related_node_ids`: [...]
- `depends_on`: [...]; must be acyclic
- `acceptance_criteria`: [...]
- `test_plan`: risk-proportionate commands, environment and evidence
- `rollback_plan`: recovery / compatibility strategy
- `change_boundary`: allowed source code paths, included/excluded behavior (prose)
- `allowed_paths`: repo-relative globs the change may touch (machine-checked by `pipeline.py guard`; pinned by owner approval)
- `confirmation_checks`: commands/tests this WP ships to confirm the ADRs it implements
- `base_commit`, `target_commit`: optional Git references; for non-Git or dirty worktrees record source `capture_id` and fingerprint in change record

Separately, stage transitions use `gates[]` with `from_stage`, `to_stage` and `outcome: PASS | CONDITIONAL | BLOCKED`. A WP's `status` MUST NOT be populated with a gate outcome.

## Human review notes (not machine WP status)

- Owner decision and accepted intent version (REQ/ADR IDs)
- Affected API/DB/security/UI/event contracts
- Intermediate stable changes, constraints and what must not change
- Success / denial / timeout / retry / recovery scenarios
- External effects and permissions (deployment explicitly separate)
- Review evidence when applicable under project policy
- Definition of Done and unresolved blockers
