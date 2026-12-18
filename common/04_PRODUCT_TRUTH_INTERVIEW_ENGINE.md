# Common Contract — Product Truth Interview & Documentation Engine

## Purpose and timing

Do not treat the existing code as the sole truth of the intended product. Discover, as far as possible, **all of the project owner's existing documents**, and clarify decisions, contradictions and missing behaviors through a **deep and long interview**. This work is a two-pass Phase 0: 0A is the initial foundational intent, 01 is the X-Ray, and 0B is the detailed intent for all discovered features and architectures. If a new gap emerges during Phase2, a question task is opened for 0B; code does not replace intent.

## A. Discover documents first, then ask

Source inventory: README, architecture docs, ADR, requirements, RFC, issue/PR history (authorized access), comments, test specs, diagrams, mockup/design files, agent notes, API/proto contracts, product roadmap, existing work logs. They do not all carry equal authority.

For each document record `doc_id`, type, path/URL, revision/commit, author if known, date, scope/domain, status (`ACCEPTED`, `HISTORICAL`, `PROPOSED`, `CONTRADICTORY`, `IMPLEMENTATION_DERIVED`, `UNKNOWN`), read status, and the related REQ/ADR links. To be able to say "I have read all documents", mark the items in the index with their actual read status; leave large/corrupt/inaccessible documents separately as `NOT_READ`. **Separate decision authority from validity:** decisions that are recorded as `ACCEPTED`, have a decision-owner reference, have no superseding decision (`superseded_by`), do not contradict the current scope, and are still in force are **reused verbatim; do not ask for re-approval in every session**. Only historical/old-version documents, notes of uncertain source/authority, and inferences derived purely from code cannot be promoted automatically to current product intent. About such a decision, a new question is asked only in case of a real contradiction, a scope/context change, a new interpretation, a missing conditional branch, or lost authority. This reuse covers decisions and their details; it does not cover the foundations listed in §F2, which are confirmed with the owner once per audit even when an accepted document states them. The document version, `owner_response_ref`, decision status and impact area are recorded.

If the documentation and the code differ, produce three separate statements: `DOCUMENTED_INTENT`, `OWNER_ACCEPTED_TO_BE`, `SOURCE_AS_IS`. Do not overwrite one with another.

## B. Feature coverage matrix (the main engine of the interview)

Depth follows what is at stake, not how long the list of areas is. An area is **high-stake** when it spends money, grants or checks access or identity, handles personal data, or does something that cannot be undone, **and** it exists in the code or must be built to close a hole this audit acts on. For **every high-stake DOMAIN / FEATURE / FLOW / CROSS_CUTTING** area produced by Phase 1, scan the decision dimensions below and label each as `ANSWERED_ACCEPTED`, `ANSWERED_PENDING_APPROVAL`, `QUESTION_OPEN`, `DERIVED`, `ASSUMED`, `N/A`, `UNKNOWN_DOC`. Every other area gets one line: exists, missing or for later, plus anything the owner said about it. Its dimensions are not interviewed one by one; where a later stage will need a value, write the assumption down in `00-product-truth/assumptions.md` and label the cell `ASSUMED`. A later stage that leans on an assumption names it, and stage 04 shows the owner every assumption its plan rests on as one list.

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

**A feature counts as "fully specified"** only when the relevant dimensions are closed with an accepted answer or a justified N/A; no claim is made that all possible scenarios in the world are known. Full specification is the bar for high-stake areas only; any other area is complete for this audit when its one line and its assumptions are written.

## C. Conditional calls / holistic behavior — critical

You must document chains such as "when A is called, B; under some conditions C; if C fails, D" separately in terms of **intent first**, then code, then tests:

`ACTOR/TRIGGER → PRECONDITION → A → guard/predicate → B or C → optional D → side effects → externally observable outcome`.

Each branch has a `condition`, default behavior, idempotency/cancellation, permission, data effect, user-facing effect, recovery strategy, required telemetry, `FLOW-ID`, `REQ-ID` and an acceptance scenario. Do not *silently complete* ambiguous branches from the code; ask the user about the possible options and keep them OPEN in the document version.

## D. Interview pace and question format

Not a single giant list or a superficial summary; a **multi-round interview that deepens through conversation**. After every answer, update the related `requirements/`, `behavior-specs/`, `contracts/`, `adrs/`, `question-ledger` and `coverage` records.

The default is 5–10 important, interconnected questions per round; if the user prefers fewer or more per round, comply. This is a pace, not a ceiling: **there is no limit on the number of questions or rounds**, and neither a low count nor a high one is a goal. What decides whether a question exists is the tests in §D2, never a number. Before generating questions, check what the owner has already answered or accepted in this audit's record and do not repeat those. What a document or the code says is not such an answer: it becomes a line to confirm (§F2).

Questions: introduce the context/feature/main decision in 1–3 sentences; summarize briefly and with references what the old document says; explain the contradiction or gap; give 2–4 options and state their technical consequences; present **your own recommendation only as a recommendation**; then ask for a clear answer. If the user has accepted a specific behavior in a clear and single-meaning way, **record the full text of the answer and its reference**; do not ask for re-approval of the same decision. In case of a new interpretation, contradiction, changed scope or significant difference in consequences, clarify the relevant REQ/ADR text with a targeted question. Declaring a snapshot `APPROVED` depends on the scope of the approved records and explicit `owner_approval_ref` evidence; do not assign approval to interpretations derived only from source code. Do not grant automatic approval to decisions that are close but were never asked.

At the end of each round write: `answered`, `accepted`, `unresolved`, `next interview area`, `linked features`, `coverage`. Save a checkpoint before a long session. When open critical decisions exist, subsequent safe read-only analysis may continue, but the gate for the target architecture/implementation is closed.

## D2. Which questions exist

A question costs the owner time and the audit a round. Before writing one, run these tests in order; the first that applies decides.

1. **A source answers it.** A document or the code states it: it is a line on the confirm list (§F2), not a question.
2. **It follows from what the owner said.** If the answer follows from one or more answers or confirmed lines in this audit's record, do not ask. Record a derived statement with an id of its own, `DS-001. DERIVED from <refs>: <statement>`, in `00-product-truth/derived-statements.md`, and show the round's derived statements to the owner in the read-back ("these follow from what you said; say if one is wrong"). They need no reply; a correction is an owner statement like any other. The owner reads every derived statement, also the ones you write after their last reply: end your reply with those, the ones with a consequence the owner should see first. The stage may close before the owner has read them. A correction that arrives after the stage has closed is recorded with `answer <DS-ID> "<the owner's words>"` and reaches the next session through `00-product-truth/owner-answers.md`; no further session of the interview is started for it. The next session that may write the product-truth documents corrects the statement and what rests on it, and until then the owner's words hold over the record.
3. **The decision was already asked.** One decision is one question. Search the question ledger and this round's pending questions for the same decision before adding it. A decision that applies to several features (who may do what, what happens when a budget runs out, how long data is kept) is asked once, naming the features it covers, never once per feature.
4. **The answer changes nothing in this audit.** Write one line before the question: what this audit does differently if the answer is A rather than B (a different finding, severity, requirement, plan step or acceptance check). If you cannot write that line, do not ask: label the cell `ASSUMED` and write the assumption down.

How a hole should be fixed is not an interview question either. A design choice for a fix is proposed in the stage-04 plan, with the alternative named, and the owner accepts or changes it there.

What passes these tests is asked, and what is asked is never dropped, merged or left behind a finished stage (§G).

**When the interview ends.** After each round count what it added: new requirements, new decisions, changed red lines. A round that adds none ends the interview for this pass: write the remaining open cells as assumptions, say so in the handoff, and close. Do not open a further round to refine what is already decided.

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

Before asking, read what already answers the question: the indexed documents, earlier accepted decisions and — for how things work today — the code. A draft changes how a question is asked, never whether it is asked: every topic a source answers still goes to the owner, as a line to confirm; a topic nothing answers, or where sources contradict each other, goes as an open question when it passes §D2.

**The confirm list.** Lines to confirm are not sent as separate questions. They go on one list, `00-product-truth/confirm-list.json`: `{"lines": [...]}`, one object per line with `id` (`CL-001`, `CL-002`, …), `statement` (one sentence the owner can say yes or no to), `basis` (`DOCUMENTED: <doc ref>` or `IMPLEMENTATION_DERIVED: <path:line>`), `touches` (`MONEY`, `ACCESS`, `DATA` or `OTHER`) and `owner_reply` (empty until the owner has replied). The owner gets the whole list as a single item, lines that touch money, access or data first, and answers it in one reply: "all correct", or the lines they add to, correct or reject, in their own words. Write that reply on each line in one of four forms: `CONFIRMED` (a plain yes), `ADDED: <their words>` (the line holds and the owner said more than yes), `CORRECTED: <their words>` or `REJECTED: <their words>`. Whenever the owner said more than yes, their words go on the line: never shorten such a reply to `CONFIRMED`. An added or corrected line is the owner's statement, in their words; a rejected one becomes an open question. A line derived from code describes current behaviour, never intent: phrase it as "the code does X — is that what you want?". Record nothing as `ACCEPTED`, and draw no requirement from a line, until the owner has replied to it; an unanswered line stays `PROPOSED`. `stage --status COMPLETE` is refused for 00A and 00B while a line has no `owner_reply`, or one that is not in one of the four forms.

**Foundations are always confirmed.** In 00A these go to the owner even when a document states them clearly: what the product is for and for whom; each kind of user or actor and what each may and may not do; what is in and out of scope; what must never happen (security, money, data); who pays, the acceptable monthly ceiling and what happens when a budget runs out. Where a source states one, it is a line on the confirm list; where nothing does, it is an open question.

## G. Mandatory quality check at the end of the interview

Per system/domain, a `Feature × Actor × Scenario × Environment` visibility, open questions, unresolved document contradictions, critical invariants and an acceptance coverage report. Do not invent an unknown area and mark it `COMPLETE`. Every question recorded as open has been put to the owner: its `put_to_owner` says when and what they said. A question that was never asked is unfinished interview work, not an open decision, and the stage stays `PARTIAL` until it is asked. The same holds for a confirm-list line without the owner's reply. All of this must persist in the sidecar so that another agent can review it.


**Snapshot scope rule:** `freeze-intent` stores a digest of the files and the owner approval reference; the default is `PARTIAL`. `APPROVED` is chosen only for an intent set whose scope has actually been approved; individual open REQ/ADR records within the same snapshot remain `OPEN`, and PASS cannot be given for the flows they affect.
