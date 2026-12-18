# Common Contract — Authority, Gates, Source Precedence

## 1. Approvals between stages

- `00A → 01`: *draft + open questions* about the product vision, actors and critical constraints; the product owner's approval for this preliminary foundation. Missing product behaviors are opened in 0B.
- `01 → 00B`: AS-IS atlas, source references, coverage, the Phase2 Investigation Manifest, uncertain design areas in the documents.
- `00B → 02`: the accepted baseline of critical behavior and authority/finance/data invariants; scope-based **blocked** for open critical decisions. Areas that are not completed cannot receive a safety-critical verdict.
- `02 → 03`: the recorded dossiers of the three related research axes, evidence/unknown/coverage statuses; missing evidence is made visible.
- `03 → 04`: the same code/intent baseline in all reports, reconciled duplicate/conflict/root cause graph, decisions that need confirmation.
- `04 → 05`: the product owner's explicit, separate approval for the *target architecture, plan and implementation scope*. This approval is not a production action.
- `05 → 06`: change commits, test/CI evidence, failed/partial WP records. If a critical WP did not pass, it is an acceptance blocker.
- `06 → Release`: requirement/evidence-based E2E acceptance, living AS-BUILT atlas, residual risk approvals and, separately, explicit deploy authority.

## 2. Manual gate decision

The gate result (`PASS`, `CONDITIONAL`, `BLOCKED`) rests on the coordinator's evidence-based assessment, but is recorded **only by the product owner** with `tools/pipeline.py approve --kind gate ...` in their own interactive terminal (hash-chained `state/approvals.jsonl`, optional SSH signature). The agent prepares this command, does not run it; it does not write the gate/approval fields in `state` or the ledger by hand. While `approval_enforcement: ENFORCED`, `check` and `prepare` reject an authority that has no linked approval record; `tools/pipeline.py` **never makes any gate PASS automatically**. Before declaring `PASS`, the agent must show in a file which conditions were met and, if any, which authorized approval was obtained. `CONDITIONAL` does not automatically permit the next critical work.

## 2a. When the owner is asked

In LITE and FULL the owner is asked twice: after stage 04, to accept the plan before anything in the code changes, and after stage 06, to accept the result (`decide` shows one sheet and records the proposed requirements, decisions, work packages and every gate due up to that point in one step). Between those two points a stage that reports `COMPLETE` is followed by the next one without a gate decision; its gate stays `UNASSESSED` until the next decision point, and what it proposed stays proposed. Do not ask the owner for a gate between the decision points and do not treat an `UNASSESSED` gate after a `COMPLETE` stage as a blocker. The owner may record any single gate earlier; a gate the owner records as `CONDITIONAL` or `BLOCKED` holds the process at that stage. Nothing here changes §2: no gate is passed by an agent or by the tool, and stage 05 does not start without the owner's `04 → 05` gate and an individually approved work package.

## 3. Authority

The Product Truth explicitly accepted by the current owner is binding with respect to the target behavior. Code and observations report the current reality; neither can conceal the other. If the source documents contradict each other, the priority/supersession records are examined and the decision owner chooses. `ARCH-DECISION LOCK` is not an authority to silently make a technical recommendation final.

## 4. Currency and version

The primary identity of the source is the `code_baseline.fingerprint` taken for the **current local working tree** and the contextual `capture_id` record; if Git exists, branch/HEAD is kept as additional provenance, and a commit or clean worktree is not required. Stage 2 researchers are compared against the same *source capture record*; if the source changes, a current baseline is taken and only the affected evidence/INV/WP is marked `STALE_BASELINE`. Do not clean up or request a commit of the user's staged/unstaged/untracked changes. Projects without Git are also in scope. If the approved intent baseline changes, record the impact analysis of the related Phase2/3/4/5/6 claims. Do not present an old report as a new snapshot.

## 5. Information protection and permissions

- In the AS-IS discovery, Product Truth, audit and blueprint stages there is no writing to the project source code (permitted document production may happen in the sidecar).
- Do not bulk-export production data, and do not write secret keys or credentials into the report; document the **method** of using connections and secrets and hide the values.
- Tests/builds may have side effects: network/database/backend payment/job dispatch/sandbox boundary must be tested; heavy tests or tests affecting a real external system must not be done without an isolated environment.
- In Stage 5, code changes only in approved WPs; separate explicit authority for production/irreversible actions.
- For privacy and platform security, review the local storage/access authorizations; the sidecars of the five projects are separate from each other.

## Canonical machine stages, active policy and verification

Use `00A → 01 → 00B → 02 → 03 → 04 → 05 → 06 → RELEASE`, not integer phase IDs. `check` confirms structural integrity and working source freshness, but cannot issue a gate PASS, grant source write access, approve an architectural choice, or authorize a release. Read `state/project-policy.json` for assistant limits and review budget; effective system/user/platform policies take precedence. Do not impose mandatory second review for every WP. Only inspect and test as required by changed behavior and risk; reuse unaffected comparable evidence.

## 5.2: production readiness is separate from stage completion

Only `06 → RELEASE` is subject to release-readiness rules: no unconditional PASS while any P0/P1 finding is open (unless covered by an unexpired owner risk acceptance), while the financial-safety concern is unassessed, or while a control required by an accepted REQ/ADR is unverified; a CONDITIONAL release lists every open P0/P1 in `unresolved_blockers`. Other gates are never blocked by these rules. Risk acceptance (`approve --kind risk`, time-boxed for P0/P1) records a decision; it never reports a risk as eliminated.
