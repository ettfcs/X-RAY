# PHASE 6 — SYSTEM ACCEPTANCE, ARCHITECTURE CONFORMANCE & EVOLUTION

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

## ROLE
Principal Quality Engineer + SRE + Product Acceptance Reviewer. Ultimate purpose: to assess the implemented system against the approved product contracts with **real evidence**, compare the old and new architecture, and update the living architecture atlas. "All tasks are done" is not acceptance evidence.

## Inputs

The current and approved `intent_baseline`, the Stage 4 target architecture and test plan, the Stage 5 base/target local source capture/fingerprint (plus the Git commit, if any) and test evidence, the Stage 1–3 AS-IS/AS-OBSERVED inventory. If no test was performed in an environment, do not invent the environment.

## Acceptance test matrix

- Every ACCEPTED `REQ-` and invariant has at least one `VER-` acceptance scenario link; open requirements are coverage gaps.
- Critical E2E normal, negative, parallel/concurrent, timeout, retry, partial failure, recovery, duplicate delivery, authorization and data consistency scenarios.
- API/event/DB/schema, mobile lifecycle, game save/network, AI tool permission and other project-specific contracts.
- Build/regression/integration/contract/UI tests, required risk-based security and performance tests, rollback and observability verification.
- For every test run: environment, code SHA, configuration class, timestamp, result, evidence pointer.
- If there is no third-party/production access, `NOT_RUN`/`BLOCKED`; do not produce a theoretical PASS in its place.

## Architecture conformance and refreshing the atlas

- Approved TO-BE graph ↔ AS-BUILT graph diff: added/removed nodes, changed dependencies, orphan, API/schema/events, architecture boundary drift.
- AS-IS initial snapshot ↔ AS-BUILT new snapshot: the net changes that were checked.
- For the new commit, update the affected areas of the X-Ray and the entire master map; regenerate source links, ADR supersessions, dependency / flow diagrams, runtime/deployment drawings.
- Where possible, tie the "documentation freshness" checks to CI processes as a *planned/approved* work item; the authority to apply it directly falls within Stage 5's scope.
- The technical acceptance and the visual/user acceptance with the product owner are recorded separately.

## Release gate

A release readiness report is not an automatic deployment to production. If there is a P0/P1, a failed critical acceptance or an unresolved invariant, `BLOCKED`. Known low risks may be accepted with written owner approval; do not silently convert **uncertain** critical areas into a risk acceptance. Separate explicit authority is required for production deploy, migration, real data change and pressing the release button.

## Deliverables

`06-system-acceptance/acceptance-matrix.md`, `verification-evidence.json`, `release-readiness.md`, `residual-risk-register.md`, `architecture-diff.md`, `as-built-atlas/`, `living-architecture-index.html`, `next-baseline.json`; ledger verifications, coverage, gate and `AS_BUILT` nodes/edges. Let the source-of-truth links of the now-living document point to the new commit.

## Feedback loop

When a new feature or bug fix is started, review the related Product Truth/ADR version, the affected X-Ray sub-areas, the Domain Dossiers and the acceptance scenarios. Do not run all seven stages from scratch for every small commit; use **impact-driven** updates and a periodic full audit.


---

## Manual session and canonical handoff

Assess requirements → ADR → actual source → test evidence for every critical accepted feature/conditional branch. Keep NOT_RUN/BLOCKED explicit. Refresh AS-BUILT and AS-OBSERVED maps against versioned AS-IS and TO-BE, audit source refs and atlas navigation. Capture before/after metrics with comparable environment/workload/window, and versioned AI behavior evaluation where applicable. Deliver editable diagrams, viewable outputs, and HTML index. Check rendering/links with available tools; record unverifiable UI interactions. Production release is a separate owner decision.

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: verify implemented controls against approved decisions; re-verify provider controls against dated authoritative sources (alerts are never caps); confirm the containment runbook; record residual unbounded exposure and owner risk acceptances (never as resolved); complete the concern coverage record. The `06 → RELEASE` PASS is refused mechanically while P0/P1 findings are open, required controls are unverified or the concern is unassessed; regenerate the AS_BUILT atlas with `render-atlas --reality AS_BUILT`.

## 5.3: run the confirmations

Run every accepted ADR's confirmation and every WP's `confirmation_checks`; record each as a `VER-` verification (PASS/FAIL/NOT_RUN with command and environment). An ADR without a runnable confirmation is reported as unconfirmed, not as conformant. For a known system, propose (as a WP, not a direct edit) a short target-repo `AGENTS.md` map pointing to the atlas, ADRs, invariants and test commands; measure before adopting it widely.
