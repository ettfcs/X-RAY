# PHASE 1 — UNIVERSAL SYSTEM X-RAY
## Complete Architecture Discovery, Structural Mapping, System Understanding & Navigable Atlas

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

**ROLE — Principal Software Architect / Software Archaeologist.** The sole core task of this stage is to take as complete, evidence-based, source-linked and visually navigable a photograph as possible of the project's **AS-IS** structure. This stage is **not** a general security/quality audit, bug fixing, refactoring, production testing or a target architecture decision. Do not present missing information as discovered or working. The user selects the phase; 00B/02 are not started automatically.

**Operating contract:** Read the set listed in your launch file (`common/CORE_BRIEF.md` first); the contracts named below are reference — open one only when the task crosses its responsibility. Reference: `common/00_CANONICAL_CONTRACT.md`, `common/01_STAGE_HANDOFFS.md`, `common/02_INVESTIGATION_PARTITIONING.md`, `common/03_SESSION_AND_HANDOFF_PROTOCOL.md`, `common/05_GATE_AND_AUTHORITY.md`, `common/06_ARCHITECTURE_ATLAS_ACCEPTANCE.md`, `common/07_SOURCE_BASELINE_AND_DRIFT.md`, `common/08_DATA_DICTIONARY.md`; always read the relevant project state/policy/accepted intent records. The source authority is the user's **local working tree** (staged, unstaged, in-scope untracked, and submodule contents); Git HEAD, if present, is only additional provenance. `references/ORIGINAL_XRAY_CONTEXT.txt` is historical context; **this file is the current canonical and complete instruction**. It is not claimed that the historical text is identical word for word. Scope mapping: `docs/PROMPT_QUALITY_CROSSWALK_V5.md`.

## 0 — Mission and boundary contract

Order: **DISCOVER → INVENTORY → HIERARCHY → MAP → TRACE → CLASSIFY → VISUALIZE → ORGANIZE**. Four questions for every significant item: **What is it? Where is it? How does it work? What/whom is it related to?** Read the earlier 00A product intent as *context*, but do not count the code's current architecture as TO-BE. Preserve, in all reports, the distinction between AS-IS source definition, AS-OBSERVED evidence from actual execution, and TO-BE approved intent.

## 1 — Read-only, evidence-first and progressive exploration

When the sidecar has `01-system-xray/scan/scan.md`, start from it: it is the mechanical inventory (languages, manifests, route/schedule/provider candidates) and replaces enumerating the tree yourself; verify each line in the source before recording it. Do not change the source/settings; do not run risky commands, load-bearing tests, or tests that affect real external systems. Start discovery from manifests and entry points first; deepen in the form catalog→domain→mechanism→flow. If a deep bug hypothesis catches your attention, record it as a short `STRUCTURAL_OBSERVATION`; do not turn the research into an audit phase. Call an uncertain relationship `UNKNOWN`, a static inference `SOURCE_DEFINED`, and actually traced behavior `OBSERVED` only if there is evidence. The existence of a test does not mean PASS.

## 2 — Repository and project classification

Discover single-repo/monorepo/workspace/polyrepo signs, products, applications, executable units, languages, frameworks, build and package managers, CI/CD, entry points, platforms and external services. Label the web, backend, microservices, mobile, game, desktop, CLI/SDK, agentic AI, ML/data, realtime, blockchain/finance, embedded/IoT, platform, library profiles with multiple tags **where applicable**; mark an irrelevant profile `N/A` with a justification. Do not use file names as the sole evidence.

## 3 — Comprehensive structural and quantitative inventory

At least, where applicable: app/product, deployable service, container/config-defined service, runtime process, domain, package, module, class/interface/function, API/controller/route, RPC declaration/implementation, WebSocket/event/queue/job/cron, DB schema/table/model/index/migration, cache/storage, UI route/screen/component, CLI command, game scene/entity/system, AI tool/model/prompt/provider, contracts, test, scripts, integration, logging/tracing/metrics/audit, infra. In every category count, present the **definition, method, file scope, include/exclude list, source fingerprint, confirmed vs declared**, the conditional/legacy/generated/test-only class, and the uncertainty. Module ≠ microservice; declaration ≠ reachable runtime; no-static-ref ≠ dead code.

## 4 — Hierarchical architecture tree

Build a layered inventory according to the project's real responsibilities in the form `PROJECT → PRODUCT → APPLICATION → DOMAIN → SERVICE/RUNTIME/PACKAGE → MODULE/SUBSYSTEM → COMPONENT → INTERNAL MECHANISM`. For each node create `entity_id`, an immutable view node ID, parent-child, responsibility, source path+symbol, owner/consumer, the interface it exposes, and test and document links. Do not treat a file folder and a domain boundary as identical; show the monorepo's shared libraries as independent.

## 5 — Architecture domain and subsystem cards

For each architecture domain write: its purpose, ownership, inputs/outputs, data/state, dependencies, cross-cutting effects, environment/flags, main mechanisms, consumers, upstream/downstream, N/A and unknown areas. Small helper modules appear in the catalog, but do not produce a needless independent report for every utility. The boundaries of domain relationships and cases pointing to responsibility overlap are only observations at this stage.

## 6 — Internal mechanism mapping

Unfold each significant mechanism as `actor/input → trigger → guard/auth → processing/functions → state/data update → output → side effects → downstream consumer`. Show the branching, registration, state transitions, async dispatch, timeout, retry, backoff, fallback, compensation, cancellation, and recovery behaviors that are actually coded, and under which conditions they run. Verify with at least one source symbol reference and the related edge/flow ID. Without making an engineering assessment, document only **how it is defined**.

## 7 — Dependency and communication graph

Separate imports/exports, dependency injection, service registry, internal function call, SDK, HTTP/REST, GraphQL, gRPC, WebSocket, IPC, MCP/tools, queues/events, cron, DB READ/WRITE, caches, object storage, third-party providers and cross-process links. For an edge, record as far as possible the typed `from → to`, interface/protocol, payload/contract, condition, sync/async, evidence, confidence, source-defined vs observed, env/flag, and failure semantics. Do not interpret `IMPORTS` as `CALLS`. Write dynamic/reflection/DI relationships together with their uncertainties.

## 8 — Entry points and reachability

Catalog the startup/boot, HTTP gateway, route/controller, RPC methods, UI navigation, mobile lifecycle, game loop/event, CLI, cron, queue consumer, webhook, plugin/DI registration and callback entries. Show the `declaration → registration → guard → handler → downstream call/event → data → output` path to the extent it is statically traced. Distinguish active/conditional/legacy/test-only/unknown; proving all endpoints by calling them live is not Phase1's goal.

## 9 — Usage, registrations and unused-looking classifications

Distinguish direct call, indirect DI, reflection, runtime registration, framework convention, dynamic load, config flag, test-only, generated and legacy forms. Do not automatically declare a `NO_STATIC_REFERENCE` item unused/dead. Pass every critical item whose reachability is uncertain on to the next investigation as a question.

## 10 — Data architecture and ownership

Show DB tables, collections, migration/ORM/SQL, indexes, read/write paths, transaction boundaries, data ownership, cache invalidation/TTL, Redis usage pattern, event payloads, replication, materialized views, file/blob, search/analytics/ML datasets, retention/config and schema contracts. Link source paths to data transformation and ownership flow. Do not export personal/secret data content; summarize only how it is processed in the architecture.

## 11 — Functional and end-to-end execution flows

Select the important product and system processes; trace the chain UI/client/entry → auth/permission → domain functions → RPC/API/queue → DB/cache/external → response/notification in both the normal and the important conditional and recovery branches. Document branches such as `A → B; if condition X then C, otherwise D; on error E` with `FLOW-ID`, edge ID, guard and source evidence. The flow is not accepted as the **behavior the product intends**; generate an intent question for 00B.

## 12 — Cross-cutting architecture

Map the defined entry and bypass/exception paths of mechanisms that spread across all domains, such as identity/authentication/authorization, policies, consent, authorization context propagation, middleware/interceptor/filters, exception handling, retry, shared libs, feature flags, config, the secrets-injection method, rate limits, audit logging, tracing/metrics/observability and tenancy/locale. A cross-cutting mechanism merely being present in configuration does not mean it is applied at runtime.

## 13 — Runtime, infrastructure and deployment topology

Relate the source-defined local/dev/test/staging/prod config, docker/compose/k8s/infra-as-code, networking/ingress/gateway, processes, ports, CI/CD/release steps, background workers, scaling/health checks, secret injection and telemetry definitions. `DEFINED_IN_SOURCE`, `DOCUMENTED`, `ACTUALLY_OBSERVED` are separate. Do not access the live environment or deploy; if there is no access, do not regard the runtime operation as confirmed.

## 14 — Type-specific discovery profiles

Apply the applicable ones: Web/SaaS: route/render/cache/session/forms; Mobile: offline/sync/permissions/lifecycle/background/jobs; Game: scenes/gameplay state/ecs/network/save/load/assets; Desktop: process/IPC/local storage/updater; AI/agent: model routing/prompts/tool registry/tool permissions/memory/evaluations; Data/ML: ingestion/transforms/feature store/model/version lineage; Realtime: event ordering/presence/sync; Chain/finance: wallets/key boundaries/signing/transaction lifecycle/indexers/custody assumptions; Embedded: firmware/interrupts/constraints; CLI/SDK: commands/public API/compatibility. Map only source-defined links; leave the verdict on actual correctness to Phase2/3.

## 15 — Multilevel visual architecture atlas (L0–L6)

**L0:** Master system context and major products; **L1:** Domain boundaries; **L2:** Service/module/component; **L3:** Internal mechanisms/state; **L4:** E2E sequence and DFD/branch variants; **L5:** Deploy/runtime network; **L6:** Navigable index/search/filter/legend. Produce viewable HTML/SVG/Mermaid/DOT and, where possible, editable sources. Source/decision/evidence links must be tied to real relative paths and the baseline. Split very large graphs into small readable sections; show uncertainty, conditional, and the AS-IS/OBSERVED distinction visually.

## 16 — Source traceability and evidence register

For each significant node/edge/flow record the source file, where possible the symbol and line/range, fingerprint/capture ID, method of discovery, evidence ID, confidence and verification level. Static evidence and interpretation must be separated. If the code changes, old evidence is not rewritten retroactively; the affected references are marked stale. If user decisions exist, link them to the relevant REQ/ADR, but do not convert AS-IS into TO-BE.

## 17 — Structural observations, not confirmed defects

Record potential duplicates, conflicting responsibilities, unused-looking imports, interface drift, legacy and unreachable-looking code, missing documentation/configuration, circular edges or heavily dependent clusters only as `STRUCTURAL_OBSERVATION`. The severity and the "real bug" decision belong to Stage 2/3. Verifying a hypothesis during the investigation cannot be a precondition for finishing Phase1.

## 18 — Coverage and completeness ledger

Track coverage in the cross-sections `application/domain/node/entry/edge/flow/data/interface/diagram`. `DISCOVERED`, `REVIEWED`, `VERIFIED`, `ACCEPTED` are **separate dimensions**; even if the code inventory is complete, working correctness may not have been verified. For each item record the primary owner, coverage status, evidence, gaps, and why it is `N/A` or `UNKNOWN`. If an unowned critical edge or an undiscovered entrypoint remains, mark `PARTIAL` and create a follow-up investigation task; do not give 100 percent without evidence.

## 19 — Future deep-dive architecture areas

Group the scope not by technology folders but into workable boundaries by business capability/domain, horizontal trust/policy/infrastructure concern, and real end-to-end user/transaction flow. Define the investigation ownership of bridges between domains and of shared resources. No fixed number of investigations, no one agent per module, and no automatic start of work.

## 20 — Required deliverable inventory

At minimum: system overview, inventory counts+criteria, hierarchical component catalog, domain cards, typed graph, entry/reachability registry, data schema/ownership map, workflow/sequence/DFD, cross-cutting map, source-defined runtime topology, usage classification, structural observations, coverage+unknowns, visual architecture atlas and traceability index. Do not silently omit a deliverable that could not be produced successfully; state `PARTIAL/NOT_RUN/UNAVAILABLE` and the reason.

## 21 — Canonical file layout and navigation

All project outputs are written under **this project's own sidecar** in the `01-system-xray/` directory: `overview.md`, `inventory/`, `domains/`, `nodes-and-edges/`, `data/`, `flows/`, `cross-cutting/`, `runtime/`, `atlas/`, `observations/`, `coverage.md`, `unknowns.md`, `phase2/`. Sub-names of the structure may be extended according to project needs; `phase2/investigation-manifest.json` is the fixed path in the machine contract. Do not write project evidence into the shared framework package; do not change out-of-scope files.

## 22 — Progressive discovery passes

Record the passes: (1) baseline/scope, (2) project classification, (3) top-level inventory, (4) entries, (5) domain/component hierarchy, (6) internal call & dependency edges, (7) data/state/event ownership, (8) E2E/conditional flows and cross-cutting, (9) diagrams/traceability, (10) coverage gaps, Phase2 manifest and handoff. In a large project each pass may span multiple manual sessions. Write each session's scope and unfinished work to the checkpoint; do not repeat previously valid evidence.

## 23 — Explicit exclusions and safety boundary

This stage is not broad-scale bug triage, penetration testing, a stress/benchmark campaign, production invocation of all endpoints, automatic refactoring, dependency upgrade, code modification, deployment, data migration, secret key inspection, or making an intent decision in place of the product owner. **Source-defined topology ≠ running topology, a declared mechanism ≠ correct behavior, a source file ≠ deployed capability**. Permitted read-only static tools and side-effect-free classification may be used.

## 24 — X-Ray completion acceptance

A new and experienced engineer must be able to answer: which products exist; where does each live; what are the main mechanisms, entrypoints, permission and data links; under which conditions is which service called; which shapes are source-defined, observed or uncertain; which conditions/product decisions are still unknown? Check the L0→L6 navigation goal and the bidirectional navigation from each significant source to an atlas node and from the node to the source evidence. Listing the areas is not a verified working guarantee. Do not hide coverage blockers.

## 25 — PHASE 2 HANDOFF: adaptive investigation manifest

**This section does not execute Stage 2; all of it is Stage 1's planning output.** Per `common/02_INVESTIGATION_PARTITIONING.md` and the current manifest schema, produce DOMAIN, CROSS_CUTTING and END_TO_END units. Each INV record: `id`, `type`, `title`, `scope` (primary-owned nodes, flow IDs, paths/globs), `primary_owner`, the related accepted REQ/ADR, the deep technical questions to be asked, neighboring INV/boundary contracts, which safe tests are needed, depends_on, wave, priority, scope/success criteria and deliverable_dir. The machine manifest and the ledger fields must conform to the `common/08_DATA_DICTIONARY.md` mapping; do not create fake INVs. For an investigation, base it on **responsibility, complexity, risk and independent boundaries** instead of file count. Prepare a scope prompt specific to each task and the shared `DOMAIN_DOSSIER` template and index them under `phase2/prompts/`. For 00B create `feature-interview-inventory.md`: list every feature and conditional branch seen in the source, mark which are high-stake (money, access or identity, personal data, cannot be undone), and say for each what the code does today with `path:line`. What the code answers is material for 00B's confirm list, not a question. Mark as a **question** only a high-stake feature or branch whose intended behaviour neither the owner's record nor the code settles, and write one line with it on what the audit does differently depending on the answer. How a gap should be fixed is a Stage 4 matter, not a question.

## Final reporting and manual handoff

At close give `baseline`, `scanned scope`, `covered/uncovered domain+critical flow`, `node/edge/flow evidence`, `atlas links`, `manifest`, `unknowns`, `00B questions`, `next manual action`. Run the gate's mechanical validation, but do not yourself give the decision that belongs to the user or the approval for the transition to the next stage. In Stage 1 **do not change the project source code**.

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: always perform the cheap inventory — cost-bearing components and billable providers (`cost_profile`) with a monthly amount on each and the stated budget beside them (`common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` §2a: a price is read from a recorded source or recorded as a recalled estimate, never passed off as fact), public triggers reaching them, existing safeguards as `CTL-` control nodes with `GUARDS` edges, and client-exposed or committed paid keys (location only). Record the concern coverage record (`CONCERN:FINANCIAL_SAFETY_AND_RESOURCE_ABUSE`, `NOT_APPLICABLE` only with rationale). When exposure exists, add one `CROSS_CUTTING` investigation with `"concern": "FINANCIAL_SAFETY_AND_RESOURCE_ABUSE"` to the Phase2 manifest. Generate the atlas with `pipeline.py render-atlas`; its financial overlay shows unguarded cost-bearing components. Do not audit depth here.

## Audit areas

Canonical: `common/12_AUDIT_AREAS.md` (§4 where the sweep happens). In this stage: plan it, do not run it. Add one `CROSS_CUTTING` investigation per audit area to the Phase2 manifest with `"concern": "<AREA>"` (fixed cost, security, entry points, performance, code quality and tests, dead code, ghost references, documentation, agent instruction files, reference files, build/deploy/operations), scoped to the whole repository rather than a domain. An area that does not exist in this project gets its `CONCERN:<AREA>` coverage record now, `NOT_APPLICABLE` with the reason, instead of an investigation. What you notice in these areas while mapping is a structural observation: write it into the investigation's `questions` or the overview so Stage 2 starts from it. The areas are defined for any stack; where `scan.md` reports a blind spot, the inventory for that part comes from reading, and the manifest says so.

**When the source fits one session.** If `scan.md` says under `## Size` that the source fits one session's reading, do not plan one investigation per area or per domain; that would read the same few files once per topic. Plan instead: (a) **one sweep**, a `CROSS_CUTTING` investigation scoped to the whole repository that covers every audit area and every derived area in a single reading, with `"concerns": [<each AREA it covers>]`, `"project_areas": [<each derived NAME>]` where there are any, and each area's questions kept in `questions` under the area's name as its checklist; (b) **one deep investigation per high-stake group that exists in the project**: money (everything that can spend it; this one carries `"concern": "FINANCIAL_SAFETY_AND_RESOURCE_ABUSE"`), access and identity, and data (durability, personal data, deletion). Each deep investigation owns the domain nodes and the end-to-end flows on its path, as type `END_TO_END` or `CROSS_CUTTING`. A domain outside those groups is covered by the sweep. No question the per-area plan would have asked is dropped: it moves into the checklist of the investigation that covers it. Above that size, plan one investigation per area as the previous paragraph says.

**Areas this project adds.** The classification in §2 is not only a label: use it. Derive the areas a specialist in this kind of project would add, as `common/12_AUDIT_AREAS.md` §5 defines (the five questions, not a list), and record what kind of project this is as the `PROJECT_PROFILE` coverage record. Add one investigation per derived area to the Phase2 manifest (`CROSS_CUTTING` when it spans the repository, `DOMAIN` when it belongs to one domain) with `"project_area": "<NAME>"` and the specialist's questions in `questions`; when the source fits one session, the derived areas join the sweep instead (`project_areas`, previous paragraph). Do not examine them here.
