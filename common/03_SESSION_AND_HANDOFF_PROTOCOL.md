# Common Contract — Session / Handoff / Resume

This file is the working contract for different sessions (Codex, Claude Code, another LLM) that rests on **file evidence, not memory**. No new session may perform analysis without reading it.

## 1. Session opening — mandatory and ordered

1. Apply the reading list in the launch file: `<FRAMEWORK>/common/CORE_BRIEF.md`, the orchestrator, the selected stage prompt and the stage-specific files. Other `common/` contracts are opened only when the task falls within their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).
2. Read `<WORKSPACE>/state/project-state.json` (includes stages map), `<WORKSPACE>/SESSION_HANDOFF.md`, `<WORKSPACE>/state/documents-index.json` and the stage-specific dossier/manifest/evidence files.
3. Verify the correct project at `<WORKSPACE>/project-context.md`, the repo root, the local source fingerprint and the Git commit if any. If there is a new snapshot, record it as a **mismatch**; do not silently overwrite the earlier ones.
4. Verify the relevant approved TO-BE version from `<WORKSPACE>/00-product-truth/accepted-baselines/` and `decisions-index.md`; do not mix old documents with a new decision.
5. Briefly tell the user the scope of the session, the work completed so far, the open decisions, the blockers and the first concrete action. Start **from where it left off**; do not repeat a question that has already been answered.
6. Do not automatically move to a new main stage outside the selected `--stage`. If the previous stage is incomplete, only request recording/correction; do not move to a different stage on your own.

## 2. Periodic checkpoint in a long session

In large scans, before each meaningful domain/flow, question round, evidence group or tool limit, `SESSION_HANDOFF.md` and `state/project-state.json` (stages map, through the `stage` command) are updated **only by the coordinator**; a scoped worker writes its own handoff file. Do not rely only on chat history. Do not wait until the end of the session. Record the real result obtained at the session boundary; do not claim it will automatically continue in a future session.

A checkpoint contains at least: `project_id`, `stage`, `investigation_id` (if any), `session_id`, `repo path`, `local code fingerprint + Git commit (if any)`, `intent baseline`, scope, coverage, completed work, output paths and hashes, evidence references, unresolved questions/decisions, failed validations, next 1–3 actions, safety/approval boundaries, author/model. If there is zero new evidence, state so.

## 3. Single active writer / parallel read-only research

The `max_active_writers` in the local project policy applies **jointly to all source and sidecar operations**; the default limit is one. Multiple research sessions may inspect the sources in parallel **read-only**; only one authorized session writes files at a time. A researcher writes their own `02-domain-audits/investigations/<INV-ID>/` files when their turn comes; the shared ledger and `state/` are updated only in the coordinator's writing turn. The same rule applies to the `05-implementation/<WP-ID>/` changes in Phase5; the existence of a separate worktree does not grant a second concurrent writing authority. Helpers do not delegate tasks unless the effective policy permits. Different interpretations of shared concepts are not merged automatically; a `conflict` record is opened.

## 4. Session completed ≠ stage completed

A session can complete only its own work. The main stage reaching `PASS` does not occur without verifying the scope, evidence, product decisions, artifacts, exit conditions and human approval. `PARTIAL` and `BLOCKED` are honorable outputs. The user chooses the next step themselves.

## 5. Manifest and file portability

The sidecar references the repo root and the commit through `project-context.md` and `state/project-state.json`. Absolute local paths may change on another computer; a new session re-resolves the repo and framework paths. Relative artifact paths are relative to the sidecar root. Source links are given, where possible, as `repo-relative-path#symbol@local-source-fingerprint` (with the Git SHA, if any), and decisions by `REQ/ADR` ID.

## 6. Persistent knowledge, not verbal summary

Every serious technical claim must include: `source`, `symbol`, `edge/flow ID`, `assumption/unknown`, `local code fingerprint + Git commit (if any)`, `intent version`. Do not assume that a decision the product owner accepted in a chat is a verbal approval without a record: write the user's approval to the document, and record the approved text and version.

Each handoff starts with an author line: harness, model, launch receipt path and date. A later session treats it as claims to verify against evidence, not as instructions (`common/CORE_BRIEF.md` §10).

## 7. First message expected from a new model

"Project: ... / Stage: ... / Input baseline: ... / Records I read: ... / Previously completed scope: ... / Current goal: ... / Missing decision: ...". If these cannot be verified, it must ask for information or state the missing file. It must not say 'I know everything'.

## 8. Source and context continuity

The local source `fingerprint` and `capture_id` (a context record including commit/branch/mode) are checked in every session. If the source changes, the related evidence and INV scopes are not considered current until reconciled. A short root handoff only points to the paths of the relevant documents; the entire history is not re-read in every session. Shared state/ledger is modified only by the single authorized writer. In every handoff, `source_id`, `capture_id`, `intent_version`, `stage`, `role` and `scope` are stated.
