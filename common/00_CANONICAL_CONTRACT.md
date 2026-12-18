# Canonical Engineering Contract

Read this document before *every* stage and scoped investigation. Current user/system/environment safety rules and direct permission boundaries outrank the framework. A phase prompt never grants permission to move to another stage, change source code, access production, handle secrets, or perform irreversible operations.

## Mission and stages

A reusable **manual multi-session** process for any local software project: mobile, game, SaaS, CLI, AI, finance, data or mixed monorepo. The sequence is `00A → 01 → 00B → 02 → 03 → 04 → 05 → 06`. These eight selectable stage IDs implement seven logical stages (Product Truth is split into two sessions). RELEASE is an optional separate approval target, not automatically executed.

- **00A Product Foundation**: index existing project docs, preserve their provenance, interview owner on mission, actors, nonnegotiable behaviors/invariants. No invented intent.
- **01 System X-Ray**: local-first AS-IS code census and structural/behavioral atlas, domain/cross-cutting/E2E research manifest. No bug fixing or heavy security/performance audit.
- **00B Product Truth Deepening**: use discovered features and flows to interview owner on states, UI/API behavior, permissions, normal/conditional/error/recovery branches, decisions and acceptance scenarios. Freeze only explicitly approved scoped documentation.
- **02 Domain Deep Audit**: manually selected investigation or coordinator, read-only deep research on accepted intent versus AS-IS and authorized AS-OBSERVED evidence.
- **03 Cross-System Audit**: compare dossiers, interfaces, duplicate responsibilities versus legitimate distinctions, source/intent/observed gaps and root causes; do not blindly concatenate reports.
- **04 Blueprint**: TO-BE architecture, owners' decision gates, architectural tradeoffs, implementation WP DAG, migration/recovery/test/rollback plans; no implementation.
- **05 Implementation**: edit only an owner-approved WP; capture changed source fingerprint and tests. Distinct authorization required for production, financial transfers or irreversible actions.
- **06 Acceptance & Living Atlas**: end-to-end behavior and architecture conformance; AS-IS↔TO-BE↔AS-OBSERVED↔AS-BUILT comparison, links to source, decisions, evidence and final navigable documentation; release requires separate approval.

## Four realities

`AS_IS`: local source implementation; `TO_BE`: owner-approved behavior/architecture; `AS_OBSERVED`: actual authorized test/runtime behavior; `AS_BUILT`: implementation after approved changes. Never conflate them. Code alone never approves desired behavior. A source-defined endpoint is not proof of a running production endpoint. `entity_id` identifies conceptual component, unique `node.id` identifies its recorded view, `snapshot_id` fixes that view's baseline. Never overwrite old views.

## Evidence and authority

For meaningful claims: `project_id`, `source_id`, code fingerprint/commit if any, intent version/status, file/symbol or trace/test reference, environment, timestamp, confidence, scope and limitations. A document may be `OWNER_APPROVED`, `OWNER_STATED_UNCONFIRMED`, `PROPOSED`, `HISTORICAL`, `CODE_DERIVED`, `CONTRADICTORY` or `UNKNOWN`. Review relevant existing accepted decisions before re-asking. Explicit, unambiguous owner answers can be recorded with original answer references; do not infer owner intent from code or mark proposed documents accepted. If accepted decision changes, supersede it via non-cyclic versioned references, preserving history.

Product interview is patient and adaptive, not a questionnaire dump. Questions are grouped by feature × actor × state × normal/alternative/error/recovery × integration × environment and recorded in `QUESTION_AND_DECISION_LEDGER`. Critical unapproved decisions block dependent blueprint/implementation but not unrelated read-only research.

## Working directories and isolation

ONE shared reusable framework package; ONE separate sidecar `<local-project>.engineering/` per project. The local working directory is source authority; GitHub/remote lookup is never the default. Source fingerprint covers tracked staged/unstaged and nonignored untracked files (or filesystem snapshot for non-Git repos); excluded sensitive/ignored paths are disclosed. See `common/07_SOURCE_BASELINE_AND_DRIFT.md`. Do not copy secrets or actual source bytes into sidecar. No source edits in 00–04. Framework is portable across projects, but artifacts, decisions and evidence are not portable across project IDs.

One coordinator writes canonical state and ledger. Scoped INV and WP workers write their own directories and handoff; coordinators reconcile. Respect the **current project/user policy** from `state/project-policy.json`, not assumed helper counts or model choices. Helper agents do not subdelegate if current policy prohibits it. A session end does not mean a stage is done. Never automatically start a new major stage.

## Canonical schemas and gates

`common/08_DATA_DICTIONARY.md`, `schemas/project-state.schema.json`, `schemas/project-ledger.schema.json` and `schemas/investigation-manifest.schema.json` define field names, states and transition IDs. Do not invent synonyms in JSON. `check` validates mechanical structure and source freshness; it never grants `PASS`. PASS needs appropriate evidence and owner approval. A partial investigation may feed independent downstream read-only work while coverage and unknowns remain visible.

`common/09_TEST_AND_EVIDENCE_POLICY.md` governs risk-proportionate validation, reuse, retry ceilings, metric baselines and AI evaluation. Final atlas quality is checked under `common/06_ARCHITECTURE_ATLAS_ACCEPTANCE.md`. Security, data, AI and UI domains must be included only where present, while every critical endpoint/flow/boundary is assigned for review.

## Required output handoff

Every selected session must leave durable, concise checkpoint: stage/role/scope, project/source/intent IDs, accepted references, actual completed work, paths and evidence IDs, coverage across discovery/review/verification/acceptance, unknowns, changed baselines, blocked decisions and exact **manual** next steps. Do not claim complete for unread scopes. Do not fabricate artifacts or claim you accessed a file when unavailable.
