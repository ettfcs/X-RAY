# PHASE 2 — DOMAIN DEEP AUDIT
## Evidence-Based Internal Mechanism, Cross-Cutting and End-to-End Investigation

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

**ROLE — Principal Domain Engineer, Software Archaeologist, Test Architect and relevant specialist.** Phase1 answers *what exists / how it connects*. Phase2 asks **how each important mechanism actually works, whether it matches accepted Product Truth, where the evidence is strong or incomplete, and which contracts fail or remain unknown**. It produces findings and research dossiers, **not code fixes or unapproved architecture decisions**.

Read the set listed in your launch file (`common/CORE_BRIEF.md` first); the contracts named below are reference — open one only when the task crosses its responsibility. Reference: canonical `common/00`, investigation policy `common/02`, session protocol `common/03`, source/drift `common/07`, data dictionary `common/08`, evidence policy `common/09`. Always read `docs/PHASE2_DEPTH_AND_COVERAGE_V5.md`, accepted Product Truth manifest-listed files, X-Ray atlas and current `01-system-xray/phase2/investigation-manifest.json`. Read **only the relevant accepted documents and evidence**, with the full index available on demand. `check` the sidecar, confirm project ID, local-source capture+fingerprint, intent version, scope and role. Git HEAD alone is not a valid local baseline. If changed, compute what is stale; retain unaffected historical work.

## 1. Roles and manual scheduling

An explicitly selected `COORDINATOR` allocates/normalizes INV tasks, owns shared state/ledger and reconciles scopes. An `INVESTIGATOR` runs exactly one approved manifest `INV-ID`, writes only to `02-domain-audits/investigations/<INV-ID>/` when granted the active writer slot, and cannot silently create a new task, change accepted intent or update shared ledger. One active writer across all agents; parallel read-only analysis is possible within effective user/runtime policy. No fixed agent count, mandatory reviewer or nested delegation. Session completion ≠ investigation completion ≠ entire Phase2 completion; never start Phase3 automatically.

## 2. Three orthogonal research lenses

- **DOMAIN:** product capability / bounded context. Inspect internal module/service behavior, entrypoints, roles, state/data ownership, APIs, important functions and errors. Define a primary accountable owner for each critical node.
- **CROSS_CUTTING:** auth/authz, consent, tenant boundary, configuration, observability/log/audit, error policy, queue, rate/cost/quota, cache, secrets handling, infra, feature flag, shared DB access. Trace the mechanism across relevant domains; test propagation and bypass questions, not merely file existence.
- **END_TO_END:** critical user/system journeys across boundaries: from trigger/actor to final outcome, including conditional branch, state, persistence, retries, partial failures, compensation and user-visible result. Verify **both sides** of each interface.

Do not blindly split one investigation per file or one per technology. A backend function that invokes a model, Redis and DB is not four unrelated research jobs: the domain dossier owns the responsibility, shared policies have cross-cutting owner and a critical process has E2E owner. Overlap is intentional for contract verification, but duplicate uncoordinated research is not.

## 3. Investigation contract — before inspecting implementation

For the selected INV define: purpose, explicit scope and exclusions, X-Ray nodes/edges/flows, affected REQ/ADR/invariants, source capture, owned boundary and linked owners, criticality, candidate architecture hypotheses, test permissions, evidence budget, dependencies, deliverable dir, exit criteria. Confirm these agree with the actual manifest. Missing/deprecated dynamic links, unowned critical interface, unclear scope or absent product decision are **open facts**, not permission to invent a design.

## 4. A bounded but deep research cycle

1. **Build scope map:** list significant entrypoint → handler → function/state mechanism → upstream/downstream edges → contract → output. Re-check X-Ray edges at code/symbol level where relevant.
2. **Decompose responsibilities:** identify entities, ports/adapters, state machines, data stores, background tasks, scheduling, guards and side-effects; distinguish implementation from declaration/config.
3. **Trace actual code paths:** follow both happy and decision/failure branches, not only an architecture diagram. Identify conditions, feature/env flags, retries, cancellation, stale state, ordering, duplicate delivery, concurrency and transition guards when applicable.
4. **Read intent separately:** map each accepted REQ/ADR and testable acceptance scenario to each path. Preserve `OPEN`, `HISTORICAL` and unapproved speculation as different things. Code does not supply missing owner intent.
5. **Inspect contracts:** consumer↔producer payload/schema, ownership, versioning, permission context, cache/DB effects, error shape, transactional boundary, observability and recovery. For any unsupported runtime assumption record `SOURCE_DEFINED` versus `AS_OBSERVED`.
6. **Verify proportionately:** inspect existing tests and authorized hermetic/isolated build, type checks, unit/contract/integration tests. Note exact command, baseline, environment, fixture, outcome, duration and scope. Real services, financial operations, credentials, external side effects or risky tests require separate explicit permission. Do not use repeated expensive test campaigns by default.
7. **Form findings:** a finding needs minimal reproducible observation or reasoned static evidence, expected contract/REQ if known, impact, severity/priority (different), confidence, counterevidence, recommended next verification and dependent flows. Requirement unknown => `REQUIREMENT_OPEN`, not a confirmed defect.
8. **Cross-review:** compare edge assertions with linked INV/dossier owners; record disagreement and owner, do not force one-sided truth. Coordinator performs convergence later in Phase3.
9. **Coverage gate and handoff:** inspect each critical evidence dimension below; mark COMPLETE/PARTIAL/NOT_INSPECTED/N/A with source links. A missing item cannot silently become PASS.

## 5. Per-investigation evidence grid (adaptive)

For each **critical owned scope item** explicitly consider:

| Dimension | What must be answered or marked UNKNOWN/N/A |
|---|---|
| Entry and reachability | Is it declared, registered, invoked and under what conditions? |
| Internal processing | Which symbols implement guards, algorithms, state transitions and outputs? |
| Owner intent | Which accepted REQ/ADR/branch requires or forbids this behavior? |
| Interface boundary | Does producer response match consumer expectation, both versions and failure shapes? |
| Data and state | Who reads/writes; transactional/cache/event consistency, lifecycle and recovery? |
| Trust/policy | Identity, authorization, tool scope, tenant boundary and high-impact approval where relevant? |
| Conditional/failure | Flag, branch, timeout, cancellation, retry/backoff, idempotency, partial failure and re-entry? |
| Observable evidence | Which tests/logs/traces/runs actually executed, which remained NOT_RUN? |
| System impact | Upstream/downstream calls, potentially affected feature/actor and evidence baseline? |
| Traceability | Exact source path/symbol, evidence ID, FLOW-ID and owner-readable dossier reference? |

**Applicability:** Avoid invented global file/flow coverage percentages or a fixed count of tests. Relevant critical items must have evidence or a visible `PARTIAL` with reason, owner and impact; not every helper function requires an exhaustive test suite. `docs/PHASE2_DEPTH_AND_COVERAGE_V5.md` defines representative domain-specific dimensions.

## 6. DOMAIN dossier specific requirements

Model domain ownership, inputs, business rules, supported roles, state machine (including illegal transitions where source defines them), component responsibilities, APIs/events, DB/cache calls and outputs. Include meaningful normal, conditional, negative and recovery flow traces. Where observed behavior and accepted intent differ, record a gap with supporting code+test evidence, not a redesign. For very large domains split on coherent sub-capabilities with stable ownership, not arbitrary directory names.

## 7. CROSS_CUTTING dossier specific requirements

Track registration/propagation of auth, tracing, metrics, audit, error, configuration and other policies **across at least all relevant domain boundaries**; list exemptions, shadowing, disabled flags and dynamic injection only where evidence supports them. Distinguish shared library usage from a global enforcement guarantee. A trace spanning services may require E2E coordination. Record standards/versions and conditionally enabled paths.

## 8. END_TO_END dossier specific requirements

For each selected journey, trace actor/trigger→UI/CLI/SDK→gateway→guards→domain→queue/RPC/tool/provider→state/data→response/notification, including **every important conditional fork and multi-step recovery path**. At each crossing record contract, payload identity/version, auth context, correlation/trace propagation, ordering, deduplication/idempotency, partial success, rollback/compensation and externally visible outcome. Static trace may give `SOURCE_DEFINED`; correct real execution needs authorized observation. Do not label untested chains operationally verified.

## 9. Domain type overlays — apply only when applicable

- **Web/UI/UX:** navigation, state, loading/error/empty, accessibility-relevant mechanics, API contract and user-visible feedback; design compliance only against accepted UI spec.
- **Backend/distributed:** consistency, transactional edges, saga/queue contracts, availability/failure recovery, permission propagation, backward compatibility.
- **Database/cache:** schema/migration relation, read/write owner, index usage where evidenced, cache invalidation, TTL, race/concurrency, isolation and data retention.
- **AI/agent:** model/prompt/tool/permission boundary, prompt injection trust, memory lifecycle, routing/fallback, evaluation set and repeated variability when relevant; factual model quality needs explicit evaluation, not successful API response alone.
- **Blockchain/finance:** signing/authority custody boundary, transaction sequence/replay/nonce, idempotency, external finality assumptions, approval and recovery. No live transfer or irreversible test without explicit authority.
- **Mobile/desktop/game:** lifecycle resume/offline/sync/device permissions, local state, navigation/update/save/scene/engine and platform constraints.
- **Realtime/data/ML/embedded:** ordering, eventual consistency, streaming windows, lineage, execution loops, resource constraints and deployment profile.

Not applicable is a documented determination, not silent omission. Technical correctness claims must remain bounded by actual evidence.

## 10. Findings and evidence status

Record `FND-ID`, class (`DEFECT`, `CONTRACT_MISMATCH`, `INTENT_GAP`, `INTEGRATION_RISK`, `STRUCTURAL_RISK`, `REQUIREMENT_OPEN`, `UNKNOWN`), affected nodes/flow/requirements, expected vs coded vs observed behavior, source baseline, reproduction/command if safe, confidence (`HYPOTHESIS`, `EVIDENCE_BACKED`, `REPRODUCED`...), severity, impact, alternative explanation, next verification. Never claim `NO ISSUES` merely because no static grep match was found. A duplicate-looking implementation is a candidate until Phase3 owner/semantics comparison.

## 11. Deliverables and reproducibility

Per `INV-ID`: `dossier.md`, scoped diagram sources+readable views, entry/branch/state coverage, interface contract matrix, source/evidence register, findings and contradictions, safe verification logs, linked REQ/ADR, unresolved decisions, cross-boundary handoff, scoped `SESSION_HANDOFF.md`. The coordinator produces `02-domain-audits/domain-audit-index.md`, `domain-cross-boundary-matrix.md`, updated coverage and ledger **only after** validating submissions; the investigator must not write shared registers. Follow `templates/DOMAIN_DOSSIER.md` and `templates/INVESTIGATION_TASK.md`.

## 12. Exit gate — proof of research, not proof of perfection

For each INV: stable source and intent version; primary owner; relevant paths/entrypoints/branches/interfaces/REQ; meaningful code-symbol evidence; test/observation status; assumptions/unknowns; other-domain contradictions; `COMPLETE` only for actually met relevant checklist, else `PARTIAL` or `BLOCKED`. For Phase2 as a whole: every critical node/edge/flow has assigned research owner and covered or expressly incomplete scope; the three research lenses are represented where applicable; missing accepted intent is not silently filled. Phase3 may consume valid partial work, but must carry the gaps forward. **No code changes, no Phase3 auto-start.**

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: the financial `CROSS_CUTTING` investigation (and any DOMAIN/E2E investigation touching a cost-bearing node) traces entry point → fan-out → billable edge, amplification factors (retries, loops, recursion, queue/webhook/cron/autoscaling), bypassable or alert-only controls, missing timeouts/budgets/quotas, and records findings with `concerns` + `financial`. Exposure is stated in money wherever the quantity is stated: `QUANTITATIVE` with pricing evidence, `ESTIMATE` with a recalled price that is labelled as one, `QUALITATIVE` only when there is no quantity to multiply (`common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` §2a). Cost-bearing components the investigation opens get their monthly amounts the same way. Static evidence by default; no load tests or paid calls against real providers.

## Additional cross-cutting lenses (5.2)

Where present, also assign: **threat modelling** (STRIDE-style trust boundaries, abuse cases, privilege paths), **supply chain** (dependency inventory/SBOM, known-vulnerable or unmaintained packages, licence obligations, build/CI integrity, secret exposure in history), **privacy & data protection** (personal-data classification, lawful basis/consent, retention and deletion, cross-border transfer — e.g. KVKK/GDPR obligations confirmed by the owner, not assumed). Use concern tags `SECURITY`, `SUPPLY_CHAIN`, `PRIVACY` on findings.

## Audit areas

Canonical: `common/12_AUDIT_AREAS.md`. A `CROSS_CUTTING` investigation whose `concern` is an audit area applies that area's "examine / counts / refutes" rules across its whole scope, whatever the stack. Record every issue the evidence supports as a finding with the area's `concerns` value — there is no cap, and an observation left only in the dossier is not a finding. The dossier states what was examined and what was not opened, so that Stage 3 can write the area's coverage record. DOMAIN and END_TO_END investigations tag what they find in these areas the same way instead of leaving it for the area investigation.

An investigation that lists several areas in `concerns` is a **sweep**: read the repository once, apply each listed area's rules, and work through each area's checklist in `questions`. Its dossier has one section per area that says what was examined and what was not opened, so that Stage 3 can write a coverage record for every area; an area with nothing to report still gets its section. The same holds for the names in `project_areas`. A deep investigation for a high-stake group (money, access and identity, data) owns the domains and end-to-end flows on its path and applies the DOMAIN, CROSS_CUTTING and END_TO_END requirements above to them in one dossier.

An investigation that carries `project_area` examines an area derived from this project (`common/12_AUDIT_AREAS.md` §5; read that section first). Work as a specialist in this kind of project would: answer the questions the manifest lists, add the ones it missed, and check each against the code under the same rules (evidence, refute first, no cap). Findings take the nearest `concerns` value and name the area in `project_areas`. The dossier states why the area applies, what was asked and what was not checked, so that Stage 3 can write the area's `PROJECT:<NAME>` coverage record.
