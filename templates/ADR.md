# ADR-<ID> — <Architectural Decision>

- Status: `OPEN | PROPOSED | UNDER_REVIEW | ACCEPTED | REJECTED | SUPERSEDED`
- Applies to product/project: ...
- Date, author/source, approval owner and **exact approval ref**
- Supersedes / Superseded by: ...
- Linked REQ/FEATURE/FLOW/CMP IDs: ...

## Decision drivers
The 2–5 forces that decide this (quality attributes, constraints, owner priorities).

## Context and forces
Business/product goal, documented current behavior vs desired behavior, technical constraints, security/data/privacy/reliability quality attributes.

## Decision
One precise statement, interfaces, invariants, ownership and optional condition branches. Do not confuse implementation-derived behavior with owner intent.

## Alternatives considered
Options, pros/cons, trade-offs, migration/operational effects.

## Consequences
New dependencies, contract requirements, tests, acceptance criteria, cost and risks.

## Confirmation
How compliance is checked by running something: fitness function, architecture rule (ArchUnit, dependency-cruiser, import-linter), contract test, lint rule, query or script — with the command. Implementing WPs ship it in `confirmation_checks`; stage 06 runs it. No runnable check = reported as unconfirmed.

## Open questions
If critical unknown remains, cannot be ACCEPTED.
