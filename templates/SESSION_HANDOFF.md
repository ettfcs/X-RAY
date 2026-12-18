# Session Handoff — `<session-id>`

- project_id / source_id: `<...>`
- local repository / sidecar: `<paths>`
- role / stage / INV-ID or WP-ID: `<...>`
- local source fingerprint / Git HEAD if any: `<...>`
- owner intent snapshot version / status: `<...>`
- policy and authorization: `<READ_ONLY|OWNER_APPROVED_WP>` with approval reference
- actor/model and time: `<...>`

## Completed scope and evidence

| ID | Actual completed work | source/evidence paths | current? | four-dimensional coverage |
|---|---|---|---|---|

## Open decisions / integration gaps / contradictions

For each decision the owner must make, give the exact `approve` command.

| ID | Why open | Owner needed? | Related REQ/ADR/node/flow |
|---|---|---|---|

## Leads for later stages (unverified)

Things you noticed that are outside this stage's job (for example a suspected defect seen during 00A or 01). One line each with `path:line`; they are leads for the stage that owns them, not findings, and the next session must verify them before relying on them.

## Artifacts and actual hashes

Record relative sidecar file paths and hashes, NOT verbose transcript dumps. Cross-domain conditional calls and unchanged but important dependencies must have explicit references.

## Exact manual next steps

First line: the stage status you recorded and the single step the owner should take next (what `xray next` will show).

1. Re-run unified check and compare local source fingerprint.
2. Read relevant manifest-listed approved decisions and related evidence.
3. Continue only assigned scope. Do not rerun valid evidence without drift.

## End-of-session versus end-of-stage

Session: IN_PROGRESS/PARTIAL/DONE. Stage: NOT_STARTED/IN_PROGRESS/PARTIAL/COMPLETE/BLOCKED. Gate: UNASSESSED/PASS/CONDITIONAL/BLOCKED; an end-of-session summary is not phase PASS or owner approval.
