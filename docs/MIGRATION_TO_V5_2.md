# Adopting 5.2 in an existing project

5.2 keeps data schema `4.0`; every new field is optional. Existing 5.1/V4 sidecars validate unchanged. Nothing historical is rewritten or reinterpreted.

## Steps

1. Back up the sidecar (copy the `<project>.engineering/` folder).
2. Point your tooling at the 5.2 framework directory and run `check`. Expect new **warnings** only:
   - `LEGACY_APPROVAL (not enforced): …` — authority fields not bound to approval records.
   - `CONCERN NOT ASSESSED: FINANCIAL_SAFETY_AND_RESOURCE_ABUSE …` — the concern has no coverage record yet.
3. `python3 tools/pipeline.py adopt-v52 --workspace WS [--profile FULL|LITE]` — adds `profile`, `approval_enforcement: LEGACY`, `approval_signing: {mode: NONE}` to the policy and records the adoption in state.
4. Optional, recommended — enforce owner authority:
   1. (Optional) configure SSH signing in `state/project-policy.json` (see START_HERE §3).
   2. Re-approve each item listed by `adopt-v52 --enforce` with `approve` in your own terminal (allowed while LEGACY; re-approval of already-approved items is supported).
   3. `adopt-v52 --workspace WS --enforce`. It refuses while any authority remains unbound and lists what is missing.
5. Assess the financial concern in the next relevant session: 01 inventory (or 06 for projects near release). Record the coverage record `CONCERN:FINANCIAL_SAFETY_AND_RESOURCE_ABUSE` (`NOT_APPLICABLE` needs a rationale).
6. Optional: `render-atlas` to generate the ledger-driven atlas next to any hand-made one.

## What changes for agents

- Launch files list a short reading set (`common/CORE_BRIEF.md` first). Old launch files remain valid history.
- Agents must not write authority fields; they prepare `approve` commands for the owner.
- Ledger writes should go through `add-record`.

## Compatibility notes

- Engines ≤5.1 reject 5.2 policy fields (`additionalProperties: false`). Do not run old engines against adopted sidecars.
- A `06 → RELEASE` PASS recorded before 5.2 is re-evaluated by today's rules on `check`. If it now fails, that is a real readiness gap to resolve or explicitly accept; the historical record itself is not modified.
- `migrate-v3` output starts in LEGACY mode; run `adopt-v52` afterwards.
