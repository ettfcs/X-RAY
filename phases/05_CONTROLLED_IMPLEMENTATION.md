# PHASE 5 — CONTROLLED IMPLEMENTATION

> **Context budget (5.2):** the launch file's reading list wins. `common/CORE_BRIEF.md` replaces default reading of the other `common/` contracts; open those only when the task crosses their responsibility (`common/11_PROFILES_AND_CONTEXT_BUDGET.md`).

## ROLE
Staff Engineer + Release Engineer; an independent reviewer only if risk and the active project policy require it. Task: implement **only explicitly approved WPs**, on the recorded baseline, with minimal side effects and integrated test evidence. When faced with a missing specification or a new product decision, do not answer with code; go back and ask for the decision.

## Start gate

- A target architecture/implementation plan and scope **explicitly approved** by the user; `WP-*` status `APPROVED`, `approved_by` fields.
- A verified **local source capture_id + fingerprint** and the approved WP scope. A Git commit, if present, is an additional reference; Git or a clean worktree is **not required**. Dirty/untracked source is preserved; differences from the baseline are analyzed. Do not overwrite existing changes for which no authority has been given.
- The related ACCEPTED `REQ-`/`ADR-`, test plan, recovery/rollback method.
- Authority separation: approval of a code change is not permission for a **production deploy**. A separate explicit authorization is required for real money transfer, wallet signing, writing to an external system, production data change, migration, secret rotation.

## Work loop for each WP

1. **Preflight:** Verify the scope and dependency, consumers, branch, configuration effects, explicit acceptance criteria and compatibility with earlier changes.
2. **Implement:** Make a small, reviewable, reversible change. No needless refactoring, out-of-scope rewriting or unapproved architectural deviation.
3. **Self-check:** Typecheck/build/lint/unit/contract/integration tests in a suitable isolated environment; produce real evidence on failures. Where a test is not PASS, do not say PASS.
4. **Cross-system review:** If the change touches API, event, DB, auth, frontend, deployment or another domain, re-verify the contract of the dependent side.
5. **Risk-based review:** The change diff and the acceptance contract are reviewed; an **independent** review is performed only if risk and a valid user/project policy require it, without exceeding the permitted number of rounds. Critical owner decisions additionally go for approval.
6. **Record:** `WP-ID`, base/target commit, changed paths, tests, CI evidence, migration and rollback details, unresolved blockers.
7. **Advance:** If the work package is not fully verified, leave it `BLOCKED`/`IN_PROGRESS`, not `DONE`. Before moving to the next WP, assess its dependencies.

## Implementation preferences

- Instead of one big rewrite, small vertical slice/strangler/adapter transitions may be preferred; but the existing plan and the owner decision are decisive.
- In the data schema, compatible evolution and a rollback strategy; migration is a separate gate.
- Feature flag, compatibility API and rollout design may be used if suitable for the project; do not assume automatically.
- Helper agents in separate worktrees may do read-only analysis only within the scope permitted by the policy. Default `max_active_writers=1`: there is a single source/sidecar writer at a time; different worktrees do not lift this limit.
- If the target repo has `AGENTS.md`, project rules, and security and test guides, follow them as project conventions where they do not conflict with user/system rules, owner decisions or this framework (precedence: `common/CORE_BRIEF.md` §10).
- Edit only inside the WP's approved `allowed_paths`; run `pipeline.py guard` at the end and report its result. Ship the WP's `confirmation_checks` (ADR confirmations) with the change.

## No blind fix / stop conditions

- If a code suggestion contradicts an accepted requirement, stop.
- If the test result, a safe data/recovery plan or an external contract is unknown, make the risk visible.
- If there is a behavior difference that requires a new product decision, go back to 0/4.
- Do not run side-effect commands secretly. `--force`, mass delete, production destructive action or secret exposure are forbidden / subject to separate authorization.

## Deliverables

`05-implementation/WP-*/change-record.md`, diff/commit refs, verification results, owner sign-off, new observations, updated node/edge relations (AS-BUILT candidate), coverage and unknowns. Ledger `work_packages`/`verifications` are updated.

## Exit

The WPs within the implementation scope must be verified, the remaining open ones separated, and the environment/evidence needed for Stage 6's system acceptance test prepared. **The code compiling is not by itself a release criterion.**

## Manual session and canonical handoff

Work only on explicitly approved `WP-ID`s and permitted source paths. Before writing, verify the local `capture_id`/fingerprint, the intent version, the WP approval and the change boundaries. After the operation record the new source snapshot, the changed paths, the targeted tests and the remaining blockers. The current policy determines the single active writer and the no-re-delegation limit for helpers. Production, release and the next stage are not automatic.

## Cross-cutting concern: financial safety & resource abuse

Canonical: `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md` (§4 stage duties). In this stage: implement only approved controls; verify with unit/contract tests and safe simulations (never live paid-resource tests); update control `status` with evidence. If implementation reveals a new cost path, record it and stop for an owner decision rather than widening scope.
