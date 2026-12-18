# Risk-Proportionate Verification, Baselines and AI Evaluation

The project may define test tiers, timeouts, budgets, maximum retries and prohibited external side effects. Always respect these plus platform/user policy. No automatic full test matrix; repeat only when source or environment changed in a relevant way. Use already valid evidence when still applicable. Capture code fingerprint, intent version, environment, configuration classification, workload, test input, result, artifact link and limitations. Never promote source/static evidence to runtime acceptance.

For Phase0–1, identify existing measurements and test architecture without heavy execution. Phase2–3 may run only authorized/isolated targeted checks. Phase4 defines required tests per WP, keeping successful unaffected results reusable. Phase5 uses change-proportional verification; when the same failure repeats without new evidence, stop the loop, report BLOCKED and continue independent authorized work. Phase6 runs system acceptance against project-specific requirements; unresolved critical checks remain BLOCKED/NOT_RUN.

## Baseline to outcome

Create applicable `metrics/before-after` records: metric, method, unit, source fingerprint, environment, configuration, workload, observation window, value, uncertainty. Compare after with same method and sufficiently comparable load. Do not claim gains without measurements. Examples: API p95 error rate, recovery time, resource cost, mobile crash rate/battery, game frame time or save consistency.

## AI products (only if the project actually contains AI behavior)

Record model & prompt versions, allowed tools, representative test scenarios, sample/source provenance, task success rubric, failure classes, reruns when stochastic output matters, latency and cost. Security gates do not substitute for output-quality evaluation. The benchmark itself must not send sensitive data or execute real high-impact actions. Compare versioned results only with comparable evaluation inputs.

## Architecture Atlas acceptance

Deliver editable diagram sources plus viewable output, a browsable index, and links from master → domain → component → mechanism → source/requirements/tests. Mark SOURCE_DEFINED and OBSERVED relations differently. At least statically validate local paths and SVG XML; verify real browser rendering/zoom/search/filter by running a supported browser or by manual inspection, record skipped checks as NOT_RUN. For inaccessible source links, mark unavailable rather than invent a destination.
