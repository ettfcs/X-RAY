# Stage Entry / Exit / Handoff Matrix

| Stage | Requires | Durable deliverables | Exit condition / successor |
|---|---|---|---|
| 00A | Existing local docs, owner interview | Project constitution foundation, doc authority index, priority invariants and OPEN questions | Owner approves scoped foundation or records partial; manual 01 |
| 01 | Local source manifest/fingerprint, 00A | AS-IS atlas, component+edge catalogs, coverage, Phase2 investigation manifest, feature interview inventory | Source + graph references mapped; manual 00B |
| 00B | 01 features/flows, accepted prior decisions | Scenario/actor/permission/state/branch specs, ADR, open decision ledger, intent snapshot | Explicit scoped owner-approved intent; manual 02 |
| 02 | accepted intent, 01 manifest, source fingerprint | Investigations in unique INV folders; domain/cross-cutting/E2E dossiers, evidence and unknowns | Coordinator merges only validated outputs; manual 03 |
| 03 | relevant accepted decisions, 01+02 evidence | Cross-system conflict graph, gap/root-cause audit, traceability, verified vs inferred findings | Owner decisions for critical ambiguity; manual 04 |
| 04 | audit, accepted behavior, current baseline | TO-BE architecture/ADR/WP DAG, risk-proportional tests and rollback, owner approval | Explicit approved WP scopes; manual 05 |
| 05 | approved WP and permissions, source fingerprint | Code change evidence, new fingerprints, targeted validation, WP handoffs | Independent WP completion not automatic full stage PASS; manual 06 |
| 06 | 0–5 evidence and tests | Verified acceptance, metrics comparison, AS-BUILT atlas, render/source-link checks and residual gaps | Release is separate explicit authorization |

Stage/session gate identifiers: `00A→01→00B→02→03→04→05→06→RELEASE`. Do not use legacy integer phase numbers. Every phase might span many chats and models. Each new agent reads the *short* root or scoped handoff and only relevant referenced dossiers. Canonical ledger is an index to full evidence; do not paste every file into the context. Previously valid work may be reused unless relevant source/intent changes made it stale.

The coordinator is the sole writer of shared `project-ledger.json`, `state/project-state.json` and root `SESSION_HANDOFF.md`. Investigators write `02-domain-audits/investigations/<INV-ID>/`; implementers write `05-implementation/<WP-ID>/`. No invented `NONE` path. Source modifications require separate explicit Phase5 WP permission. `check` mechanically validates; a human-supported gate decision is separately recorded.
