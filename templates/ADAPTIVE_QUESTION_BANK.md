# Adaptive Architecture / Product Interview Question Bank

**This file is not a fixed list of questions.** From the product and document inventory, select the relevant ones and turn them into interview rounds of 5–10 related questions. Do not re-ask a question whose answer is already available. Do not force unrelated areas in with needless detail. Record the product owner's full answer, REQ/ADR/spec changes, and unknowns under the `Q-ID`.

## 1. Product Identity, Scope, Actors

- What concrete job does the product exist to let the user do, and under what conditions? Which requests are explicitly out of scope?
- What kinds of actors/roles/agents/organizations exist? How does a second account/device/project owner behave?
- What are the non-negotiable principles that determine the product direction? What constraints go beyond technology choices?
- What is the correct outcome promised to the user? Which outcomes must *never* happen?
- Among the existing documents, which source do you accept as the current approved preference? Which one is outdated?
- What is the MVP vs long-term scope split of the features, and what is the validity date of earlier decisions?

## 2. Feature Behavior, Event and Branches

- Which actor triggers the feature from which entry point? What conditions are required for it to work?
- What is the exact sequence in normal operation? Which steps are synchronous, asynchronous, queued?
- When step A completes, is B mandatory or conditional; which predicate does it depend on? Does B's success trigger C?
- In an A→B→C flow, what happens (D) if C fails? Is it safe to restart from A? What happens to the partial result?
- How should the system behave when the same request arrives twice, or on retry, timeout, cancel, duplicate event or concurrent requests?
- Are the conditions deterministic, probabilistic, an AI decision, or user approval? What is the accepted semantics, not the guessed one?
- Which state is the partial success recorded in, and who sees it and when? What guarantees are needed before the result becomes visible?
- What happens if another system responds late? Is the operation queued, dropped, or compensated?
- What are the retry count/limit/backoff, the failure event, and the notification expectation?

## 3. State & Data Ownership

- Which bounded context is the single owner of the data? Which other domains may read/modify it?
- What are the expectations for the persistent data model, state transitions, foreign references, versioning, indexes or caches?
- When is a record created, updated, archived, deleted, recovered?
- If multiple devices/sessions/workers modify the same record, what are the expected compatibility and conflict resolution?
- How do sync, offline, eventual consistency or immutable history behaviors surface to the user?
- How are migrations and legacy data preserved? Is the old/new schema needed at the same time for a short period?
- When the DB is slow/down/timing out, which features must keep working and which fail closed?

## 4. Access, Trust, Identity, Privacy

- Which role is allowed which operation, and within what scope? What error/UX is expected when the scope is exceeded?
- What is the behavior for session refresh, logout, device security, credential rotation and revocation?
- For which actions is user/agent approval mandatory, and for which can previously granted authority be used?
- How should data controlled by an external system/agent/tool be treated as an untrusted source?
- Where are secrets, personal data, keys/tokens and audit records kept, and who can access them?
- For which events is an auditable and immutable record mandatory? Is it separate from the operational log?

## 5. UI/UX, Client, Device

- What are the start and end screens of the user flow? What is the responsibility of the screen at each step?
- What is the exact behavior on loading, empty, offline, partial success, permission denied, and error/retry screens?
- Can the user cancel an action? Where do they see an ongoing job and how do they resume it?
- How closely must a state in the UI be synchronized with backend truth? Is an optimistic update acceptable?
- Navigation, deep links, background/foreground, push, multiple screens and platform differences?
- Special behavior for accessibility, localization, theme, media and asset loading?

## 6. API, Event, Gateway, External Integrations

- Who owns the API contract, and which client versions are supported?
- In what order do authentication/gateway/policy come into play? Can there be more than one policy in one operation?
- With what guarantee does the producer publish the event? What happens if the consumer receives it again?
- When the schema and error contract change, what does an old client/worker expect?
- If an external provider fails, is rate-limited or has changed, which alternative path takes over?
- Rate limiting, quotas, queue pressure, backpressure, and the situations to be explained to the user?

## 6b. Cost, abuse and budget (financial safety — `common/10`)

- Who pays the usage cost (us, the tenant, the end user)? What is the acceptable monthly ceiling?
- Should there be a budget or quota per user/tenant/feature? When the budget is exhausted, should the system block, slow down, queue, or only notify?
- With what limits are the free tier/trial offered; what is the expectation against fake accounts and SMS/OTP abuse?
- Who can stop spending in an emergency (kill switch)? Who is alerted, and at what threshold?
- For AI/agent features, what should the upper limit be per request, per token and per tool call?
- If the provider bill rises unexpectedly, what is communicated to customers and the team; which feature is shut off first?

## 7. AI / Agent Systems (only if relevant)

- What are the agent types? How are the authorities and product responsibility of internal agents and third-party agents separated?
- Under what conditions should the tool registry, MCP, external provider, prompt/context/memory be used?
- Which part of the model's answer is a decision, which is data, and which is a recommendation that must be strictly verified?
- In what order does an agent action pass through user approval, permission, risk and deterministic guard?
- Memory/context provenance, deletion, tenant isolation, prompt injection and untrusted data boundaries?
- What are the fallback, retry and cancellation behaviors on model timeout/wrong format/refusal/empty result?
- Can other conditional tool actions be added to a backend flow used from within an agent (like C/D); who decides?

## 8. Mobile / Desktop (only if relevant)

- Background restrictions, offline sync, push, local security, device permissions and OS version differences?
- How is an in-progress operation recovered during suspend/resume? Are double notifications/double execution prevented?
- Semantics of local cache, user data, backup, app update, migration and clear data?
- When the native bridge or a remote service is unavailable, what reality does the UI show?

## 9. Game / Realtime / Multiplayer (only if relevant)

- Game loop, tick, state authority, physics, rendering, networking order and allowed deviations?
- Save/load/snapshot, reconnect, desync, rollback, cheat protection, spectator and lobby transitions?
- Client prediction/server authority, latency, asset updates and compatibility policies?
- Scene/level/content pipeline dependencies, loading and failure states?

## 10. Wallet / Chain / Financial Execution (only if relevant)

- In the authority model, who signs what; where is the boundary between user-initiated and delegated actions?
- Behaviors for wallet creation, restore, lost device, authority revocation and account deletion?
- Which state machine do the pre-transaction/approval/ordering/submit/confirm/reconcile/failure states follow?
- Fees, balances, rounding, ledger entries, concurrent transactions, duplicate settlement semantics?
- How should RPC failure, chain reorg, unconfirmed transaction, provider lag and reconciliation be designed?
- Is an action invoked by an external agent fail-closed, or does it ask the user for approval again?

## 11. Security / Observability / Operations (all relevant projects)

- Which event should be an audit trail, which a normal log, which a trace; what is the sensitive-data mask?
- How are failure alert, retry, healthcheck, incident, metric and owner notification separated?
- How does the critical flow behave when the gateway, DB, queue, cache or telemetry dependency is out of service?
- Approval conditions for backup, restore, RPO/RTO, release, rollback, data correction and migration?
- What are the staging/production assumptions and the limit of access to the real environment?

## 12. Architectural Decisions and Change Constraints

- Why was this design chosen? What were the alternatives? Which reasons are still valid?
- Which system must absolutely not change or be moved to a different domain?
- Was keeping two similar mechanisms separate deliberate? Data isolation, security, latency, historical reasons?
- Is compatibility mandatory for the new version? What will the behavior contract be during version transition?
- Who will approve the decision, and which acceptance test will show that the decision has been implemented?

## Interview close-out rule

Map every real feature to the coverage matrix `FEATURE × ACTOR × TRIGGER × BRANCH × STATE × FAILURE × DATA × INTERFACE × ACCEPTANCE`. Leave a missing area open, or mark it `N/A` with a justification. Show the product owner the *specification items awaiting approval*; do not include items without approval in the accepted baseline. Open/contradictory decisions remain BLOCKED/PARTIAL in Phase 2 where appropriate.
