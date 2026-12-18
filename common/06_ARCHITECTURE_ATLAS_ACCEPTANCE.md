# Living Architecture Atlas — Definition of Done

After Stage 6, the target is not a single PDF but a referenced and updatable system map.

**Mandatory views:** L0 System Context, L1 domains, L2 service/module, L3 internal mechanisms, L4 end-to-end sequence+DFD, L5 deployment/runtime, L6 navigable master index; project-specific game/mobile/AI/chain architectures. `source-defined` and `observed` relationships are shown differently.

**Every node:** stable `CMP/SYS` ID, name, responsibility, source path/symbol/commit, linked REQ/ADR, subsystems, conditional activity, evidence IDs.

**Every relationship:** from/to, `CALLS/IMPORTS/PUBLISHES/CONSUMES/READS/WRITES/REGISTERED...`, condition, direction, contract, context, evidence; a dynamic/hypothesis/unknown distinction.

**Every significant flow:** trigger/actor/precondition, normal branch, alternative, timeout/retry/cancel/recovery, auth boundaries, data state changes, user-visible result and code + acceptance scenario links. Do not claim that all flow branches were live-tested; show the verification scope.

**Navigability:** Main atlas → domain → component → mechanism → source/evidence. Produce HTML + SVG/search/filter/zoom if supported; if not, create interlinked Mermaid/SVG and an index. Source code references stuck at an old commit are a freshness problem.

**Three-view comparison:** AS-IS baseline ↔ owner-approved TO-BE ↔ AS-BUILT implementation and, if any, AS-OBSERVED evidence. Changed nodes/edges, new/deprecated flows, mapping problems and risks are reported.

**Final Gate:** coverage per domain/flow, evidence ref integrity, acceptance scenario traceability, unresolved unknowns, old-vs-new differences, outstanding risk. Do not say 'full verified' before the relevant areas are completed.

## Operational acceptance procedure

Run `tools/validate_atlas.py <atlas-directory>` for existence, SVG XML integrity and static local-link checks. Then, where a browser is available, check actual render, zoom/pan, search/filter and navigation from master to domain to component to source and verification evidence; record screenshot/manual proof and environment. A static link check is not browser verification; mark unavailable functions NOT_RUN. Diagrams must ship with editable sources (`.mmd`, `.dot`, diagrams-as-code, or equivalent) and viewable HTML/SVG/PNG/PDF. Every link must identify a real project-relative source path and its associated baseline; remote web links cannot be assumed available.

## 5.2: generated atlas

`pipeline.py render-atlas --reality AS_IS|TO_BE|AS_OBSERVED|AS_BUILT` regenerates an offline atlas (index.html with filterable tables and anchors per record, Mermaid sources for L0/L1/L2, L4 flow sequences and a financial-safety overlay, data.json) from the ledger and runs the static checker. The ledger is the single source; hand-written narrative and extra diagrams may sit beside the generated folder but must link to ledger IDs. Browser rendering of Mermaid remains NOT_RUN unless separately checked.
