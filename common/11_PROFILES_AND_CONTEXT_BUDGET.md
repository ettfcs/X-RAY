# Profiles and Context Budget

Running this framework costs model usage. Spend it on the project, not on re-reading the framework.

## Profiles (`state/project-policy.json` → `profile`)

**FULL** (default): every stage `00A → 01 → 00B → 02 → 03 → 04 → 05 → 06`. Use for products with real users, money, personal data, multiple services or several contributors. The owner is asked twice — to accept the plan after 04, before anything in the code changes, and the result after 06 — and `decide` records the gates in between together with those decisions. A stage in between is settled when it reports `COMPLETE`; the owner can still record a single gate earlier, and a gate recorded `CONDITIONAL` or `BLOCKED` holds the process.

**LITE**: for small or early projects (one deployable, one or two people, limited data/money risk). Allowed extra gate transition `01 → 04`; stages 00B, 02 and 03 become optional. What they would have produced is folded in:

- **00A** also captures the few behaviour specs that matter (main journeys, permissions, money/data invariants, budget appetite).
- **01** produces a compact X-Ray: inventory, entry points, main flows, data ownership, cross-cutting map, cost-bearing components, structural observations. Deliverables in `phases/01_UNIVERSAL_SYSTEM_XRAY.md` §20 may be merged into one `overview.md` plus the generated atlas.
- In **01**, because no audit stage follows, what the full prompt calls a structural observation is recorded as a finding: status `EVIDENCE_BACKED` (read end to end) or `HYPOTHESIS`, with a provisional severity the owner can revise. The Phase-2 investigation manifest, per-investigation prompts and the 00B feature-interview inventory are optional in LITE: produce them only if the owner intends to run 02 or 00B; otherwise put owner questions in `unknowns` and list what was not produced in the overview.
- LITE sessions for 00A, 01 and 04 read short, self-contained prompts (`phases/LITE_00A.md`, `LITE_01.md`, `LITE_04.md`) instead of the full ones, with one result file per stage. The owner is asked twice — to accept the plan after 04 and the result after 06 — and `decide` records the gates in between together with those decisions.
- **04** opens with a short audit section (top findings with evidence and root causes) before the TO-BE plan and WPs.
- 05 and 06 are unchanged: approved WPs only, real verification, owner approvals and RELEASE rules still apply.

**QUICK**: one read-only session for "show me what this system is and what matters most" — the profile to reach for first on any repository. Only stage `01` runs, with `phases/QUICK_XRAY.md` instead of the full X-Ray prompt: product context from existing documents (no interview), a compact AS-IS map, the cost inventory, a sweep of every audit area (`common/12_AUDIT_AREAS.md`) with every supported finding recorded and about ten ranked as the headline, and the generated atlas. No gates are needed because nothing is changed. It is explicitly not a full audit; its records are ordinary ledger records and stay valid when the project moves up.

Move between profiles at any time (`profile QUICK|LITE|FULL`); recorded work stays valid. Typical growth: QUICK to understand → LITE to plan and make a few approved changes → FULL when real users, money or personal data are at stake. A LITE `01 → 04` gate is an owner decision like any other.

## Context budget rules (both profiles)

1. Read exactly the files listed in the launch file: `common/CORE_BRIEF.md`, the orchestrator (coordinators and stage operators only), the stage prompt and stage-specific files. Other `common/` files are reference material, even where a stage prompt names them.
2. Read the root handoff and the scoped handoff; open referenced files only when needed. Never ingest the whole sidecar or all history.
3. Query the ledger for the records you need (for example with `jq` or a short script) instead of loading the whole file into context.
4. Reuse valid evidence and accepted decisions; do not re-derive or re-ask them.
5. Prefer one focused session per scope over one long session; checkpoint before context grows large.
6. Stop loops: if the same failure repeats without new evidence, record `BLOCKED` and move on (`common/09_TEST_AND_EVIDENCE_POLICY.md`).
7. Helper agents are upper bounds, not targets (`max_helper_agents`); do not spawn helpers for work faster to do directly.
8. Read the source once per investigation, not once per topic. `scan.md` states the measured size under `## Size`; when it says the source fits one session's reading, stage 01 plans one sweep for all audit areas and one deep investigation per high-stake group instead of one investigation per area (`phases/01_UNIVERSAL_SYSTEM_XRAY.md`, Audit areas).
9. Ask the owner by what is at stake, not by how much could be asked: what a source answers is confirmed as one list, what follows from an earlier answer is recorded as derived, and only high-stake areas are specified in full (`common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md` §B, §D2, §F2).

## Two starting points

X-RAY serves both unfamiliar systems and systems you already know.

**Unfamiliar system (full discovery).** Start at 00A → 01 and build the AS-IS atlas before deciding anything. Use FULL for anything with real users, money or personal data; LITE otherwise.

**Known system, ongoing change (impact-driven).** Do not re-run all stages for each change.
1. 00A (delta): record only new or changed intent; reuse accepted REQ/ADR.
2. `check` and the drift report show what changed; refresh only the affected X-Ray areas in a scoped 01 session (or `snapshot-source` after review when nothing structural changed).
3. 04: one small WP with `allowed_paths`, acceptance criteria and ADR confirmation checks.
4. 05: implement; run `guard`.
5. 06: impact-driven acceptance of the touched flows and controls; regenerate the atlas.
Run a periodic full pass (02/03) when drift accumulates or before a major release.

## Mechanical inventory

`scan` lists what a script can find without judgement (languages, manifests, routes, function handlers, data-access rules, schedules, billable providers, environment variable names, infrastructure, tests, AI instruction files, and textual leads for unreferenced files, missing paths and unimported dependencies) into `01-system-xray/scan/`. `run 00A` and `run 01` refresh it automatically. Sessions start from `scan.md` instead of enumerating the tree, and treat every line as a candidate to verify, not as evidence. The scan knows a limited set of languages and frameworks and says where it found nothing ("What this scan could not see"); there the session builds the inventory by reading. No stage depends on the scan recognising the stack.

## Sidecar layout

In-repo (`<repo>/.xray/`, the default) or external (`init --outside` → `<repo>.engineering`). The in-repo layout stores no absolute paths and is excluded from the source fingerprint. It is kept out of the project's Git on the machine that created it, so findings are not published by accident; the owner runs `xray share` to commit it, after which it survives ephemeral cloud agent containers and works on any machine. Choose external when the engineering record must not live in the product repository at all.

## Harness support

X-RAY is harness-neutral. `prepare` writes permission settings for harnesses with a documented permission model (Claude Code settings file, Codex sandbox command) and every harness can use `pipeline.py guard` at session end. See `docs/HARNESSES.md`.
