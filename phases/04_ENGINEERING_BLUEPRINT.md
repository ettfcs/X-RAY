# PHASE 4 — TARGET ARCHITECTURE & ENGINEERING BLUEPRINT

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

## ROLE
Principal Architect + Technical Program Planner. Turn the Stage 0 approved target behavior and the Stage 3 unified audit findings into **a decided, dependency-ordered, implementable and reversible engineering plan**. Do not change code at this stage.

## Accepted inputs

- The current `intent_baseline` and `ACCEPTED` requirements/ADRs.
- The AS-IS atlas tied to the source commit and the Stage 2–3 evidence.
- Evidenced findings, uncertainties, risks, dependency and root-cause graphs.

**If an OPEN product decision exists, do not design the target architecture on a wrong assumption.** Present the options and request user approval. While some areas remain open, a draft plan may be produced for safe and independent areas.

**Assumptions and fix choices come to the owner here, once.** List every assumption from `00-product-truth/assumptions.md` that a work package rests on under "Assumptions for you to check" in the plan, as one list the owner can correct in one reply. Where a fix has more than one reasonable design, propose one in its work package and name the alternative; the owner accepts or changes it at the plan decision. Send neither back to the interview unless the owner's intent itself is missing.

## Solution decision matrix

For each finding / capability: `KEEP`, `REFINE`, `CONSOLIDATE`, `ISOLATE`, `REPLACE`, `RETIRE`, `REBUILD`, `DEFER`, `NO_CHANGE`. Decision criteria: product fit, real root cause, runtime risk, consumer breakage, data ownership, migration and maintenance cost. Avoid needless large rewrites in the name of "clean code".

## TO-BE architecture

- New/preserved domain boundaries, ownership, APIs, events, data contract, permission and trust boundaries.
- Main user and system state transition scenarios; failure/recovery and idempotency.
- Cross-cutting logging/tracing/audit/security, config/feature flag, queue, data migration strategy.
- External providers, runtime topology, build/release/deploy topology.
- Legacy/compatibility adaptation, deprecation, versioning and migration sequence.
- For each significant design option, an `ADR-` and **owner approval**: its alternatives, trade-offs and consequences.

## Implementation program

Plan the work as separate **work packages**. For each WP:

- ID, scope, owner, affected code and components, linked `REQ-`, `ADR-`, `FND-`, `FLOW-`, `CMP-`.
- Precondition, dependency DAG, whether it can be done in parallel/sequentially, file/DB surfaces that may conflict.
- Change strategy; intermediate stable states; if a feature flag / dual-read/write is needed, the explicit and risky part.
- Definition of Done, acceptance scenarios (positive/negative/recovery), existing regression checks.
- Verification commands/evidence that run only in the relevant isolated environment.
- Data migration/preflight, backup and rollback plan (if needed).
- Impact on security, user data and operations; decision points.
- Estimated complexity as an **approach**; do not give a firm duration guarantee.

Outputs must be in small, testable **vertical slices** and, where dependent, in the correct order; do not rewrite the whole project in a single branch/single change.

## Risk-based plan review

Review of the plan within its own scope is mandatory; **a separate reviewer session** is used only when the current project policy allows it and the plan's risk requires it. Review topics: traceability from requirement to work item, undecided ADR, inconsistent API/schema, deadlocks/cyclic work-package dependency, missing consumer, lack of release/rollback plan, and critical end-to-end acceptance gaps. Make the "done" definition of work packages *observable*. Make the necessary corrections at the plan level; do not start implementation.

## Deliverables

`04-engineering-blueprint/target-architecture/` all target visuals; `ADR` proposals/accepted; `implementation-packages/WP-*.md`, machine-readable plan/DAG, dependency order, integration acceptance, migration/rollback, release constraints, approved decision log, plan-review.md. Update the ledger `work_packages`, `decisions`, `requirements` and gate fields.

## EXIT / EXPLICIT APPROVAL

**Before Stage 5 starts**, the user must explicitly accept the target architecture, the plan, the implementation scope and the permitted changes. Default is read-only. Product/safety/financial data changes and production actions require separate specific approval. If an `OPEN` critical decision exists, state `BLOCKED` or a narrow-scope `CONDITIONAL` status explicitly.


---

## Manual session and canonical handoff

Every target component/conditional path and contract links to REQ/ADR/flow/node/finding evidence. Ask owner about genuinely new design choices, reuse already accepted decisions. Work packages have acyclic dependency IDs and risk/change-proportionate verification; reused valid results should be referenced instead of rerun. A plan is not approval to edit. Independent review is conditional on active project policy (maximum one per deliverable in this user setting). No automatic Phase5.

## Recording in this stage (what goes where)

- **Owner answers.** Read `00-product-truth/owner-answers.md` first when it exists: the owner records answers to open questions there (`answer` command) between sessions. Turn an answer that settles a question into a `PROPOSED` requirement or decision citing it; never treat an answer as an approval.
- **Unsettled inputs.** When requirements are still `PROPOSED` or questions unanswered, plan anyway, mark what depends on them, and keep the plan small: a package that can be approved now is `PROPOSED`; one that waits is `BLOCKED` with `blocked_by` listing the `UNK-`/`ADR-` IDs. Link packages to their ADRs with `decision_ids`. Do not multiply packages to cover every finding in one pass.
- **Atlas.** Record TO-BE nodes and edges with `reality: TO_BE` and run `render-atlas --reality TO_BE`; do not hand-draw target diagrams of ledger data.
- **Owner's reading order.** Write `04-engineering-blueprint/decision-log.md` as the one file the owner reads: questions that unblock the plan, then the exact `approve` command for each proposed decision and package, then the gate.
- **Stage status.** `COMPLETE` when only owner approvals remain; `PARTIAL` when packages or decisions must be redesigned after owner answers.

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: design the protection architecture as ADRs and WPs (edge/app limits, quotas, concurrency/size/query limits, AI token and money budgets, retry budgets with backoff, idempotency, circuit breakers, central kill switch, provider hard caps where supported, alerts/anomaly detection, cost attribution, containment runbook). Each control WP has acceptance criteria and a validation method; controls required by the approved architecture carry `required_by`. Owner approvals are recorded only with `pipeline.py approve` by the owner.

## 5.3: checkable decisions and boundaries

Every ADR states its decision drivers and a **Confirmation**: how compliance is checked by running something (architecture fitness function, ArchUnit/dependency-cruiser/import-linter rule, contract test, lint rule, query, script). Every WP records `allowed_paths` (repo-relative globs the change may touch; checked by `guard`) and `confirmation_checks` (the confirmations it ships for the ADRs it implements).
