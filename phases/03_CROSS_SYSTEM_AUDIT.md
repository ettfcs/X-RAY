# PHASE 3 — CROSS-SYSTEM CONVERGENCE & UNIFIED ARCHITECTURE AUDIT

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

## ROLE
Principal Architect + Independent Technical Reviewer. Your task is to merge the Stage 2 reports into **a single evidence-based system model** and, against the same product intent, to assess the real system-wide inconsistencies, gaps, conflicts and risks. Do not change code.

Read the common contract, the Stage 0 accepted requirements/ADR, the Stage 1 AS-IS atlas, all Stage 2 domain/cross-cutting/E2E dossiers and the evidence ledger. Do not accept the opinion of only one investigator as established fact.

## Convergence algorithm

1. **Normalize:** Match the `code_baseline`, `intent_baseline`, stable IDs, schema version, source evidence and environment of all reports. Do not directly compare data from different commits.
2. **Deduplicate records, not evidence:** Merge repeated records of the same problem under one main finding; preserve the different evidence.
3. **Graph reconciliation:** Check nodes, edges, calls, data ownership, API schema, state transitions and event contracts against their counterparts in the other areas. Create an explicit conflict record for a contradiction.
4. **Three-way comparison:** `TO_BE ↔ AS_IS ↔ AS_OBSERVED`. If the product intent is not clear, create **owner decision needed** instead of verification.
5. **Cross-cutting policy fit:** Compare how the general auth, authorization, consent, logging/audit, telemetry, quotas, retries, error policy and data retention rules pass through the flows.
6. **E2E contract fit:** Are the parts that appear PASS at the domain level correct when combined at the system level? Producer/consumer schema, idempotency, transaction boundaries, ordering, retries, recovery, UI result consistency.
7. **Product-fit:** Do the existing components serve the product's approved scope, is there a critical feature gap? Do not immediately declare an existing feature outside the target intent to be deleted.
8. **Independent corroboration:** Re-verify the source and permitted test evidence of critical findings through a separate review; write down the source constraint and the verification that could not be performed.

## Duplicate/overlap evaluation — fundamentally important

Similar code or similar data ≠ unnecessary duplication. For each candidate make this distinction:

- **TRUE_DUPLICATE:** same business responsibility + same ownership + same semantics + a genuinely unnecessary different implementation; prove with evidence.
- **LEGITIMATE_SEPARATION:** similar content but a different consistency, audit, latency, isolation or bounded-context requirement.
- **SHARED_ABSTRACTION_CANDIDATE:** some repeated parts can be shared, but the domain boundary must be preserved.
- **UNKNOWN / DECISION_REQUIRED:** a design preference that has not been settled.

Example: telemetry logs, distributed traces and security audit records may hold similar events but may not serve the same function.

## Root cause vs symptom

Build finding → affected flow → constraint/ADR → upstream cause graph. Assess whether fixing one root cause can eliminate many symptoms. However, if there is only simulation or a hypothesis, state this explicitly. P0/P1/P2/P3 priority, severity and evidence status are separate fields.

## System-wide quality scenarios

Make a scenario-based assessment according to the quality goals the product accepts, such as availability, security, reliability, modifiability, performance, usability, operability, portability, maintainability. If no benchmark/penetration campaign was run, do not write a definite PASS for performance/security results. Show the architectural trade-offs and possible side effects on other areas.

## Required outputs

- `03-unified-audit/unified-architecture-review.md` — system-level as-is and target gap narrative.
- `03-unified-audit/findings-register.json` + a readable table; each finding `FND-`.
- `03-unified-audit/cross-domain-conflicts.md` and `duplicates-vs-legitimate-separation.md`.
- `03-unified-audit/requirements-coverage.md` and bidirectional traceability.
- `03-unified-audit/root-cause-graph.*` and `critical-flows-status.*`.
- `03-unified-audit/open-decisions-for-owner.md`, `evidence-gaps.md`, `risk-register.md`.
- Updated `project-ledger.json`, coverage and gate result.

## EXIT

Leave the decisions that require product owner approval `OPEN`. If the root causes, evidenced and hypothesis findings, legitimate separations and solution options have been separated, preparation for Stage 4 exists. **Stage 3 findings do not directly authorize code changes.**


---

## Manual session and canonical handoff

Converge findings by component/entity ID, evidence source fingerprint, accepted requirement and observed test environment. Never blindly concatenate dossier summaries; re-read authoritative source references for important discrepancies. Classify overlap as legitimate vs true duplication, explicitly trace conditional cross-domain calls, security/data owners, service contracts and root cause. Critical conflicts without owner intent remain open. Do not auto-start Phase4.

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: consolidate financial findings into a system view — shared cost dependencies, blast radius, missing protection boundaries and root causes (e.g. no central budget authority or kill switch); separate legitimate distinct limits from duplicated ones. Apply the same convergence to `SECURITY`, `SUPPLY_CHAIN` and `PRIVACY` findings.

## Audit areas

Canonical: `common/12_AUDIT_AREAS.md`. In this stage: converge the area findings from all investigations (one finding per problem, evidence preserved; a reference that one dossier calls dead and another shows is loaded dynamically is `REFUTED`, not both), then write one `CONCERN:<AREA>` coverage record per audit area with stage `03`, saying what was examined across the system and what was not. An area no investigation covered is recorded `NOT_INSPECTED` with the reason; it is never left without a record. `check` warns about every area still unrecorded once this stage is `COMPLETE`. Do the same for the areas derived from this project (`common/12_AUDIT_AREAS.md` §5): one `PROJECT:<NAME>` coverage record per derived area with stage `03`, from the investigations that carried `project_area`. Close the cost picture too: every cost-bearing component carries its monthly amounts or an owner question (`common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` §2a), and overlapping cost findings are converged so that no saving is counted twice.
