# Behavior Spec `<SPEC-ID>` — `<Feature>`

- Project, version, status, owner approval, date
- Source documents and refs, related REQ/ADR and current code nodes
- Actors/roles and permission matrix
- Purpose, in-scope/out-of-scope
- Trigger, preconditions, invariants

## States and transitions

| From state | Event/condition | Guard/permission | Action | Side effect | To state | Failure fallback | REQ | Test |
|---|---|---|---|---|---|---|---|---|

## End-to-end intended sequence

Actor → entry/gateway → auth/permission → domain → optional AI/tool/external → DB/event → result/notification/UI. Mark all conditionally executed steps with explicit predicates and their alternative path.

## Branch matrix

| Case | Preconditions | Trigger | A then optional B/C/D | Expected data changes | User response | Timeout/retry/cancel/recovery | Owner decision status | Acceptance scenario |
|---|---|---|---|---|---|---|---|---|

## Data and interface contracts

Request/response schema, events, version, producer/consumer, state ownership, authorization and privacy, observability expectations.

## Open questions and decisions

Record unresolved requirements; never infer from implementation.

## Acceptance criteria

Given/When/Then for success, denied, invalid, duplicate, timeout, partial failure, recovery, concurrency (where applicable). Every criterion has a REQ-ID and later a VER-ID.
