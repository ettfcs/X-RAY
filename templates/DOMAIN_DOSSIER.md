# Domain Deep Audit Dossier — INV-<ID> (canonical v5)

**Header**
- Project ID / source ID; exact `capture_id` + local source `fingerprint`; Git metadata if available, not authoritative
- Investigation ID / type (`DOMAIN | CROSS_CUTTING | END_TO_END`) / primary owner / session / date / source policy
- Accepted intent version + manifest-listed documents actually read; open or stale decisions
- Primary scope: paths, node IDs, flow IDs, entrypoints, REQ/ADR and exclusions; connected INV owners
- Status: `NOT_STARTED | IN_PROGRESS | PARTIAL | COMPLETED | BLOCKED`; session status separately

## 1. Responsibilities, entrypoints and system boundary

State the exact bounded responsibility and how entrypoints register and reach implementations. List critical nodes/interfaces by stable ID; source symbols and conditional activation; note unreachable-looking paths as hypothesis, not dead-code proof.

## 2. AS-IS internal mechanism and branch mapping

`Actor/trigger → guard → handler → service/state → data/event/tool/provider → result/side-effect → consumer`. Include real source-defined branches, conditions, timeout/retry/cancel/recovery and failure behavior, and links to editable sequence/state/DFD diagrams.

## 3. Intended versus coded versus observed — **separate realities**

| REQ/ADR or OPEN | Intended behavior & conditions | AS-IS source path/symbol and capture | AS-OBSERVED command/log/environment or NOT_RUN | Gap, confidence & affected flow | Evidence ID |
|---|---|---|---|---|---|

## 4. API/data/event/interface contract matrix

| Producer→Consumer & peer INV | Contract/version and branch | Guard/auth/tenant context | DB/cache/state effect | Retry/timeout/recovery | Source evidence | Observed state |
|---|---|---|---|---|---|---|

Mark `ONE_SIDED` explicitly when the opposite contract was not inspected.

## 5. Applicability and deep-review coverage grid

| Scope node/edge/flow/REQ | Discovery COMPLETE/PARTIAL/... | Review COMPLETE/PARTIAL/... | Verification COMPLETE/PARTIAL/NOT_INSPECTED/N/A | Acceptance status | Evidence / missing reason / owner |
|---|---|---|---|---|---|

Assess the relevant dimensions from `docs/PHASE2_DEPTH_AND_COVERAGE_V5.md`: reachability, mechanism, intent, interface, data, trust, branches, observation, impact and traceability. Do not infer global coverage by file count.

## 6. Findings and test/verification evidence

Every FND includes category, status (`HYPOTHESIS/EVIDENCE_BACKED/REPRODUCED` as appropriate), scope, expected/actual, environment and reproduction constraints, severity vs priority, evidence IDs, counter-explanation, and next action. Store executed command, seed/fixture, source/intent version, safety authorization, results, failures and NOT_RUN reasons. No unsupported PASS.

## 7. Cross-domain handoff and contradictions

List source-linked upstream/downstream edges, primary owners, missing peer confirmation, conflict IDs, duplicate-looking but unproven mechanisms, and 00B questions. Preserve other agents' contrary evidence; the coordinator adjudicates in Phase3.

## 8. Completion decision and next-session resume

Document `COMPLETED/PARTIAL/BLOCKED` with checklist evidence, exact unresolved coverage, impacted accepted scenarios, stale sources, artifacts and the next manual scoped task. One dossier can be finished while its phase remains incomplete. No code changes and no automatic next phase.
