# Financial Safety Assessment — `<project>` / stage `<stage>` / capture `<capture_id>`

Canonical rules: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md`. Records live in the ledger (`add-record`); this page is the readable summary. Never paste secret values or invent prices.

## 1. Owner appetite (00A/00B, link REQ IDs)

| Question | Owner answer | REQ/ADR |
|---|---|---|
| Who pays for usage (we, tenant, end user)? | | |
| Acceptable monthly ceiling / per-user / per-tenant budget | | |
| Behaviour when a budget is exhausted (block, degrade, queue, notify) | | |
| Who may trigger the kill switch; who is alerted | | |
| Free tier / trial rules | | |

## 2. Cost-bearing inventory (01)

| Node | Provider | Billing model / units | A month as configured | A month at the configured maximum | Price read (EV) or recalled estimate | Public trigger? | Guarded by (CTL) | Evidence |
|---|---|---|---|---|---|---|---|---|

Stated budget (who stated it, where), and the as-configured total held against it:

Client-exposed or repo-committed paid keys (location only, never value):

## 3. Provider control verification (06, re-check when providers change)

| Provider | Control | Hard stop or alert? | Scope (account/project/key) | Exclusions | Reporting delay | Verified at | Authoritative source | Status |
|---|---|---|---|---|---|---|---|---|

`ALERT_ONLY` controls are never recorded as `PROVIDER_SPEND_CAP`. If the current source could not be checked, status stays `UNVERIFIED`.

## 4. Risk register (02–04)

| FND | Category | Entry → path | Existing / bypassable controls | Missing controls | Usage mode | Exploitability | Exposure (bound, level, assumptions) | Blast radius | Severity / status | WP / acceptance criteria |
|---|---|---|---|---|---|---|---|---|---|---|

## 5. Containment runbook (04–06)

Detection signal → who is paged → kill switch / cap action → customer communication → recovery and re-enable criteria → post-incident review. Link the runbook evidence (`EV-`).

## 6. Concern coverage record

`scope_id: CONCERN:FINANCIAL_SAFETY_AND_RESOURCE_ABUSE` — discovery / review / verification / acceptance status, rationale, evidence IDs. `NOT_APPLICABLE` requires a rationale.

## 7. Residual exposure (06)

List every exposure that remains unbounded or unverified, its owner decision (risk acceptance APR ID and expiry) and next review date. Do not describe accepted risk as resolved.
