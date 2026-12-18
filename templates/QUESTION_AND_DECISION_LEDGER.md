# QUESTION LEDGER — project `<id>`

| Q-ID | Area/feature | Document/source that prompted question | Exact question | Owner answer reference | Decision provenance/status | Outcome REQ/ADR/contract | Status | Asked in session |
|---|---|---|---|---|---|---|---|---|

**Rules:** Reuse previously accepted owner decisions when provenance, scope, status and supersession are still valid; do not ask for the same approval again. An unambiguous user answer with its exact source/response reference is sufficient evidence for the *meaning stated*; a separate confirmation is required only for a new interpretation, material rewrite, conflict, scope change or unresolved authority. Historical, proposed or implementation-derived documents do not become accepted decisions without owner evidence. Preserve original answer link, source revision, acceptance scope, status and any supersession. Identify unanswered branches, error paths, state changes and integrations. Ask 5–10 coherent questions per round unless the user prefers otherwise. Never silently decide on the owner's behalf.

## Interview round `<n>`

- Scope: feature/actor/flow IDs
- Previously accepted decisions reused without reapproval: refs + revision/scope/status checks
- Questions: Q-...
- Owner answers received: refs
- Proposed clarified requirements: REQ/ADR links (not yet accepted if pending)
- Conflicts with historic or superseded docs: list (ask only if still materially unresolved)
- Next uncovered decision dimensions: ...
