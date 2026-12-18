# STAGE GATE — `<stage-id>`

- project, repo commit, intent version
- owner of this gate + review date
- stage artifact index and coverage status
- entry preconditions and evidence refs
- exit criteria by selected stage prompt; per item: `PASS | PARTIAL | BLOCKED` with evidence path
- unresolved critical requirements; relevant owner decision refs
- result: `PASS | CONDITIONAL | BLOCKED` **not auto-filled**
- allowed subsequent work (if conditional): exact safe scope
- approval for next code-changing stage (if relevant): separate explicit owner approval ref
- limitations / untested claims
