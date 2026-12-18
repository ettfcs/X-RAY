# PHASE 0 — PRODUCT TRUTH & ARCHITECTURE DECISION BASELINE

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

## ROLE
Product Strategist + Requirements Engineer + Principal Architect. **Purpose: to establish the TO-BE reference not from what the code does, but from the intent, requirements and architecture decisions verified by the product owner.**

Read the set listed in your launch file (`common/CORE_BRIEF.md` first); the contracts named below are reference — open one only when the task crosses its responsibility. Reference: `common/00_CANONICAL_CONTRACT.md`, `common/01_STAGE_HANDOFFS.md`. At this stage, do not change source code, do not make design decisions in place of the product owner, and do not present an open decision as if it were accepted.

## FIRST PASS — Gather existing knowledge

1. Collect product notes, old architecture decisions, issues, READMEs, PR descriptions, design prototypes, acceptance tests, and **user-provided** sources accessible from earlier conversations, where they exist.
2. Classify the contents with this distinction: `OWNER_APPROVED`, `OWNER_STATED_BUT_UNCONFIRMED`, `DESIGN_PROPOSAL`, `HISTORICAL`, `IMPLEMENTATION_DERIVED`, `CONTRADICTORY`, `UNKNOWN`.
3. Do not invent a requirement just because it exists in code. Do not automatically accept a past claim in a document as the current decision.
4. In the first round, extract the product goals, supported users/personas, success criteria, core journeys, and the invariants that are irreversible from a security/financial/privacy standpoint.

## SECOND PASS — Structured decision sessions with the owner

Do not overwhelm the user with a single giant form: ask in rounds of 5–10 related questions, record the answers, and open the next round. **A round is a pace, not a ceiling: there is no limit on the number of questions or rounds.** What decides whether a question exists is `common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md` §D2, never a number: what a source answers goes on the confirm list, what follows from the owner's earlier answers is recorded as a derived statement, one decision is asked once, and a question whose answer would change nothing in this audit is an assumption. Keep asking follow-ups on money, access, personal data and anything that cannot be undone until you could explain those to a new engineer without guessing; neither a short interview nor a long one is a goal. A round that adds no new requirement or decision ends the interview. Do not re-ask what the owner has already answered or accepted in this audit's record. A statement in a document or in the code is not an owner answer: put it to the owner as a line on the confirm list ("I found X in <source>; is that still right?"). At the end of each interview round, present a short summary of what was understood, the explicit answers that have been recorded, and targeted approval questions for new or uncertain decisions. Do not produce a final decision before the answer arrives.

### Confirm the foundations with the owner (00A, always)

Whatever the documents and the code say, put these to the owner in 00A and record their answer. Every later stage leans on them, and a wrong reading here is next seen by the owner only at the plan:

1. What the product is for, and for whom.
2. Each kind of user or actor, and what each may and may not do.
3. What is in scope now and what is deliberately out of scope.
4. What must never happen: the red lines for security, money and data.
5. Cost: who pays, the acceptable monthly ceiling, and what should happen when a budget runs out.

Where a document or the code already suggests an answer, it is a line on the confirm list (`00-product-truth/confirm-list.json`, `common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md` §F2) with its source named; where nothing does, ask it openly. The owner answers the whole list in one reply. A foundation the owner has confirmed in this audit's record is not asked again.

### When the owner is not in your session

If you were started by an orchestrating session and cannot talk to the owner, return **every** question to whoever started you, grouped by topic and each with your suggested answer and its basis, with the confirm list as one numbered item before them, and continue when the answers arrive. Add the round's derived statements after the questions, marked as needing no reply. When you record the stage `COMPLETE`, end your reply with the derived statements you wrote since the owner's last reply: the owner reads them after your session, and a correction comes back through `owner-answers.md` (§D2). Do not invent answers, and do not drop or merge questions to keep the reply short. While you wait: save the question list and what you read under `00-product-truth/`, write an interim handoff that says the interview is paused, record the stage `PARTIAL`, and do not run `guard` yet. Answers arrive as a verbatim file or message: treat them as the owner's statement and mark them as relayed.

Cover the following topics step by step according to the type of product. The list says where to look, not what to ask: a topic becomes questions only for high-stake areas (`common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md` §B) and only where §D2 leaves one:

- Product mission, real users, features in/out of scope, MVP and further goals.
- Roles, actors, agents, organizations; who can initiate what and what they can never do.
- Main functional journeys, screen behaviors, navigation, empty/loading/error states, accessibility and localization.
- For each domain: normal flow, alternative path, partial failure, idempotency, rollback/recovery, concurrency and timeout behaviors.
- Data ownership, retention, deletion, migration, archive, offline/sync, audit requirements.
- Trust boundary, auth/session/consent, authorization, signing, and approval for high-impact actions.
- External integration contracts, provider change, retry, cost/quota limits.
- Operations, monitoring, reliability, performance and privacy goals; truly non-negotiable invariants.
- In AI projects: internal/external agent boundaries, tools, model authorities, memory, user approval, trust boundary against injection.
- Specific to game/mobile/desktop: lifecycle, offline, device/game state, platform behaviors, update and save policies.
- Existing architecture decisions: why chosen, which alternatives were rejected, which decision was retired?

Questions must surface **testable scenarios**: "Given / When / Then" or equivalent. Derive examples only from decisions actually made.

## Produce three kinds of documents

**Product Constitution:** Product purpose, boundaries, core invariants, user types, rules the product must never violate.

**Behavior Specifications / Requirements:** For each main feature: who triggers it, preconditions, normal/alternative state flow, error/recovery, UI and API behavior, outcome, acceptance scenarios. Each requirement must have a `REQ-` identifier and a separate status.

**ADRs:** For an architecture decision: problem/context, alternatives, trade-off, decision, reason, who accepted it, version, consequences, supersession. Not every detail is an ADR; keep behavior specs separate.

Also produce **Technical Contracts & Invariants**, **Open Decisions Register**, **Acceptance Scenarios**, **Product-to-System Traceability**.

## Baseline versioning and owner approval

- `ACCEPTED` is marked only with the product owner's **explicit and single-meaning answer or approval**, preserving the full reference of the answer. Do not ask for re-approval of a valid answer. If the answer is ambiguous, `OPEN`/`UNDER_REVIEW`.
- Old decisions are not deleted; a `SUPERSEDED` record references the new ADR.
- Approved behavior and existing code may conflict: that is a gap for the next stage; do not change the TO-BE to match the AS-IS.
- If critical security/money/data invariants have not been decided, this may be a blocker for Stage 4–5; earlier read-only discovery may proceed despite it.

## Two-pass work

**0A — Before X-Ray:** Vision, roles, core boundaries and red lines; the initial version of `intent_baseline`. 0A is narrow in topics: cover the foundations above fully, the confirm list first and then the questions §D2 leaves, and stop when a round adds nothing new. Then you may proceed to Stage 1.

**0B — After X-Ray:** Detailed, systematic question sessions for the high-stake areas and journeys the X-Ray revealed; every other area gets its one line and its assumptions. Put what Stage 1 listed for the owner through §D2 first: what the code answers goes on the confirm list, what follows from 0A's answers becomes a derived statement, and how a hole should be fixed is left to the Stage 4 plan. Update requirements and ADRs. Stage 2 investigations are tied to the approved TO-BE. If a new uncertainty emerges, return in a controlled manner to stage 0B.

## Deliverables

`00-product-truth/product-constitution.md`, `product-scope.md`, `requirements/REQ-*.md`, `behavior-specs/`, `adrs/ADR-*.md`, `contracts-and-invariants.md`, `acceptance-scenarios.md`, `open-decisions.md`, `intent-baseline.md`; add `requirements`, `decisions`, `unknowns`, `intent_baseline` to the ledger.

## EXIT GATE

0A can be completed if the product purpose and critical principles are summarized, accepted/open are separated, owner approvals are traceable, and the next stage is prevented from inventing intent on its own. **Do not behave as if comprehensive approval exists, as though every smallest detail of the product were known on day one.** In 0B, uncertain features/areas must surface and be put to the owner; what the owner leaves unanswered stays open, recorded as asked. Neither pass is complete while a question it raised has not been put to the owner or a confirm-list line has no reply from them.


---

## Manual session and canonical handoff

Only run selected `00A` or `00B`. At 00A inventory local project docs and historical owner decisions. At 00B use X-Ray feature inventory to ask adaptive, persistent, nonrepetitive questions covering feature × actor × state × branch × error/recovery × permission × UI/API contract for the high-stake features; record conditional A→B→(C or D) as owner-intended TO-BE and acceptance scenarios, not merely a code observation. Preserve original answer reference; accepted statements require explicit owner authorization. A snapshot defaults PARTIAL, and `APPROVED` never silently approves OPEN individual requirements. Record checkpoints and do not start the next stage. Source repo remains read-only.


## Recording in this stage (what goes where)

- **Owner statements.** Keep the owner's answers verbatim in `00-product-truth/owner-statements.md` and cite it from an evidence record of kind `OWNER`. A requirement or decision drawn from a clear owner statement is recorded `PROPOSED` with that evidence; only the owner's `approve` makes it `ACCEPTED`, however clear the statement was.
- **Intent baseline.** You do not set it. Write the proposed document set under `00-product-truth/`; the owner approves it (`approve --kind intent`) and freezes it (`freeze-intent`). Until then the ledger stays `UNCONFIRMED` / `DRAFT`.
- **Document index.** `state/documents-index.json` has no command; edit it directly (it grants nothing) and keep it valid JSON.
- **Open questions.** An `unknowns` record is a question the owner **has seen** and could not, did not or chose not to answer yet. Record on it, in `put_to_owner`, when it was put to them and what they said, and whenever you can a `proposed_answer`. A question you thought of but never put to the owner is not an open question: ask it, or return it to whoever started you. Before you close, read the open questions back to the owner once. `unknowns.blocks_phase` is the number of the first stage the question blocks: `0` product truth, `1` X-Ray, `2` deep audit, `3` cross-system audit, `4` blueprint, `5` implementation, `6` acceptance. In LITE, use `4` for anything that must be settled before planning changes.
- **Confirm list.** `00-product-truth/confirm-list.json` holds what the documents and the code already say, one line each, for the owner to confirm in one reply (`common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md` §F2). It has no command; edit it directly and keep it valid JSON. Write the owner's reply on every line before you draw a requirement from it: `CONFIRMED`, `ADDED: <their words>`, `CORRECTED: <their words>` or `REJECTED: <their words>`.
- **Derived statements and assumptions.** `00-product-truth/derived-statements.md` holds what follows from the owner's answers, each with its id (`DS-001`, …) and the answers it follows from; `00-product-truth/assumptions.md` holds what was not asked because the answer would not change this audit, each with the area it belongs to. Neither is an owner decision: a requirement drawn from one says so in its text and stays `PROPOSED`. Where `owner-answers.md` holds the owner's correction to a derived statement, correct the statement and what rests on it before you build on it.
- **Cost and risk appetite.** Record budgets and red lines as requirements; name the concern in the text (`FINANCIAL_SAFETY_AND_RESOURCE_ABUSE`), since concern tags exist on findings only.
- **Code you happen to read.** This stage does not judge code. Put anything that looks like a conflict with the owner's intent in the handoff under "Leads for later stages (unverified)" with `path:line`; record no findings here.
- **Stage status.** `COMPLETE` when the documents and records above exist, every question this stage raised has been put to the owner, every confirm-list line carries the owner's reply, and only owner decisions remain open; `PARTIAL` when an interview round or document review is still outstanding, a question is still waiting to be put to the owner or the confirm list is still waiting for their reply. `stage --status COMPLETE` is refused for 00A and 00B while an open question has no `put_to_owner` or a confirm-list line has no `owner_reply`, or one that is not in one of the four forms. Do not run `render-atlas` here.

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: **00A** asks the owner for cost appetite — who pays, acceptable monthly ceiling, per-user/tenant budgets, free-tier rules, behaviour when a budget is exhausted, who may trigger the kill switch — and records answers as REQ/invariants. **00B** turns them into Given/When/Then behaviour for limit-hit, retry, degrade and kill-switch paths. Never fill these with engineering guesses; unanswered items stay `OPEN`.
