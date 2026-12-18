# Changelog — Universal System Engineering Pipeline (X-RAY)

## Unreleased — ask by what is at stake, read a small project once

Not a release: package and engine stay 5.4, data schema stays 4.0 (two optional fields on an investigation in the manifest, `concerns` and `project_areas`; existing records validate unchanged).

- **What a source already says goes to the owner as one list.** The full interview turned every topic a document or the code answers into a question of its own. Those lines now go on one confirm list (`00-product-truth/confirm-list.json`), the ones that touch money, access or data first, and the owner answers the list in one reply. Each line carries that reply in one of four forms: `CONFIRMED`, `ADDED: …` (yes, and the owner said more), `CORRECTED: …` or `REJECTED: …`. Stages 00A and 00B cannot be recorded `COMPLETE` while a line has no reply, or one in none of the four forms. The foundations are still always confirmed with the owner.
- **Which questions exist.** Before a question is written, four tests run in order (`common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md` §D2): a source answers it (a line on the list); it follows from what the owner said (a derived statement, written down with an id and shown to the owner, no reply needed); the decision was already asked (one decision is one question, asked once for every feature it covers); the answer changes nothing in this audit (an assumption, written down). How a hole should be fixed is proposed in the stage 04 plan, not asked in the interview. There is still no limit by number, and what is asked is still never dropped.
- **Depth follows what is at stake.** Money, access and identity, personal data and what cannot be undone are asked in depth; every other area gets its one line and its assumptions. A round that adds no new decision ends the interview.
- **The owner reads every derived statement and can correct one after its stage has closed.** `xray done` says so when an interview session closes. `xray answer DS-012 "…"` records the correction in `owner-answers.md`, which the next session's launch file names; no further interview session is started for it.
- **A project that fits one session is read once.** `scan` reports the size of the source. At up to 80 source files and 6,000 lines the first `xray run 00A` says so, and stage 01 plans one sweep over every audit area plus one deep investigation for each high-stake group, instead of one investigation per area. Every area still gets its own coverage record, a file the scan cannot count switches the rule off, and the owner can keep the per-area plan.
- **The plan shows the assumptions.** Stage 04 lists the assumptions its work packages rest on for the owner to check, and names the alternative for each fix design it proposes.
- **Tests:** 284 in total (17 new in `tests/test_lighter_rules.py`).
- **Not changed:** QUICK and LITE, the two approvals, and what each stage records.

## Unreleased — other coding agents, two approvals, interviews that ask

Not a release: package and engine stay 5.4, data schema stays 4.0 (one optional field on open questions, `put_to_owner`; existing records validate unchanged).

- **Codex, OpenCode, Pi and Antigravity run the same one-conversation audit as Claude Code.** `xray agents` (run by `install.sh`) writes one small skill named `xray` into the folders those agents read in the home directory (`~/.agents/skills`, and `~/.gemini/config/skills` when Antigravity's folder exists). It holds no instructions of its own: it points at `skills/audit/SKILL.md`, the file the Claude Code plugin uses, so there is one source. `xray agents --show` lists it, `--remove` takes it out, and a skill of that name X-RAY did not write is left alone. Codex also installs this repository as a plugin and Pi as a package, from the manifests and folders already here.
- **The agent runs the commands; the owner does not.** The skill text is tool-neutral about how a stage gets its clean session: a sub-agent where the tool has them, a separate `pi -p` process in Pi, a new conversation otherwise. When an agent itself runs `xray run`, the output is written for it (give this one line to a fresh sub-session) instead of for a person at a terminal. `xray run --harness` also takes `opencode` and `pi`.
- **Owner commands recognise more agents.** `decide`, `approve`, `answer`, `channel` and the other owner-only commands refuse when `CODEX_THREAD_ID`, `OPENCODE`, `PI_CODING_AGENT` or `AI_AGENT` is set, as they already did for Claude Code. `xray answer` now needs an interactive terminal unless the answer is relayed on the chat channel. Leaving `xray decide` with an empty line or Ctrl+C records nothing and says so.
- **A full audit asks for approval twice, not eight times.** FULL used to stop for an approval after each stage. It now has the two decision points LITE has: the plan after stage 04, before anything in the code changes, and the result after stage 06. The gates in between are recorded together at those two points; a stage between them is settled when it reports `COMPLETE`. A gate the owner recorded as `CONDITIONAL` or `BLOCKED` holds the process, and a single gate can still be passed earlier by naming it. Unchanged: no gate is passed by an agent or by the tool, and stage 05 does not start without the owner's `04 → 05` gate and an individually approved work package with named paths.
- **Interviews ask until they know.** The full interview text said 5–10 questions, told the agent not to re-ask what a document already said, and let a stage close with questions nobody had put to the owner. Now: no limit on questions or rounds; the foundations (what the product is for and for whom, who may do what, scope, what must never happen, the cost ceiling) are confirmed with the owner even when a document states them; an open question is one the owner has seen, with `put_to_owner` on the record saying when and what they said; `stage --status COMPLETE` is refused for 00A and 00B while an open question lacks it; a stage session may not drop or merge questions to keep its reply short. The full text also says what to do when the owner is not in the session, as the short one already did.
- **`docs/HARNESSES.md` per agent.** How each one finds X-RAY, how a stage gets a clean session, what protects the project while a stage runs (only Claude Code has a live edit guard; everywhere `xray done` checks afterwards), how often the owner leaves the conversation in a full audit (never on the chat channel, twice on the terminal channel), and what was run against what was only read.
- **Tests:** 267 in total (34 new: 18 in `tests/test_other_agents.py`, 10 in `tests/test_interview_rules.py`, 6 for the two approvals in `tests/test_v54_usability.py`). The count in the entry below was written before the last review round, which brought it to 233.
- **Not done:** a whole audit in one conversation with a real model in any of the four agents; anything at all in Antigravity, whose support is written from its documentation; Windows. `put_to_owner` is the session's own word: nothing verifies that the owner was asked. With two approvals a stage that misread the product is next seen by the owner at the plan (`KNOWN_LIMITS.md` 7g to 7g3).

## Unreleased — before the repository is opened

Not a release: package and engine stay 5.4, data schema stays 4.0. A security review of X-RAY's own code (one critical, three high, four medium findings), the five late review suggestions on the previous entry, a licence, and a README a stranger can start from.

- **A record this machine did not create is not used.** A `.xray/` folder that arrives with a project (an archive, a clone of a repository that committed it, a copied folder) used to count as the owner's own record: its approvals, its policy, its approved work packages. Every command except `init`, `describe` and `trust-record` now refuses such a record (`RECORD_NOT_RECOGNISED`) and says what to do. `xray trust-record --show` prints what the record says about itself and agrees to nothing; `xray trust-record` accepts it (terminal confirmation, or `--relayed --statement` with the owner's words in a conversation). Known records are kept per user, outside every project (`~/.local/share/xray/known-records`, `XRAY_KNOWN_RECORDS`). **If you audited a project with an earlier version, run `xray trust-record` once in it after updating.** The same after moving a project folder or receiving a shared record.
- **Paths and names read from a record stay inside it.** Run ids, archive names, receipt and manifest paths are confined; `reset` archives a hostile run id under a safe name. X-RAY's own Git calls switch off the file-system monitor, hooks, the signing program and the pager.
- **Setup does not load code from the project.** `xray setup` and `install.sh` ran `python -m venv` and `python -m pip` from the current directory, where a project could supply modules of those names. Helper programs now run from the X-RAY folder. One version rule (`jsonschema>=4.21,<5`) is shared by `requirements.txt`, `setup`, `install.sh` and every entry point: an older library that merely imports is no longer called ready, and two private environments that both lack it no longer hand the command to each other for ever.
- **The plugin hook refuses more, and says it is a tripwire.** A stage sub-agent's file edits are refused for project source outside an approved package's paths, for the record files that carry authority (state, policy, approvals, launch receipts, source baselines) and for the project's `.git`. A package that is missing, not approved or names no paths opens nothing; a record that cannot be read refuses. It does not see shell commands (`KNOWN_LIMITS.md` 7f, 7a3).
- **A work package needs `allowed_paths` to be implemented.** `prepare` refuses a stage 05 launch without them and says how to add them; `check` warns while the package is still a proposal; the launch receipt records the boundary, and both the plugin hook and `xray done` check against that recorded boundary, not against what the package says by then: paths added to a package during its session open nothing, and a boundary that changes or disappears during a session is a violation even when no source changed. A session launched before this rule is still closed by `xray done`, with a warning that lists what it changed and what to do.
- **Marked for a new look, corrected.** Investigations whose scope changed are on the list (only those with something written), `next` names each one's own session, and that session clears it when it closes; a new X-Ray clears only what it dropped or reset. A finding leaves the list when it is closed or rests on evidence collected after the change; recording it again answers `STILL MARKED`. The time evidence is compared with moves to the latest change that touches a marked record. Of two sessions launched in the same second, `guard` closes the later one.
- **`xray share` checks before it says "visible".** When another ignore rule still hides the record, nothing changes, the rule is printed in Git's own form and the command fails; `--status` has a third answer for a record that X-RAY no longer hides but Git still ignores, also when part of the record is already committed (Git is asked without its index, because it calls a committed file "not ignored" while new files stay out). Before sharing, it names files in the record that look like they hold a credential or this machine's home path (file and kind, never the value), in earlier runs kept under `archive/` too.
- **`scan` is bounded and its report is one document.** Three patterns that took minutes or gigabytes on a prepared line run in one pass; lines over 2,000 characters are searched up to that point and pattern work stops after a time budget, both listed under what the scan could not see. File names and other project text in `scan.md`, launch files and command output are escaped.
- **Licence and security notes.** `LICENSE` (MIT), `SECURITY.md` (how to report, what is treated as untrusted, what is not protected). The README opens with a quick start for Claude Code: requirements, the one install command, what happens on the first run, updating, installing from a private copy, and what to do with a project that already contains `.xray/`.
- **Each fixed finding has a test** that failed before the fix.
- **Tests:** 226 in total (41 new: 26 in `tests/test_pre_public_hardening.py`, 11 in `tests/test_public_foundation.py`, eight of them written independently for the review suggestions, and 4 for the session-end guard).
- **Not done:** ledger text is still written unescaped into `REPORT.md`, `AGENTS.md` and the atlas; a stage session can still write the record through the shell (the hook only sees file tools) and can close a finding without the owner; an untrusted `.git` directory from an archive; dependency pinned by range, not by hash. All in `KNOWN_LIMITS.md`. The install was not tried from a second GitHub account or from the public repository; a whole audit in a signed-in plugin session, Codex and Windows remain untried.

## Unreleased — a foundation for other people's projects

Not a release: package and engine stay 5.4, data schema stays 4.0 (three optional state fields, `run`, `recheck` and `recheck_history`; existing sidecars validate unchanged). No licence file is added: that choice is the owner's.

- **Claude Code plugin from this repository.** `.claude-plugin/` (plugin and marketplace manifests), `skills/audit/` (the main session: asks how deep to go, then follows `orchestrator/AUTOPILOT.md`), `agents/xray-stage.md` (one clean sub-agent per stage, given only the launch line), `hooks/` (refuses a stage sub-agent's edits to project source as they are attempted; stage 05 gets only its approved paths). Install: `/plugin install xray --marketplace ettfcs/X-RAY`. The stage prompts, checks and record are the same ones; nothing in the audit is shortened.
- **`xray setup`.** Creates one private environment for the single dependency outside the framework and outside every project (`~/.local/share/xray/venv`, or `$XRAY_HOME`), so it survives plugin updates; every entry point finds it. `install.sh` keeps working.
- **The record lives inside the project by default.** `init` creates `.xray/`; `--outside` (or `xray config in_repo false`) keeps the old place next to the project. The in-project record is kept out of the project's Git on that machine through the clone's own exclude file, and keeps its own history in a private Git directory inside the project's `.git`. `xray share` lets the owner commit it, with a plain warning about who can then read the findings; `xray share --stop` hides it again.
- **One record per project.** `init` refuses to create a record where one exists, and refuses to create one at the other standard place (the old behaviour silently hid the existing record behind an empty one). Both messages say how to continue or start over.
- **`xray reset`.** Owner only (terminal confirmation, or the owner's quoted words on the chat channel). Moves the whole record, approvals included, to `archive/<run id>/` inside the record and begins a new audit with the same place, profile and channel. Nothing is deleted.
- **Run identity.** Every audit has a run id, its start time, the project commit it started from and the X-RAY version; the report shows them.
- **Marked for a new look.** `refresh` names the findings and evidence that rest on changed paths. `snapshot-source` no longer clears that: the records stay marked until a session collects their evidence again. `next`, `check` and `report` say so, the next X-Ray session is told to re-check them first, and a stage 05 session for a marked finding is refused. Fixes an existing miss: source references written as `path:lines`, the form the prompts ask for, were never matched.
- **First use.** `next` on a project without an audit says what to run. `AUTOPILOT.md` no longer asks where the record should live.
- **Tests:** 16 in `tests/test_public_foundation.py` (167 in total).
- **Not done:** a whole audit inside a signed-in plugin session, the hook observed firing, installation straight from GitHub, Codex, Windows; the one-conversation flow beyond stage 01; a licence, contribution and security notes; automatic test runs (the workflows removed on 2026-11-30 are not restored).

## Unreleased — every audit area, any stack

Not a release: package and engine stay 5.4, data schema stays 4.0 (additive enum values only; existing sidecars validate unchanged). Version and release are the owner's decision.

- **Twelve audit areas.** `FINANCIAL_SAFETY_AND_RESOURCE_ABUSE`, `COST_EFFICIENCY`, `SECURITY`, `API_SURFACE`, `PERFORMANCE`, `CODE_QUALITY`, `DEAD_CODE`, `GHOST_REFERENCE`, `DOCUMENTATION`, `AGENT_DIRECTIVES`, `REFERENCE_MATERIAL`, `DEVOPS`. Nine of the names are new values of the `concerns` enum (all but the financial one, `SECURITY` and `PERFORMANCE`). `common/12_AUDIT_AREAS.md` defines each area (what to examine, what counts, what refutes a suspicion) without naming a language or framework, and is on the reading list of QUICK, LITE stage 01, FULL stages 01 and 03, and of a stage 02 investigation whose concern is one of the areas.
- **Coverage per area.** Each area ends with a `CONCERN:<AREA>` coverage record that states what was opened and what was not. Once the sweep stage is COMPLETE (01 in QUICK and LITE, 03 in FULL), `check` warns `AUDIT AREAS NOT ASSESSED (n of 12)` and names the areas without one.
- **QUICK records every finding it can support.** The "about ten findings" limit is gone; the handoff headlines about ten and the ledger holds all of them. On small sample projects this brings QUICK level with a plain request to the same kind of agent, not ahead of it.
- **`report` by area.** One line per audit area (review status, open findings) and a section listing every open finding grouped by area.
- **`scan` beyond a few web frameworks.** Entry points declared by decorators and attributes with a controller prefix (NestJS, ASP.NET), router DSLs (chi, fiber, axum, actix, Rails, Phoenix, Symfony, Ktor, tRPC), GraphQL and gRPC definitions, file-routed frameworks, serverless and edge function handlers; data-access rules (SQL row-level policies, grants, `SECURITY DEFINER` functions, Firestore-style rules); crontab files and scheduler decorators; instruction files for AI coding tools; textual leads for unreferenced source files, paths named in documents or configuration that do not exist, and declared dependencies never imported. Each route says whether an access check was seen next to it.
- **`scan` says what it could not see.** The report opens with that list: no entry point matched, a language with source files and no entry point, unclassified file types, a client application calling a hosted backend directly, grants without a policy, dynamic loading. QUICK and stage 01 are told to read those parts of the code themselves; an empty table is never a clean result.
- **Two fixtures across all areas.** `evals/seeded-invoicing` (Express API with a worker) and `evals/seeded-randevu` (Flutter client, Supabase SQL and edge functions, a Python job, Terraform): twenty seeded issues and three decoys each. `build_release.py` keeps the hidden files that are part of a fixture.
- **Records corrected.** The 5.4 entry claimed a GitHub Actions workflow runs the suite (removed 2026-11-30) and gave a test total that later commits outdated. Both are corrected.
- **`scan` leads corrected after review of the above.** Five leads were dropped or misstated: a row-level policy and its always-true condition written on one line (or a function declared with `SECURITY DEFINER` on the same line) now list both kinds; a marker that removes a check (`@PermitAll`, `csrf_exempt`, `allowUnauthenticated` and the like) now shows as "check removed here" on plainly registered routes and on routes with stacked decorators or annotations (Express, Flask/FastAPI, Spring, Django style), not only on prefixed controllers; `pyproject.toml` and `Pipfile` get the unused-dependency lead from their exact package tables (Python 3.11+; on 3.10, or when the file does not parse, the scan says it could not compute the lead instead of guessing); `package:` imports in Dart are checked against every package the repository declares, whatever order the files are read in; SvelteKit and Next.js app-router routes are reported without their `(group)` directories, and app-router routes without the trailing file name `route`. The scan output for the four fixtures is byte-for-byte unchanged, so the measurements above stand.
- **Tests:** 22 in `tests/test_audit_areas.py`, six of them for the corrected leads (151 in total).
- **Not done:** the sweep is measured in QUICK only; LITE and FULL read the same text but were not run. Stages 05 and 06 have still never been run end to end. `scan` leads are textual. No dependency-vulnerability or secret scanner is bundled. X-RAY's own code complexity and the V2/V3 migration remnants are untouched.

## 5.4 — Everyday use

Package 5.4, engine 5.4, data schema 4.0 (additive optional fields; 5.3 sidecars work unchanged).

- **`xray` command.** `install.sh` links `bin/xray` onto PATH. The project is found from the current directory (`.xray/`, a sidecar, or a sibling `<repo>.engineering`), so `--workspace` is optional everywhere; `init` defaults to the current Git repository and its name. `python3 tools/pipeline.py …` keeps working.
- **`next`, `run`, `done`.** `next` states the next manual step (open session, drift, stage to run, investigations/work packages, decisions waiting). `run <stage>` scans, prepares the session, marks the stage in progress and prints the one line to give an agent — or starts Claude Code/Codex with the guardrails (`--harness`) and closes the session afterwards. `done` runs guard and check, logs the session and commits an external sidecar.
- **`approve` without arguments** lists pending owner decisions and asks which one is being decided; approver and signing key default from `xray config`. TTY and agent-environment refusal are unchanged.
- **`stage`** — validated stage-status and artifact updates; agents no longer hand-edit `state/project-state.json`. Gates stay owner-only.
- **In-repo sidecar** (`init --in-repo` → `.xray/`): no absolute paths, excluded from the source fingerprint, content-only drift, per-entry Claude Code deny rules. Works in cloud agent sessions and on any machine.
- **QUICK profile** — one read-only session with `phases/QUICK_XRAY.md` (context from documents, compact map, about ten evidenced findings, cost inventory, atlas). `profile QUICK|LITE|FULL` moves between profiles.
- **`scan`** — deterministic inventory (languages, manifests, routes, schedules, billable providers, env var names, infrastructure, tests) in `01-system-xray/scan/`; sessions start from it. Candidates, never evidence; never written to the ledger.
- **`report`**, **`agents-md`**, **`refresh`** — one-page owner report; export of the recorded map, accepted rules and open P0/P1 issues for everyday agent sessions (optional managed block in the repo's `AGENTS.md`); drift explained by the records that cite the changed paths, carried into the next launch file as REFRESH SCOPE.
- **Session log** — `guard`/`done` append stage, scope, wall-clock minutes and owner-supplied harness/model/tokens to `sessions/session-log.jsonl`.
- **Launch file** — role, scope, write boundary and reading list first; IDs and hashes last; role-specific end-of-session rule (no more coordinator/stage-operator contradiction); exact `approve` syntax.
- **Owner defaults** (`xray config`, `~/.config/xray/config.json`): owner, profile, harness, in_repo, sign_key, policy ceilings. The personal helper/review limits were removed from the prompts; the policy file decides.
- **`required_concerns`** policy field: additional concerns that need a `CONCERN:<NAME>` coverage record before a `06 → RELEASE` PASS.
- **Interview:** draft-first, then confirm (`common/04` §F2) — the agent proposes sourced answers and the owner corrects them.
- **Evaluation:** decoys in ground truth, false-positive and severity metrics in `score_eval.py`, second fixture `evals/seeded-fastapi`.
- **Housekeeping:** external sidecars are Git-versioned at `init`; consolidated prompts and release records moved to `docs/`; README/START_HERE/KNOWN_LIMITS/session template/worked example rewritten for the new flow; `status | head` no longer errors; Windows lock fallback (untested); a GitHub Actions workflow ran the suite (the workflows were removed again on 2026-11-30, so nothing runs the suite automatically now).
- **Session handoff:** `guard`/`done` warn when the handoff was not rewritten, lacks the completed/open/next sections, or no stage status was reported, and archive every handoff; launch files state where earlier stages and gates stand and name the handoff and owner answers to read; `answer` records the owner's answers to open questions between sessions; `describe` prints record shapes; work packages gain `blocked_by` and `decision_ids`.
- **Decisions and autopilot:** `decide` shows one sheet (suggested answers, requirements, decisions, work packages, due gates) and records what the owner accepts in one confirmation; LITE has two decision points and bundles the gates in between; `next` shows one step (`--all` for the rest); short LITE prompts (`LITE_00A`, `LITE_01`, `LITE_04`) with an open-ended live interview and plans of three to five packages; `autopilot` + `orchestrator/AUTOPILOT.md` let one main session run every stage in sub-sessions; opt-in `owner_channel: CHAT` records owner decisions relayed from the conversation as `RELAYED_CHAT`; help lists owner commands only.
- **Not done:** V2/V3 migration code and its fixtures are kept (removing them needs the owner to confirm no such sidecars exist); no approval path from agent or cloud sessions; full real-project pilot still `NOT_RUN`.
- **Tests:** 29 new (129 in total at the last 5.4 commit; this line said 28 and 128 before later commits of the same day added one more).

## 5.3 — Practice alignment (agent security, enforcement, checkable decisions, evals)

Driven by a benchmark against 2025–2026 published practice (OWASP agentic Top 10, Anthropic context-engineering and eval guidance, Claude Code/Codex permission models, MADR confirmation, Thoughtworks/Fowler on drift and harness engineering).

- **Untrusted content and instruction precedence** (`CORE_BRIEF.md` §10): repo, docs, web, tool output and handoffs are data; embedded instructions become `SECURITY` findings; target-repo `AGENTS.md` ranks below user rules, owner decisions and the framework; handoffs carry an author line.
- **One reading list:** the launch file is authoritative; orchestrator only for coordinators/stage operators; contradictory "always read" lists in the orchestrator and phase prompts removed.
- **Enforcement outside the model:** `prepare` writes Claude Code permission settings per session and a Codex sandbox command; new harness-neutral `guard` command compares source before/after a session (read-only stages: any change fails; stage 05: changes must stay in the approved `allowed_paths`). See `docs/HARNESSES.md`.
- **Checkable decisions:** ADR template gains Decision drivers and Confirmation; WPs gain `allowed_paths` (pinned by approval) and `confirmation_checks`; stage 06 runs them.
- **Two starting points** (unfamiliar system vs ongoing change on a known system) in `common/11`.
- **Evaluation kit:** `evals/seeded-saas` (six planted issues) and `tools/score_eval.py` (outcome-based recall, pass^k, unsupported verification claims).
- Not changed yet (waiting for pilot data): breadth of 01/00B deliverables, reliability/threat-model lenses, generated target-repo AGENTS.md.

## 5.2.1 — English instructions

- All stage prompts, common contracts, templates, session files and docs translated to English (meaning, structure, emphasis and canonical tokens preserved; section counts verified). Historical references stay in their original language.
- New test keeps instruction files English; tests and the prompt contract anchor updated to the English phrases.

## 5.2 — Owner authority, financial safety, lighter sessions

Package 5.2, engine 5.2, data schema 4.0 (additive optional fields; no migration).

- **Owner authority is enforced.** New `approve` command records gates, WP approvals, accepted REQ/ADR, time-boxed risk acceptance and APPROVED intent in a hash-chained `state/approvals.jsonl` (interactive terminal, coding-agent environments refused, optional SSH signatures verified against allowed signers). With `approval_enforcement: ENFORCED` (default for new projects) `check`/`prepare` reject unbound authority; WP approvals pin the brief SHA-256; policy downgrades after signed/enforced approvals are detected.
- **Financial Safety & Resource Abuse** is a mandatory cross-cutting concern (`common/10_…`): owner cost appetite (00A/00B), cheap inventory (01), deep tracing (02), blast radius (03), protection architecture (04), verified controls (05/06). Ledger gains `concerns`, `financial`, `control`, `cost_profile`, `GUARDS` and `CTL-` IDs; rules reject alert-only "caps", invented prices, unverified controls behind resolved findings.
- **Production readiness is mechanical.** `06 → RELEASE` PASS is refused with open P0/P1 findings (any concern), an unassessed financial concern or unverified required controls; CONDITIONAL must list blockers. Other gates are never blocked by these rules.
- **`add-record`** validated ledger upserts that cannot grant authority. **`render-atlas`** generates index.html + Mermaid (L0/L1/L2, L4 flows, financial overlay) from the ledger. **`adopt-v52`** adopts 5.2 in existing sidecars without rewriting history.
- **Writer lock** for all CLI writers (stale-lock recovery on the same host).
- **Context budget:** `common/CORE_BRIEF.md` replaces default reading of six common contracts; launch files list only stage-specific files. **LITE profile** (`01 → 04`) for small projects (`common/11_…`).
- **Coverage additions:** threat modelling, supply chain/SBOM/licences and privacy (KVKK/GDPR) lenses in Phase2/3; cost/abuse questions in the adaptive question bank.
- **Housekeeping:** code formatted (black) and linted (ruff); single version source in the release builder; release ZIP excludes VCS metadata; stale "V4/v5.0" headings removed; README/START_HERE rewritten; KNOWN_LIMITS consolidated.
- **Independent review hardening (before release):** authority in effect must be the *newest* owner decision for its target (reversed gates cannot be resurrected); approvals are bound to their project; approvals pin content (REQ/ADR/WP/finding digests, WP brief, product-document set for intent, CONDITIONAL blockers, risk expiry); SSH signer key fingerprint pinned on first use, weak trust root warned; signing can be enabled after earlier TTY approvals (authority in effect must then be signed); `adopt-v52 --enforce` binds only the latest gate per transition; `add-record` rejects only problems it introduces; WPs/REQs can be re-approved; flock-based writer lock (no stale-lock race), no directory creation for mistyped workspaces, past `--expires` refused, malformed approval records reported instead of crashing.
- **Tests:** 29 new tests (approvals, TTY/agent refusal, tamper, replay, reversal and downgrade detection, SSH signatures and key pinning, content pinning, add-record authority guard, release readiness, risk expiry, financial rules, atlas generation, LITE, adoption, writer lock, reading list, examples) — 90 in total.

## Earlier releases

## V5.1 — Targeted safety hotfix (no canonical stage-prompt rewrites)

- **Blocked false readiness:** `check`, `prepare`, `snapshot-source` and `freeze-intent` reject an unresolved `state/transactions/migrate-v3.json` transaction. Only migration's internal post-write validation uses an explicit, narrowly scoped bypass.
- **Conflict-aware rollback:** New v2 migration journals store byte-exact `before` and `after` target states; recovery preflights *all* files before modifying any. Post-crash user edits result in `MIGRATION_RECOVERY_CONFLICT`, not silent overwrite. Legacy v1 journals with ambiguous edits fail closed and require manual review.
- **Recovery evidence retained:** Previous migration backups are archived rather than discarded during successful rollback; a recovery-history record is written.
- **Three version labels:** distributed instruction package `5.1`, CLI engine `4.1.1`, machine data schema `4.0`. Initial state and immutable per-session launch receipts record which instruction release was used, including canonical prompt hashes; existing legacy state is supported without forced schema migration.
- **Targeted tests:** interruption after the last V4 file write and before journal removal, unfinished mixed-schema journal, safe recovery, post-crash policy/ledger/manifest conflicts, legacy journal ambiguity, session receipt and version traceability.
- **Unchanged:** 7 logical phases, user-led 00A→01→00B flow, all canonical stage prompts and Domain Deep Audit rubric. Real product pilot and browser atlas acceptance remain `NOT_RUN`.



## V5.0 (final prompt-quality candidate)

- Normative 25-section X-Ray instructions directly in Phase1; historical reference kept with explicit non-verbatim provenance caveat.
- Risk-adaptive Phase2 deep audit: DOMAIN/CROSS_CUTTING/END_TO_END mechanism/contract/branch evidence grid, additional technology overlays and scope-aware completion rules.
- Rewritten Master Orchestrator with explicit manual return paths and accepted-work reuse.
- Removed stale Git-clean/commit-first requirement from gate contract; local content fingerprint/capture remains authoritative.
- Strengthened INVESTIGATION_TASK and DOMAIN_DOSSIER templates; added Phase2 depth rubric and V1→V5 prompt-quality crosswalk.
- Added structural prompt quality validator and negative regression tests. No JSON schema bump: 4.0 remains.
- Framework automated tests, package/extracted ZIP checks and unchanged known limitations are documented separately; real project pilot/browser acceptance remain NOT_RUN.

# V4.1 — Real V3 migration and capture/initialization repairs (canonical JSON schema stays `4.0`)

- Migrates genuine V3 state, ledger, policy (preserving project-specific settings), existing investigation manifest and accepted snapshot references. Original versioned records are backed up; converted records are validated together before success.
- Repairs an incomplete early V4 migration with leftover V3 policy/manifest when a historical V3 backup is available. Interrupted new migration has a retryable rollback journal.
- Treats source `capture_id` identity separately from Git staging metadata: dirty A → staged B → working A no longer raises a false capture collision; existing capture records are immutable.
- Moves source/submodule scan before any sidecar files are created by `init`, so source preflight failure does not block the retry.
- Adds a real V3 CLI fixture and targeted regressions, makes the `tests/` directory importable for `unittest discover -s tests -t .`, and clarifies interview reuse of accepted decisions.
- Still NOT_RUN: authorized real project seven-stage pilot and real-browser atlas usability evaluation.

---

# V4.0 — Reviewed corrections

- Contextual `capture_id` separates source capture (commit/branch/local path) from content-only `fingerprint`.
- Missing source root, uninitialized submodule and dirty submodule detection now fail or mark drift explicitly.
- `snapshot-source` performs schema/identity/snapshot preflight before changing records.
- Locked intent snapshots reject extra symlinks; malformed JSON roots and metadata produce clean errors.
- Combined prompt verification checks the entire generated body, not only marker hashes.
- Interview approval reuse, one active writer, conditional independent review and Git-optional local-source implementation are clarified in the normative text.
- Work package template statuses match canonical JSON schema.
- Targeted V4 regression tests and V3→V4 migration procedure added; real project pilot remains NOT_RUN.

---

# Changelog

## v3.0 — Local-first, reproducible manual multi-session edition

- Preserved seven logical phases and explicit `00A→01→00B` order, no automatic next-stage start.
- Local working tree is primary source, including Git tracked staged/unstaged and eligible untracked file content SHA-256 fingerprint; non-Git filesystem snapshots supported; excludes sensitive paths and ignored files with disclosure.
- Unified structural `check`: schemas, state/ledger project/source/intent consistency, source manifest, exact approved file set, source drift and possibly affected evidence/INV, reference links, missing/cyclic dependencies, supersession and explicit stage transitions. Mandatory jsonschema dependency avoids silent weak fallback.
- `freeze-intent` preflight, staged snapshot, journal, atomic individual writes, immediate controlled-error rollback, crash recovery and same-version safe idempotent retry.
- Explicit `COORDINATOR`, `INVESTIGATOR`, `IMPLEMENTER`, `STAGE_OPERATOR` launch roles; no `NONE` paths; invalid role/scope flag combinations rejected.
- V3 ledger distinguishes `node.id` view from `entity_id` identity and `snapshot_id`; four distinct coverage dimensions.
- Shared data dictionary, location mapping, project policy, versioned owner interviews, source-first handoff, proportional verification and AI evaluation only when applicable.
- Static atlas path/XML validator, requirement to inspect actual browser UI where possible and preserve editable diagrams.
- V2 migration aid/backups (legacy intent requires owner reacceptance), expanded regressions, updated package manifest, known limits and independent audit instructions.

Do not infer a successful real-project Phase0→6 pilot.
