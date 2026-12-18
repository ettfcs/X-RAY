# Local-First Source Baseline & Drift Contract

## Source authority

**Primary AS-IS source is the CURRENT LOCAL PROJECT WORKTREE**, not GitHub, a remote branch or a previous commit. Remote hosting/GitHub may provide historic metadata only on explicit user request. The `--repo` path in project state must be an actual locally accessible directory. No tool in this framework calls a remote API or pushes project files.

A baseline records: `project_id`, `source_id` derived from canonical local path, local path, Git `branch` and `HEAD` if present, `mode`, **SHA-256 content fingerprint** of scoped working files, immutable manifest path, capture timestamp and scope exclusions. Git mode lists tracked files (including staged/unstaged modified content) and nonignored untracked files using `git ls-files --cached --others --exclude-standard`; fingerprints actual file bytes, not Git index blobs. A no-Git repo uses a filesystem scan of source files, excluding conventional generated/dependency directories. For symlinks, only the link target string is fingerprinted; paths outside the repo are not read. Neither mode copies source content into the sidecar. Sensitive paths (`.env`, keys, credentials) are intentionally excluded; their values must never enter reports. A source fingerprint is *not* proof that secret/config values match. Ignored files aren't included in Git mode: disclose this limitation if generated/ignored runtime input affects a conclusion.

## Drift and evidence

`check` compares the saved baseline against the current local filesystem. It reports added, removed and content-changed files even if HEAD is unchanged. Exit `3` means source drift; it must not be mistaken for a successful clean validation. `prepare` embeds the fingerprint and drift notice in launch prompts. Evidence must carry `source_fingerprint` and `source_paths` (when relevant). A changed file flags related evidence and investigations as **possibly stale**, never silently deletes historic evidence or declares it invalid with certainty. Unmapped changes must be considered during reconciliation.

The coordinator can deliberately run `snapshot-source --reason '...'` to establish a new baseline after inspecting drift. The old immutable manifest remains; a drift report is created under `baselines/drift/`. Evidence from an old fingerprint must be re-evaluated for relevant changed scope; rebaseline does **not** grant any phase PASS and cannot be used to make old tests current. In Phase5, record each WP's base and resulting local fingerprint, any Git commit when available, and changed paths; never assume every change has been committed.

## Non-Git projects

The tool creates a `FILESYSTEM_SNAPSHOT` manifest. It captures hashes, not a reproducible copy of source contents; a fully reproducible file archive/checkpoint requires explicit owner-approved backup outside this framework. Document filesystem-scan excludes and any external inputs. It is unsuitable as independent disaster recovery.

## Security and tool boundaries

The local fingerprint contains relative path names and content hashes: treat the sidecar as private project metadata. Excluded sensitive paths are counted, not enumerated. The user decides whether the sidecar is stored outside the repo or versioned later. Never fetch private repositories or transmit source to a remote service implicitly. Do not overwrite dirty working files. Read-only phases must not modify the source tree.

## V4: content identity vs source capture identity

`fingerprint` represents the selected local file-content tree; `capture_id` represents its capture context (`project_id`, `source_id`, local repo path, Git commit/branch if available, mode and fingerprint). Identical bytes at a new commit MUST produce a different capture record. Older records are immutable. `capture_id` depends on canonical source identity (project/source/local path, mode, Git branch/commit, fingerprint); `worktree_status` and captured timestamps are **observation-only metadata**, not fields that cause identity conflicts. When source content goes A→B→A and the index still stages B, the original A record is reused without rewriting it. Git submodules are recursed (including dirty working trees); an unavailable/uninitialized submodule blocks a complete scan instead of silently passing. Missing or inaccessible source directories are failures, never empty projects. Sensitive and Git-ignored content remain explicitly outside the source snapshot's evidence claim.

V3 sidecars must be migrated with `migrate-v3` after backup; this migrates state, ledger, policy and existing investigation manifest to the `4.0` data schema and keeps a byte-exact backup of each original. Source preflight (including submodules) runs before `init` creates persistent sidecar entries; a failed preflight is safe to retry. Snapshots are not silently overwritten. The pipeline does not prove ignored/sensitive source has not changed.
