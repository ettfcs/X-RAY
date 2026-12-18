# Verification: what can and cannot be claimed

`python3 tools/pipeline.py check --workspace ...` reports STATE schema, LEDGER schema, PROJECT/SOURCE identity, REFERENCES and dependency DAG/supersession, INTENT_SNAPSHOT exact file set and digests, MANIFEST schema and identity, SOURCE_MANIFEST integrity, and local SOURCE current fingerprint drift. This requires `jsonschema>=4.21,<5` for deterministic validation. A missing package yields explicit error, never quiet success.

- Exit 0: checked machine-readable structure valid and current local source matches baseline (possible nonblocking warnings remain; review them).
- Exit 1: invalid, inconsistent, missing or pending transaction; owner/engineering action required.
- Exit 3: current source differs from recorded fingerprint, even if Git HEAD is unchanged; stale evidence review required.
- `check` cannot establish actual product correctness, complete coverage, runtime/production health, content authenticity of owner approval reference or working browser interactivity.

**Minimum regression**: same HEAD with unstaged/staged/untracked changes; identical local bytes at a different commit; missing source root; dirty Git submodules; swapped project ledger; mismatched intent approval states; invalid ledger freeze preflight; controlled freeze failure rollback; interrupted freeze recovery; added snapshot document or symlink; 00A/00B gate transition schema; invalid investigation status with validator and absent validator; WP/INV cyclic deps; REQ/ADR missing or cyclic supersession; scoped coordinator prompt and conflicting options; non-Git local fingerprint; views across AS-IS/TO-BE; valid/invalid atlas link tree; wrong JSON root types without traceback; exact combined prompt body mutation; canonical WP status; V3→V4 migration. Tests must not access network or mutate any source except disposable temporary test repos.

**Real project pilot (not part of package unit tests):** choose specific local repository and source baseline with user permission. Run 00A→01→00B, several INV sessions, 03, approved WP plan, a tiny approved change in test branch, 06. Record separate evidence for each stage, source drift/handoff, owner questions, atlas browser quality, performance measured if relevant, number of blockers/retries, coverage and final acceptance. Do not assert a successful real pilot until it happens.
