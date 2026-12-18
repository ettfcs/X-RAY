# Canonical Data Dictionary, ID Semantics and File Layout

There is ONE authoritative vocabulary for state, ledger, investigation manifest, templates, prompts and utilities. The actual schemas in `schemas/` are the machine-enforced part. JSON `check` is not a semantic audit.

## Projects and baseline identity

- `project_id`: unique sidecar-project identity, never shared between projects.
- `source_id`: stable hash of the local source path, distinguishes physical workspaces; not a remote GitHub ID.
- `code_baseline`: `{repository,branch,commit,source_id,fingerprint,capture_id,manifest_path,mode}` in ledger; state additionally has `captured_at`/`scope`. Content `fingerprint` identifies selected file bytes, while `capture_id` identifies the contextual capture (commit, branch, source path, mode, fingerprint). A new commit with unchanged bytes has a new capture. Both identities are required in V4.
- `intent_baseline`: `{version,approval_state}` in ledger; state adds `snapshot_path`, `sha256_manifest`, `owner_approval_ref`. APPROVED/PARTIAL statuses **must match**.
- `source_fingerprint`: evidence-specific working-content identity; no retroactive rewrites on source change.

## Stage and gates

- Stage IDs: `00A`, `01`, `00B`, `02`, `03`, `04`, `05`, `06`, `RELEASE` (only target).
- Valid gate transitions: `00A→01`, `01→00B`, `00B→02`, `02→03`, `03→04`, `04→05`, `05→06`, `06→RELEASE`.
- Stage status: `NOT_STARTED`, `IN_PROGRESS`, `PARTIAL`, `COMPLETE`, `BLOCKED`.
- Gate outcomes: `UNASSESSED`, `PASS`, `CONDITIONAL`, `BLOCKED` (ledger gate outcome only PASS/CONDITIONAL/BLOCKED); mechanical validation never approves gates.

## Component identity and realities

`node.id` = unique *view record* ID, e.g. `CMP-auth-as-is-2026`; `node.entity_id` = stable conceptual component ID, e.g. `CMP-auth`; `node.snapshot_id` = immutable code/intent/build baseline reference. Multiple view records can share an `entity_id` while differing by `reality`: `AS_IS`, `TO_BE`, `AS_OBSERVED`, `AS_BUILT`. Preserve old records; do not overwrite a past view. Changes across views are explicit mappings by `entity_id`, supplemented with `split_into`, `merged_from`, or `supersedes` annotations in human-readable reports when necessary. `relationships` target exact `node.id` view records; cross-reality arrows must be explicitly typed, not conflated with runtime calls.

## Domain work and research manifest

Canonical ledger investigation fields: `scope_node_ids`, `related_flow_ids`, `path_globs`, `depends_on`, `primary_owner`, `wave`, `questions`, `status`. The Phase2 manifest uses `node_ids`, `flow_ids` to reference same concepts for compatibility with its public manifest schema. **Explicit mapping:** `manifest.node_ids -> ledger.investigation.scope_node_ids` and `manifest.flow_ids -> ledger.investigation.related_flow_ids`. Never copy both names into one object; canonical serializer should translate. `manifest.code_fingerprint` corresponds to state/ledger `code_baseline.fingerprint`. `manifest.source_id` and `project_id` must match state/ledger. For changed intent, update `manifest.intent_version` or mark its conclusions stale.

Manifest investigation statuses: `NOT_STARTED`, `IN_PROGRESS`, `PARTIAL`, `COMPLETED`, `BLOCKED`.
Work-package statuses: `PROPOSED`, `APPROVED`, `IN_PROGRESS`, `DONE`, `BLOCKED`, `CANCELLED`.
Requirement/ADR statuses: `OPEN`, `PROPOSED`, `UNDER_REVIEW`, `ACCEPTED`, `REJECTED`, `SUPERSEDED`.
Requirements/ADRs `superseded_by` must point to an existing same-kind record and form no cycle. Work-package and investigation `depends_on` must form DAGs (with no missing dependencies).

## Coverage (four orthogonal dimensions)

Per scope item (node/flow/requirement/entry point/interface), store `stage`, `scope_id`, `discovery_status`, `review_status`, `verification_status`, `acceptance_status`, `rationale`, `evidence_ids`. Each dimension uses `COMPLETE`, `PARTIAL`, `NOT_INSPECTED`, `NOT_APPLICABLE`. Discovery ≠ review ≠ verified runtime ≠ owner acceptance. Unowned critical nodes, unreviewed critical integration edges, open critical decisions and accepted requirements without evidence must be prominently surfaced by manual review; schema cannot infer all of them.

## File authority

Framework files are immutable reusable instructions under a shared package root. **Project data lives exclusively in the project-specific sidecar** next to its local source repo by default:

- `state/project-state.json`, `state/project-policy.json`, `project-ledger.json`: only the coordinator updates shared registers, while the project policy allows one active writer TOTAL at a time (including scoped workers).
- `baselines/sources/capture-<capture_id>.json`: immutable scoped local-source file hashes; no source bytes.
- `baselines/drift/*.json`: source changes, impact hints.
- `00-product-truth/accepted-baselines/intent-v*/manifest.json`: approved document **set** and SHA256 hashes, owner approval reference. Only manifest-listed files are approved; any extra file breaks integrity.
- `01-system-xray/phase2/investigation-manifest.json`: manifest of domain/cross-cutting/E2E tasks.
- `02-domain-audits/investigations/<INV-ID>/`: investigator-scoped records, including `SESSION_HANDOFF.md`; writes must be serialized under single-writer policy.
- `04-engineering-blueprint/implementation-packages/<WP-ID>.md`: approved task brief.
- `05-implementation/<WP-ID>/`: scoped implementer records.
- `SESSION_HANDOFF.md`: short coordinator/root summary; detailed sessions within `sessions/` and scoped folders.

No root `investigations/NONE` or `WP/NONE` path is valid. A role may be `COORDINATOR`, `INVESTIGATOR`, `IMPLEMENTER` or `STAGE_OPERATOR` and must be explicit in launch prompts. The project policy or execution environment limits model, helper agents, writers, independent review and validation scope; do not invent hardcoded concurrency mandates.

## Validation contract

`python3 tools/pipeline.py check --workspace <sidecar>` calls JSON Schema, state/ledger project/source/baseline identity, snapshot exact file-set/hash checks, references, supersession cycles, WP/INV dependency DAG checks, manifest coherence, and current local source drift. Requires `jsonschema>=4.21,<5`; if unavailable validation must **fail explicitly**. `check` success proves structural consistency only; it does not prove product behavior, requirements completeness or source correctness. Use phase-specific evidence to assess acceptance.

## 5.2 additive fields (data schema stays `4.0`; all optional)

- **Approvals** (`state/approvals.jsonl`): append-only hash chain `APR-0001…` with `kind` (`GATE`, `WORK_PACKAGE`, `RISK_ACCEPTANCE`, `REQUIREMENT`, `DECISION`, `INTENT`), `target_ids`, `decision`, `approver`, `statement`, `assurance` (`ATTESTED_TTY` | `SIGNED_SSH`), `prev_hash`, `hash`, optional `signature`. Authority fields point at these IDs: ledger `gates[].approved_by`, `work_packages[].approved_by`, `requirements|decisions[].approved_by`, `findings[].approved_by` + `risk_acceptance`, state `stages.<id>.gate_approval`, state `intent_baseline.owner_approval_ref` for APPROVED intent. WP approvals pin the brief's SHA-256.
- **Policy** (`state/project-policy.json`): `profile` (`FULL`|`LITE`), `approval_enforcement` (`ENFORCED`|`LEGACY`; missing = LEGACY), `approval_signing` (`{mode: NONE}` or `{mode: SSH, allowed_signers_path, principal}`).
- **Concerns:** `findings[].concerns[]` from `FINANCIAL_SAFETY_AND_RESOURCE_ABUSE`, `SECURITY`, `PRIVACY`, `SUPPLY_CHAIN`, `RELIABILITY`, `PERFORMANCE`, `OPERABILITY`, `DATA_INTEGRITY`, `AI_SAFETY`, `ACCESSIBILITY`, `COMPLIANCE`, and the audit areas `COST_EFFICIENCY`, `API_SURFACE`, `CODE_QUALITY`, `DEAD_CODE`, `GHOST_REFERENCE`, `DOCUMENTATION`, `AGENT_DIRECTIVES`, `REFERENCE_MATERIAL`, `DEVOPS` (definitions and the list every X-Ray sweeps: `common/12_AUDIT_AREAS.md`). Financial details: `findings[].financial`, `nodes[].cost_profile`, `nodes[].control` (IDs `CTL-…`), relationship type `GUARDS`. Concern assessment = coverage record `scope_id: CONCERN:<CONCERN>`. Phase2 manifest investigations may carry `concern`. Canonical semantics: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md`.
- **Writer lock:** `state/writer.lock` exists only while a CLI writer runs.
- **Commands:** `approve`, `add-record`, `render-atlas`, `adopt-v52` (see README).
