# Release notes — 5.2

Two goals: make owner authority real instead of a written convention, and make financial safety / resource abuse a native, persistent, validated concern — without adding a stage or changing stage boundaries.

## 1. Summary of modifications

| Area | Files |
|---|---|
| Owner approvals, writer lock, release readiness | `tools/governance.py`, `tools/pipeline.py` (`approve`, enforcement in `check`/`prepare`/`freeze-intent`) |
| Financial concern rules | `tools/concerns.py`, `common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md`, `templates/FINANCIAL_SAFETY_ASSESSMENT.md` |
| Schemas (additive) | `schemas/project-ledger.schema.json` (`concerns`, `financial`, `control`, `cost_profile`, `GUARDS`, `CTL-`), `project-policy.schema.json` (`profile`, `approval_enforcement`, `approval_signing`), `project-state.schema.json` (`gate_approval`), `investigation-manifest.schema.json` (`concern`) |
| Ledger tooling | `add-record`, `render-atlas` (`tools/atlas.py`), `adopt-v52` |
| Context and profiles | `common/CORE_BRIEF.md`, `common/11_PROFILES_AND_CONTEXT_BUDGET.md`, reading lists in `prepare` |
| Prompts | stage hooks in every `phases/*.md`, orchestrator §5.2, `common/02/03/05/06/08`, question bank §6b, threat-model/supply-chain/privacy lenses |
| Quality guards | `tools/verify_prompt_contract.py` 5.2 anchors, `tests/test_v52_governance.py`, release builder |

## 2. Stage-by-stage integration map

| Requested lifecycle step | Existing stage | Duty |
|---|---|---|
| (owner intent, added) | 00A / 00B | cost appetite, budgets, limit-hit and kill-switch behaviour as REQ/specs |
| Discovery | 01 | cost-bearing inventory, triggers, existing controls, exposed keys, applicability, financial CROSS_CUTTING INV |
| Deep investigation | 02 | entry → fan-out → billable edge, amplification, bypasses, exposure |
| Architecture analysis | 03 | blast radius, shared dependencies, missing boundaries, root causes |
| Remediation planning | 04 | protection architecture ADRs, control WPs, `required_by` |
| Implementation verification | 05 | approved controls, tests, control status with evidence |
| Final validation | 06 / RELEASE | re-verify provider controls, residual exposure, release-readiness rules |

## 3. Risk and evidence model

Finding = existing record + `concerns` + `financial` (category, provider, entry points, flows, existing/bypassable/missing controls, exploitability, usage mode, exposure, blast radius, remediation, dependencies, acceptance criteria, validation method). Severity P0–P3 and finding status are reused (no parallel vocabulary). Controls are nodes with `control` (kind, scope, enforcement, verification status `VERIFIED|PARTIALLY_VERIFIED|UNVERIFIED|MISSING|NOT_APPLICABLE`, dated source, `required_by`). Exposure is qualitative unless pricing evidence, unit, period, currency and assumptions exist.

## 4. Atlas integration

`render-atlas` emits `FIN-financial-safety.mmd` (cost-bearing, unguarded, verified/weak controls) and an HTML section with assessment status, controls and risks, all anchored to ledger IDs.

## 5. Validation rules and gates

See `common/10…` §3. Release-readiness applies only to `06 → RELEASE`; risk acceptance is an owner record with expiry, never "resolved".

## 6. Tests

Run `python3 tests/run_parallel.py` and `python3 tools/verify_prompt_contract.py`.

## 7. Backward compatibility

Schema 4.0 unchanged in meaning; new fields optional; 5.1 sidecars validate with warnings only; `adopt-v52` opt-in; enforcement opt-in for existing projects, default for new ones. Pre-existing tests were kept; suites that deliberately hand-write gates now initialise in LEGACY mode, and enforcement is covered by new tests.

## 8. Remaining limitations

`KNOWN_LIMITS.md` (notably: unsigned approvals are tamper-evident not tamper-proof; no real-project pilot; no guarantee about bills; provider capabilities must be verified per project).

## 9. Adoption

`docs/MIGRATION_TO_V5_2.md`.
