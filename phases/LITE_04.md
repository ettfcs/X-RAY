# LITE 04 — Plan: what to change, in what order

**ROLE — Staff Engineer.** Turn the findings into a small, ordered plan the owner can accept in one sitting. **Read-only**: no source edits in this stage.

Your reading list is `common/CORE_BRIEF.md` and this file. `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` is reference for cost controls.

## 1 — Inputs

Read the previous handoff, `01-system-xray/overview.md`, `00-product-truth/product-truth.md`, `00-product-truth/owner-answers.md` if present, and query the ledger for findings, requirements and unknowns. Re-open the source for every finding you plan against; a plan built on an unverified record is a guess.

## 2 — Root causes first

Group the findings by root cause (several findings often share one). Add `root_cause` to each finding (`add-record --replace`). Revise a severity only with a stated reason.

## 3 — A plan sized to the project

- **Work packages: three to five in this round**, the ones that remove the most risk first. Each is small enough to implement and verify in one session. If more work exists, list it at the end of the plan as "later rounds" in one line each; do not write packages for it now.
- Each package (`work_packages`, status `PROPOSED`): `finding_ids`, `requirement_ids`, `allowed_paths` (the only source paths the implementer may touch), `acceptance_criteria` that can be checked by a command, `test_plan`, `rollback_plan`, `depends_on`, and `confirmation_checks`. Write its brief to `04-engineering-blueprint/implementation-packages/<WP-ID>.md`: the owner approves that file.
- A package that cannot be decided until the owner answers something is `BLOCKED` with `blocked_by` naming the `UNK-`/`ADR-` IDs. Prefer packages that need no open answer in the first round.
- **Decisions (ADRs): only where a real choice exists** between alternatives with different consequences. Record them `PROPOSED` with context, alternatives, the decision and a `confirmation` (how stage 06 will check it was followed). An obvious fix needs no ADR.
- Cost controls you plan are `TO_BE` control nodes (`CTL-…`) with `GUARDS` edges to what they protect. Never invent prices; an alert is not a cap.
- Questions for the owner: `unknowns` with a `proposed_answer` each. Ask whatever the plan truly depends on.

## 4 — One file for the owner

`04-engineering-blueprint/plan.md` — in this order: what will be safer after this round (three lines); the packages in order with what each changes and how it is verified; decisions proposed and why; questions with your suggested answers; what is deferred to later rounds. Keep it readable in five minutes. Run `render-atlas --reality TO_BE` if you recorded TO_BE nodes.

## 5 — Finish

Record `stage --stage 04 --status COMPLETE` when the packages, briefs and `plan.md` exist and only the owner's acceptance remains; `PARTIAL` if the plan must be redesigned after answers. Run `check`, write the handoff, run `guard` last. The owner accepts the plan with one command (`decide`): suggested answers, requirements, decisions, the ready packages and the gates together. Do not record any of that yourself and do not start implementation.
