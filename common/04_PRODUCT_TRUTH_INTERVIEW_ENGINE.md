# Common Contract — Product Truth Interview & Documentation Engine

## Purpose and timing

Do not treat the existing code as the sole truth of the intended product. Discover, as far as possible, **all of the project owner's existing documents**, and clarify decisions, contradictions and missing behaviors through a **deep and long interview**. This work is a two-pass Phase 0: 0A is the initial foundational intent, 01 is the X-Ray, and 0B is the detailed intent for all discovered features and architectures. If a new gap emerges during Phase2, a question task is opened for 0B; code does not replace intent.

## A. Discover documents first, then ask

Source inventory: README, architecture docs, ADR, requirements, RFC, issue/PR history (authorized access), comments, test specs, diagrams, mockup/design files, agent notes, API/proto contracts, product roadmap, existing work logs. They do not all carry equal authority.

For each document record `doc_id`, type, path/URL, revision/commit, author if known, date, scope/domain, status (`ACCEPTED`, `HISTORICAL`, `PROPOSED`, `CONTRADICTORY`, `IMPLEMENTATION_DERIVED`, `UNKNOWN`), read status, and the related REQ/ADR links. To be able to say "I have read all documents", mark the items in the index with their actual read status; leave large/corrupt/inaccessible documents separately as `NOT_READ`. **Separate decision authority from validity:** decisions that are recorded as `ACCEPTED`, have a decision-owner reference, have no superseding decision (`superseded_by`), do not contradict the current scope, and are still in force are **reused verbatim; do not ask for re-approval in every session**. Only historical/old-version documents, notes of uncertain source/authority, and inferences derived purely from code cannot be promoted automatically to current product intent. About such a decision, a new question is asked only in case of a real contradiction, a scope/context change, a new interpretation, a missing conditional branch, or lost authority. This reuse covers decisions and their details; it does not cover the foundations listed in §F2, which are confirmed with the owner once per audit even when an accepted document states them. The document version, `owner_response_ref`, decision status and impact area are recorded.

If the documentation and the code differ, produce three separate statements: `DOCUMENTED_INTENT`, `OWNER_ACCEPTED_TO_BE`, `SOURCE_AS_IS`. Do not overwrite one with another.

## B. Feature coverage matrix (the main engine of the interview)

For **every significant DOMAIN / FEATURE / FLOW / CROSS_CUTTING** area produced by Phase 1, scan the decision dimensions below and label each as `ANSWERED_ACCEPTED`, `ANSWERED_PENDING_APPROVAL`, `QUESTION_OPEN`, `N/A`, `UNKNOWN_DOC`:

1. Actors, user/agent types, ownership, roles, permissions and authority boundaries.
2. Entry triggers, preconditions, parameters and default behavior.
3. Normal path (happy path), every meaningful step in order, and the outcome.
4. Conditional branches, environment/flag effects, alternative providers, fallback.
5. Error/timeout, retry, partial success, cancellation, compensation, recovery and restart.
6. State machine, transition guards, concurrent operations, idempotency.
7. Data model, ownership, lifecycle, consistency, deletion, retention, migration.
8. User screen, status/warning/empty/error states, accessibility and client feedback.
9. API/event/RPC contract and producer → consumer relationships.
10. Permission/identity/privacy/security policies and explicit user approval.
11. Audit/log/tracing/metric/notification expectations; data sensitivity.
12. Operational limits, capacity, cost, device/game/AI/chain-specific behaviors.
13. Variants and versions: backward compatibility, legacy users, upgrade, offline/sync.
14. Acceptance criteria: Given/When/Then; normal, negative and recovery scenarios.
15. Open design preferences, rejected options, product owner priority.

**A feature counts as "fully specified"** only when the relevant dimensions are closed with an accepted answer or a justified N/A; no claim is made that all possible scenarios in the world are known.

## C. Conditional calls / holistic behavior — critical

You must document chains such as "when A is called, B; under some conditions C; if C fails, D" separately in terms of **intent first**, then code, then tests:

`ACTOR/TRIGGER → PRECONDITION → A → guard/predicate → B or C → optional D → side effects → externally observable outcome`.

Each branch has a `condition`, default behavior, idempotency/cancellation, permission, data effect, user-facing effect, recovery strategy, required telemetry, `FLOW-ID`, `REQ-ID` and an acceptance scenario. Do not *silently complete* ambiguous branches from the code; ask the user about the possible options and keep them OPEN in the document version.

## D. Interview pace and question format

Not a single giant list or a superficial summary; a **multi-round interview that deepens through conversation**. After every answer, update the related `requirements/`, `behavior-specs/`, `contracts/`, `adrs/`, `question-ledger` and `coverage` records.

The default is 5–10 important, interconnected questions per round; if the user prefers fewer or more per round, comply. This is a pace, not a ceiling: **there is no limit on the number of questions or rounds**, and a low count is never a goal. If 100 or 1000 questions are needed, spread them across several sessions. Before generating questions, check what the owner has already answered or accepted in this audit's record and do not repeat those. What a document or the code says is not such an answer: it becomes a draft to confirm (§F2).

Questions: introduce the context/feature/main decision in 1–3 sentences; summarize briefly and with references what the old document says; explain the contradiction or gap; give 2–4 options and state their technical consequences; present **your own recommendation only as a recommendation**; then ask for a clear answer. If the user has accepted a specific behavior in a clear and single-meaning way, **record the full text of the answer and its reference**; do not ask for re-approval of the same decision. In case of a new interpretation, contradiction, changed scope or significant difference in consequences, clarify the relevant REQ/ADR text with a targeted question. Declaring a snapshot `APPROVED` depends on the scope of the approved records and explicit `owner_approval_ref` evidence; do not assign approval to interpretations derived only from source code. Do not grant automatic approval to decisions that are close but were never asked.

At the end of each round write: `answered`, `accepted`, `unresolved`, `next interview area`, `linked features`, `coverage`. Save a checkpoint before a long session. When open critical decisions exist, subsequent safe read-only analysis may continue, but the gate for the target architecture/implementation is closed.

## E. Separate the document types

- `Product Constitution`: Product purpose, user groups, product boundaries and immutable principles.
- `Requirement`: Who does what in which situation and the expected outcome, a measurable acceptance criterion.
- `Behavior Spec`: Feature or system flow; actor, state, normal/conditional/negative/recovery branches, UI/API/event behavior.
- `ADR`: For an architecturally significant decision, the problem, alternatives, trade-offs, approval, and retrospective consequence.
- `Interface Contract`: API/event/schema/permission/timeout/versioning contract.
- `Invariants`: Policies that must not be violated under any condition.
- `Acceptance Scenarios`: Testable and traceable scenarios.
- `Question Ledger`: Uncertain topics and all interview rounds.

## F. Baseline approval and locking

In the area where the interview is complete, show the product owner the **new interpretations and open decisions**. If the user has previously stated the scope and behavior of a decision clearly and in a single-meaning way, an `ACCEPTED` record may be created while preserving the source reference of the response (`owner_response_ref`) and its full meaning; a second approval is not mandatory merely because the text was reformatted. If there is a new inference, a rewrite that changes the meaning, a conflict or a scope change, targeted approval is required. Do not ask for re-approval of old `ACCEPTED` decisions that remain valid. Leave open decisions `OPEN`. The basis of each acceptance is the reference, time/version, validity scope, and the contracts it affects. The approved snapshot may be copied into `accepted-baselines/intent-vN/` and a SHA256 manifest produced. `freeze-intent` **only locks the current copy of the documents; by itself it does not verify that the content is correct, complete or owner-approved.**

If a change is needed, do not delete the old decision or break the revision trail. Update with a new version, a `SUPERSEDES` link, the related REQ/ADR/flow impact matrix, and a new approval.

## F2. Draft first, then confirm

Before asking, read what already answers the question: the indexed documents, earlier accepted decisions and — for how things work today — the code. For each topic present a **proposed answer with its source** (`DOCUMENTED: <doc ref>`, `IMPLEMENTATION_DERIVED: <path>` or `ASSUMED`) and ask the owner to confirm, correct or reject it, several per round. A draft changes how a question is asked, never whether it is asked: every topic still goes to the owner, as a draft to confirm where something supports one and as an open question where nothing does or where sources contradict each other. A draft derived from code describes current behaviour, never intent: phrase it as "the code does X — is that what you want?" and record nothing as `ACCEPTED` until the owner says so. An unanswered draft stays `PROPOSED`.

**Foundations are always confirmed.** In 00A these go to the owner even when a document states them clearly: what the product is for and for whom; each kind of user or actor and what each may and may not do; what is in and out of scope; what must never happen (security, money, data); who pays, the acceptable monthly ceiling and what happens when a budget runs out.

## G. Mandatory quality check at the end of the interview

Per system/domain, a `Feature × Actor × Scenario × Environment` visibility, open questions, unresolved document contradictions, critical invariants and an acceptance coverage report. Do not invent an unknown area and mark it `COMPLETE`. Every question recorded as open has been put to the owner: its `put_to_owner` says when and what they said. A question that was never asked is unfinished interview work, not an open decision, and the stage stays `PARTIAL` until it is asked. All of this must persist in the sidecar so that another agent can review it.


**Snapshot scope rule:** `freeze-intent` stores a digest of the files and the owner approval reference; the default is `PARTIAL`. `APPROVED` is chosen only for an intent set whose scope has actually been approved; individual open REQ/ADR records within the same snapshot remain `OPEN`, and PASS cannot be given for the flows they affect.
