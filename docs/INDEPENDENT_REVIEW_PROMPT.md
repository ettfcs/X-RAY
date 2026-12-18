## 5.2 red-team targets (review these first)

1. **Authority forgery.** In a disposable sidecar (default ENFORCED), try to approve a WP, gate, requirement, risk or intent without `approve`: hand-edit ledger/state, edit `state/approvals.jsonl`, reorder/remove records, change the WP brief after approval, downgrade the policy after a signed or enforced approval. `check`/`prepare` must fail. Then try `approve` with stdin not a TTY and with `CLAUDECODE=1`; both must refuse. Document what an attacker with shell access can still do (unsigned chain from scratch, pty) and confirm SSH signing closes it when the key is not reachable.
2. **Release readiness.** Open P1 → `06 → RELEASE` PASS refused; CONDITIONAL must list it; expired risk acceptance counts as open; missing financial concern record refuses PASS; other gates unaffected.
3. **Financial rules.** Alert-only "spend cap", alert claiming hard enforcement, VERIFIED control without evidence/date/source, quantitative exposure without pricing evidence, resolved finding relying on unverified control, `GUARDS` from a non-control — all rejected by `add-record` and `check`.
4. **add-record** cannot set authority statuses or fields; rejects invalid ledgers atomically.
5. **Context budget.** Launch files list only existing files; CORE_BRIEF faithfully condenses common/00/03/05/07/08/09 (compare for lost obligations).
6. **Compatibility.** A 5.1 sidecar validates with warnings only; `adopt-v52` then `--enforce` path works without rewriting history.

## V5.1 additional red-team targets

Do not approve a package by test count alone. With a disposable workspace generated using the actual bundled V3 engine fixture, simulate a crash **after all target files are written and verified but before `migrate-v3.json` removal**. `check` must fail with `PENDING_MIGRATION`, `prepare` must not create a session prompt, and `status` should expose the pending condition. Retry after no user changes must safely restore/retry and preserve recovery evidence. Repeat with a user edit to project-policy.json, project-ledger.json, and investigation-manifest.json individually. Every conflict must fail *before any target is overwritten*. Try an old v1 migration journal missing the `after` set; ambiguous restoration must fail closed.

Verify separate package 5.1, engine 4.1.1 and schema 4.0 version evidence in new state and immutable launch receipts. Compare SHA-256 of **every** file in the 7 canonical stage prompts and the V5 Phase2 depth rubric with the original V5 ZIP: those files must be byte-identical. Distinguish package-integrity tests from actual 00A–06 product pilot and real browser atlas usability, which remain `NOT_RUN` unless evidenced.


# Independent Red-Team Review — Universal System Engineering Pipeline

You are an independent principal software architect and verification engineer. **Do not trust release claims, test count, changelog, or keyword presence as sufficient proof.** Review this extracted V5 framework read-only; use disposable test repositories, never real production operations without explicit user authority.

## A. Preserve the original engineering goal

Compare `docs/PROMPT_QUALITY_CROSSWALK_V5.md`, `references/ORIGINAL_XRAY_CONTEXT.txt` and the V1/V4.1 ZIPs **if independently supplied** to the canonical stage prompts. Independently examine:

1. Phase1 covers full hierarchy, domain+mechanism maps, typed edges, imports vs real calls, registrations/reachability, data ownership, cross-cutting, runtime topology, branch-aware E2E flows, L0–L6 navigable diagram types, source confidence, unknowns and adaptive Phase2 manifest **without slipping into bug fixing**.
2. Phase0A/0B uses all relevant historical docs correctly, reuses current owner-accepted decisions, asks only novel/conflicting/unknown decisions and captures conditional A→B→C/D user intent and acceptance criteria without inventing products from code.
3. Phase2 conducts *deep* DOMAIN/CROSS_CUTTING/END_TO_END inspections, both sides of critical contract boundaries, source-vs-observed-vs-accepted distinctions, conditional/failure/recovery logic, source-linked evidence and incomplete critical-coverage surfacing. Compare the template and rubric; do not use word count to certify completeness.
4. Phase3 compares findings across domains, keeps counterevidence, evaluates actual duplicate versus legitimate bounded context, traces root causes and requirement gaps.
5. Phase4 yields an owner-approved target architecture, dependency-ordered WP, rollback/acceptance and explicit implementation authority.
6. Phase5 preserves dirty local source, restricts writes to approved WPs and verifies proportionately with no implicit production permission.
7. Phase6 produces evidence-backed system acceptance and updated readable, source/REQ/ADR/flow/test-linked living atlas; static file validation is not browser proof.

## B. Test the framework mechanics and policy consistency

Run `python3 tools/verify_prompt_contract.py`, `python3 -m unittest discover -s tests -t . -v`, `python3 tools/build_release.py /tmp/independent_v5.zip` and validate the ZIP hash manifest. Mutate Phase1 chapter number, remove return path and remove Phase2 rubric reference, ensure quality checker fails. Extract ZIP and run the documented command there, not only in developer workspace.

Reproduce V4.1 regressions with disposable sidecars: actual V3→V4 migration including policy+manifest+approved docs; content A→B→A with staged index; failed submodule `init` then retry; dirty source drift; different project identities; freeze-intent interrupted/rollback; snapshot symlink tampering; wrong JSON root; dependency cycles; combined prompt body mutation. V5 tools inherited unchanged from V4.1, JSON schema remains 4.0, so any regression is a blocker.

## C. Try realistic multi-session prompts

Manually simulate two different agent contexts with one local disposable project, once at a selected stage and once after handoff. Check that scopes and document references survive, old accepted owner answers are reused, local source drift makes only affected evidence stale, and unapproved implementation is blocked. If scope permits, follow an authorized representative REQ→FLOW→FND→WP→change→test→atlas proof chain. **Mark any unexecuted component NOT_RUN**, not PASS.

## D. Return exact findings

For every issue: severity, reproduction, precise file/line and version, expected vs actual, user impact, suggested minimal correction, test to prevent recurrence. Distinguish `FRAMEWORK STRUCTURAL`, `PROMPT SEMANTICS`, `REAL-PROJECT PILOT`, `BROWSER ATLAS`, and `PRODUCTION RELEASE`. Never claim a real project or live browser validation based on unit tests or diagrams alone. The exact 24-section edited original is not available in the current archives; do not claim a byte-exact textual comparison unless you receive that exact file.
