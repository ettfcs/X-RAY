# Investigation task — INV-<ID> v5

- `project_id`, `source_id`, current local `capture_id`/`fingerprint`, accepted `intent_version`
- `type`: `DOMAIN | CROSS_CUTTING | END_TO_END`; `status` follows manifest enum
- Scope, primary owner, permitted paths, excluded code, `node_ids`, `flow_ids`, linked REQ/ADR, critical entrypoints and upstream/downstream INV IDs
- What mechanism/contract/conditional branches must be understood? What important risk-based questions remain?
- Which domains/flows verify the other side of each integration? Mark one-sided contracts.
- Dependencies (`depends_on`), `wave`, stage-specific research priority; no fixed agent count
- Authorized safe validation candidates; prohibited side effects and current runtime test policy
- Input references: current X-Ray, accepted Product Truth, source capture, relevant dossiers only
- Deliverables: `02-domain-audits/investigations/<INV-ID>/dossier.md`, evidence, diagrams, contract+coverage matrix and scoped `SESSION_HANDOFF.md`
- Acceptance: applicability of the ten dimensions in `docs/PHASE2_DEPTH_AND_COVERAGE_V5.md`, precise code/decision references, uncertainty and unresolved peer contracts
- Incomplete research is explicitly PARTIAL; no permission to edit project source, change product intent, or auto-launch next stage
