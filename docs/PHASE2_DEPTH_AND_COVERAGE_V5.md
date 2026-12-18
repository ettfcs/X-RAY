# Phase 2 — Adaptive Investigation Depth and Evidence Coverage v5

This is a **normative audit rubric** for the already selected Phase2 scope. It does not mandate extra agents, unlimited tests or all possible paths. Read it with `phases/02_DOMAIN_DEEP_AUDIT.md`, the project policy and applicable acceptance requirements.

## A. Exact scope ownership before depth

For every important source-linked `node`, `entrypoint`, `edge`, `flow` and accepted `requirement`, define one primary investigation owner, optional corroborating CROSS_CUTTING/E2E reviewer, explicitly uncovered items and role. If a critical edge has no owner, the investigation manifest/coverage must be marked PARTIAL. A file list alone is not sufficient. Every significant dynamically registered or conditionally reachable path must be either researched or explicitly UNKNOWN.

## B. Depth scale — three different questions, not one number

1. **Mapped (discovery):** entrypoint/registration, code symbols, ownership, edges, states and branch conditions are identifiable in current AS-IS source. Mark gaps `NOT_INSPECTED`/`UNKNOWN`.
2. **Analyzed (deep review):** mechanism behavior, accepted intent and relevant contracts compared; both sides of critical interfaces and alternate/error/recovery paths assessed, with evidence linked to source snapshot. Mark hypotheses as such.
3. **Verified (observation):** representative authorized test/instrumentation evidence on identified environment, inputs and version. Do not infer from passing compilation, presence of tests, configuration or static review. `NOT_RUN` is valid, not a hidden failure.
4. **Accepted (owner/system gate):** explicit acceptance criteria backed by evidence/owner authority for the *specified scope* only. No agent may turn a structurally passing check into product acceptance.

An investigation can be deeply analyzed and still have `NOT_RUN` runtime checks. Explain the consequence instead of lowering standards or inventing PASS.

## C. Required per-scope trace

For each critical mechanism/flow record `source path/symbol + capture_id → node/flow + producer/consumer edge → linked REQ/ADR or OPEN intent → actual AS-IS behavior + significant branches → authorized observed evidence or NOT_RUN → finding/unknown → downstream affected INV`. All important conditions must have owner-controlled intent or an explicit question in 00B. Distinguish `NO_STATIC_REFERENCE` and runtime reachability.

## D. Domain-family applicability cues

| Domain type | Targeted evidence cues (apply if present) |
|---|---|
| Auth/security | Entry path to policy check, propagation/cross-service bypass, deny path, stateful sessions and trust boundary |
| API/backend/RPC | Request schema → handler → service → downstream boundary → error shape / version / idempotency |
| DB/Redis/cache | Actual read/write functions, data owner, consistency assumption, cache invalidation, rollback and migration effects |
| Queue/event/jobs | Producer/consumer schema, delivery conditions, retries, dead letters, deduplication and failure continuation |
| UI/UX/frontend | Route/screen states, actions and errors, server data transition, accepted behavior and accessibility when required |
| AI/LLM/agents | Prompt/model/tool version, tool authority, external injection boundary, routing, response handling, evaluation quality if applicable |
| Mobile/desktop/game | Lifecycle, offline/reconnect/state restoration, platform permissions, save/load and transition guards |
| Blockchain/financial | Signing authority, consent, transaction lifecycle, replay/error/compensation, external provider assumption; no live irreversible tests |
| Data/ML/realtime | Lineage, schema version, streaming/ordering/sync, model metrics and operational constraints |
| Infra/platform/ops | Deployment source versus observed runtime, health/rollback, configuration, secrets injection method and telemetry |

Any item not applicable should say **why**, not be marked complete without assessment.

## E. Contract completeness checks

For each critical cross-boundary interaction: identify producer and consumer, request/event type+schema version, optional/error states, permission and tenant context, ownership, state/data effects, sync/async/ordering, retry/recovery, source evidence and observation state. If only one side is readable, record it as `ONE_SIDED` and assign verification to adjacent investigation. E2E flow should detect contract mismatches that domain-only reports miss.

## F. Findings threshold

A finding uses `FND-ID` plus expected REQ/contract (if known), code source (capture/symbol), relevant observation and environment, expected/actual/mismatch, confidence, severity, affected flow, and next verification. `HYPOTHESIS` ≠ `REPRODUCED`. `REQUIREMENT_OPEN` is not an automatically confirmed implementation bug. An absence-of-evidence finding describes missing proof rather than asserting wrong runtime behavior.

## G. Source/intent drift and long sessions

At each checkpoint track `INV-ID`, owner, source fingerprint/capture, intent version, scope complete/incomplete and evidence. New local source content or changed accepted behavior triggers impact-based staleness; valid unchanged scope is not re-executed. A coordinator consolidates after checking machine references and source/intent provenance. Shared file updates obey a single active writer even with multiple read-only models. Deep audits may span many sessions without starting Phase3.

## H. Exit review questions

- Are all critical paths/interfaces in assigned scope either analyzed with source evidence or marked openly incomplete?
- Are happy, conditional, negative and recovery paths assessed where relevant, without a fabricated universal test count?
- Does each critical claim point to a precise versioned code/decision/test source?
- Were actual tests run only with authority and with inputs, environment and results recorded?
- Are adjacent domains and E2E owners aware of unresolved boundary assumptions?
- Can the next model resume from compact handoff and referenced files without guesswork?

Any NO for an applicable critical question is `PARTIAL`/`BLOCKED`, not `COMPLETE`.
