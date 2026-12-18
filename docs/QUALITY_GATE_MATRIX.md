# Quality Gates — Manual Seven-Stage System (5.2)

| Boundary | Mandatory artifact or supported partial state | Owner/engineering approval | What must not be faked |
|---|---|---|---|
| 00A → 01 | Read/authority-indexed docs, mission/invariants, owner cost appetite and open questions | Accepted scoped foundation or explicit authorized partial discovery | Historical proposal ≠ accepted current intent |
| 01 → 00B | Captured local-source AS-IS tree, typed edges, branches, generated L0–L6 atlas, coverage, cost-bearing inventory + financial concern record and three-lens investigation manifest | Coverage review | Diagram/file count ≠ runtime correctness |
| 00B → 02 | Owner-referenced feature×actor×branch×state×permission×recovery specs; linked acceptance | Scope-specific accepted intent, unresolved recorded | Code ≠ owner product intention |
| 02 → 03 | Source-linked DOMAIN/CROSS_CUTTING/E2E dossiers, dual-boundary contracts, conditional/error/recovery paths, observations/NOT_RUN and incomplete coverage | Coordinator's evidence review | Tests not run ≠ PASS; unchecked critical interfaces ≠ COMPLETE |
| 03 → 04 | Unified evidence, root causes, legitimate-vs-duplicate ownership decisions, REQ/flow links | Owner for unresolved product decisions | Single dossier report ≠ global truth |
| 04 → 05 | Accepted TO-BE, ADR, executable WP dependency DAG, risk/rollback/test plan | Explicit owner permission to modify approved WP scope | Engineering plan ≠ source-write permission |
| 05 → 06 | Approved scope changes, source diffs, proportionate tests, migrated evidence, blocked residuals | Verified change within authorized scope | Running tests ≠ real product acceptance |
| 06 → RELEASE | Acceptance evidence, AS-BUILT and observed comparison, readable navigable atlas, performance/AI-eval as applicable; **mechanically:** no open P0/P1 (or listed on CONDITIONAL / owner-accepted with expiry), financial concern assessed, required controls VERIFIED | **Separate release authorization** | Static atlas validator ≠ browser QA; release ≠ implicit |

## Controlled re-entry

When critical product intent changes, **manually** return affected scope to 00B; when a new important AS-IS node/edge appears, to 01; when Stage5 requires an unauthorized architectural change, to 04; when Stage6 fails a contract/root cause or code acceptance, to 03/04/05 as applicable. Preserve evidence history and mark only impacted parts STALE. See canonical state/return table in `orchestrator/MASTER_ORCHESTRATOR.md`.

**Gate semantics:** Passing `tools/pipeline.py check` or `tools/verify_prompt_contract.py` is only a structural result. `CONDITIONAL` is not blanket permission, and missing critical evidence remains `PARTIAL`/`BLOCKED`; only the human-selected next phase may start.

**Authority (5.2):** every PASS/CONDITIONAL in this table, every WP approval, accepted REQ/ADR, risk acceptance and APPROVED intent is an owner approval record created with `pipeline.py approve` (`state/approvals.jsonl`). Under `approval_enforcement: ENFORCED`, `check` and `prepare` reject authority that is not bound to such a record. Stage-completion gates are never blocked by open risks; only `06 → RELEASE` applies release-readiness rules.
