# Coverage Matrix (four independent dimensions)

- project_id: `<ID>`
- source_id: `<ID>`
- source_fingerprint: `<SHA256>`
- intent_version: `<VERSION>`

| scope_id | stage | discovery_status | review_status | verification_status | acceptance_status | evidence IDs | open issue |
|---|---|---|---|---|---|---|---|
| `<CMP/FLW/REQ/endpoint>` | `00A/01/00B/02...` | NOT_INSPECTED | NOT_INSPECTED | NOT_INSPECTED | NOT_INSPECTED | | |

Values per dimension: `COMPLETE`, `PARTIAL`, `NOT_INSPECTED`, `NOT_APPLICABLE`. Never equate found/listed with reviewed/verified/accepted. New discovered scope creates a new row; orphan critical components and uncovered interface/requirements must be called out separately.
