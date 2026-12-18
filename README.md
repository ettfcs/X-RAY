# X-RAY — Universal System Engineering Pipeline 5.4

Audit any software project end to end with a coding agent, then fix what it finds only with your approval: what the project costs to run and where a bill can run away, security, endpoints and other entry points, dead and ghost code, code quality and tests, documentation, agent instruction files, build and deploy. Web, mobile, game, desktop, backend, AI, blockchain or mixed monorepos.

You install it once and tell your coding agent to audit the project. The agent runs every stage itself, each in its own clean session. You answer its questions and approve twice: the plan, before anything in the code changes, and the result. A first look (QUICK) only reads and asks for no approval. Your decisions are recorded so no agent can grant itself permission.

Underneath, X-RAY is a set of stage prompts, JSON schemas and one small CLI, `xray`, which the agent runs for you. It is **not** an agent platform of its own (it runs inside the coding agent you already use) and not a guarantee of bug-free software or bounded cloud bills.

## Quick start in Claude Code

You need Claude Code 2.1.275 or later, Python 3.10+ and Git. This repository is a plugin and its own marketplace.

1. Install once. In a Claude Code session:

   ```
   /plugin install xray --marketplace ettfcs/X-RAY
   ```

   (From a terminal, Claude Code 2.1.292 or later: `claude plugin install xray --marketplace ettfcs/X-RAY`.)

2. Open Claude Code in the project you want audited and type `/xray:audit`, or say "audit this project".

What happens then:

- You are asked one thing, how deep to go. **QUICK** is the first look: one read-only pass over every audit area.
- The first run creates one private Python environment for the single dependency (`xray setup`); nothing is installed system-wide.
- Each stage runs in its own clean sub-agent. Stages before the fix stage only read your project. A fix is made only for a change you approved, inside the paths that change names.
- You are asked questions, as many as the audit needs, and asked to approve twice: the plan, before anything in the code changes, and the result. QUICK changes nothing and asks for no approval.
- Findings are written to `.xray/` inside the project and kept out of Git on your machine. `xray report` prints the one-page summary.
- X-RAY reads the project's files and your answers. It does not see your cloud account or your bills: a monthly amount is worked out from what the repository configures and is labelled an estimate unless a price was read.

**Updating.** `claude plugin update xray@x-ray`, or in a session `/plugin` → Marketplaces → `x-ray` → Update marketplace. Claude Code updates a third-party plugin by itself only when you turn auto-update on for its marketplace.

**From a private copy or fork.** The same command works when Git on your machine can already clone the repository without asking: an SSH key for GitHub, or `gh auth login` followed by `gh auth setup-git`. Claude Code never asks for a password during the install.

**A project that already contains `.xray/`.** A record can carry approvals and settings, so X-RAY does not use one this machine did not create. `xray trust-record --show` prints what the record says about itself, `xray trust-record` accepts it (a teammate's shared record, your own from another machine, an audit begun before this version), and moving the folder away starts clean. See `SECURITY.md`.

## Quick start in Codex, OpenCode, Pi or Antigravity

One install serves all four. You need Python 3.10+ and Git.

```sh
git clone https://github.com/ettfcs/X-RAY ~/tools/X-RAY
sh ~/tools/X-RAY/install.sh
```

`install.sh` links `xray` into `~/.local/bin`, installs the one dependency if it is missing, and writes a small skill named `xray` into the folders these agents read in your home directory. It lists each file it writes; `xray agents` repeats only that step and `xray agents --remove` undoes it. The skill holds no instructions of its own: it points at the same file the Claude Code plugin uses, so `git pull` in `~/tools/X-RAY` updates every agent at once.

Then open the agent in the project you want audited and say **"audit this project with X-RAY"**, or call the skill by name:

| Agent | Call it | Without the clone |
|---|---|---|
| Codex | `$xray` | `codex plugin marketplace add ettfcs/X-RAY`, then `codex plugin add xray@x-ray`. The skill is then `xray:audit`. |
| Pi | `/skill:xray` | `pi install git:github.com/ettfcs/X-RAY`. The skill is then `/skill:audit`. |
| OpenCode | `@xray` | |
| Antigravity | `/xray` | |

From there it is the same audit as in Claude Code, in one conversation: one question about how deep to go, then the agent runs every stage itself, each in its own clean session (a sub-agent; in Pi, which has none, a separate `pi -p` process). You type no command. You answer its questions and approve twice, the plan and the result; findings go to `.xray/`, and a fix is made only for a change you approved. What differs:

- **Nothing stops an edit while a stage runs.** The edit guard is part of the Claude Code plugin. In the other agents the check comes after each stage: `xray done` compares the project's files with what they were when the stage started and reports every change the stage was not allowed to make. Codex adds its sandbox when a session is started with the command `xray run` prints.
- **Antigravity asks before it reads files outside the project.** The stage prompts are in the X-RAY folder, so allow that folder when it asks.
- **No agent can approve for you.** `xray decide` refuses to run inside Codex, OpenCode and Pi, as it does inside Claude Code. You decide in the conversation, where the agent records your words as relayed (nothing verifies that you said them), or, after `xray channel terminal`, in your own terminal: that is two trips out of the conversation in a full audit, one for the plan and one for the result.

`docs/HARNESSES.md` says per agent what protects the project.

## Three profiles — start small

| Profile | For | Path | Sessions |
|---|---|---|---|
| **QUICK** | "What is this system and what matters most?" Read-only. Sweeps all twelve audit areas and records every finding it can support. | `01` | one |
| **LITE** | Small projects you want to change with approvals; two decision points (accept the plan, accept the result) | `00A → 01 → 04 → 05 → 06` | a few |
| **FULL** | Real users, money, personal data, several services; the same two decision points | `00A → 01 → 00B → 02 → 03 → 04 → 05 → 06 → RELEASE` | many |

Move up at any time with `xray profile LITE` / `xray profile FULL`; everything already recorded stays valid.

| Stage | Role | Main output | Writes source? |
|---|---|---|---|
| 00A | Product foundation | Existing docs indexed, mission, actors, invariants, cost appetite | No |
| 01 | System X-Ray | AS-IS atlas, components/edges/flows, cost-bearing inventory | No |
| 00B | Product truth deepening | Behaviour specs, ADRs, acceptance scenarios | No |
| 02 | Domain deep audit | Evidence-grade dossiers per investigation | No |
| 03 | Cross-system audit | Unified findings, root causes | No |
| 04 | Engineering blueprint | TO-BE architecture, work packages | No |
| 05 | Controlled implementation | Changes for owner-approved work packages only | Yes, approved scope |
| 06 | Acceptance & living atlas | AS-BUILT vs TO-BE, release readiness | No |

Four realities are never mixed: `AS_IS` (local source now), `TO_BE` (owner-approved), `AS_OBSERVED` (actually executed), `AS_BUILT` (after approved changes).

## Where the record lives

- **Inside the project** (default): `.xray/`. It stores no absolute paths and is excluded from the source fingerprint. On the machine that created it, it is kept out of the project's Git (one line in that clone's `.git/info/exclude`; no tracked file changes), so open security and cost findings are never committed or published by accident. It keeps a history of its own in a private Git directory inside the project's `.git`.
- **Share it when you choose**: `xray share` lets Git see `.xray/`, so you can commit it and continue on another machine, with your team, or in a cloud agent session that only sees the repository. Everyone who can read the repository can then read the findings; on a public repository that publishes them. `xray share --stop` hides it again. Before it lets Git see the record, `share` points at files in it that look like they hold a credential or this machine's home path (file and kind, never the value), and it refuses, changing nothing, while another ignore rule still hides the record. Whoever receives a shared record accepts it once with `xray trust-record`.
- **Next to the project**: `xray init --outside` creates `my-project.engineering/`, versioned in its own Git history; nothing is ever inside your repository. Make it your default with `xray config in_repo false`.

One project has one record: `init` refuses to create a second one beside an existing one and says how to continue.

## Running again

Ask for the audit again the same way (`/xray:audit`, or "audit this project with X-RAY"). The agent says where the audit stands and asks which you want:

- **Continue**: it picks up where the record stopped (`xray next`). Every audit has a run id and the project commit it started from; both are at the top of `xray report`.
- **Refresh, because the code changed**: `xray refresh` lists the changed paths and the findings and evidence that rest on them. When you accept the change as the new baseline (`xray snapshot-source`), those records stay **marked for a new look** until a session has collected evidence for them again: `xray next` says so first, the report lists them, and no fix session starts on a marked finding.
- **Start over**: `xray reset` (owner only) moves the whole record, approvals included, into `.xray/archive/<run id>/` and begins a new audit with the same settings. Nothing is deleted.

## Your decisions

Agents prepare decisions; they cannot make them. At each of the two decision points the agent shows you one sheet and asks what you accept and what you leave out. In the conversation it records your answer in your own words, labelled as relayed: nothing verifies that you said it. For a verified approval, run `xray channel terminal` once in your own terminal; from then on the agent stops at each decision point and you record the decision yourself:

```sh
xray decide           # one sheet: suggested answers, requirements, decisions, work packages, gates
xray decide --except REQ-004 --statement "Plan accepted, budget rule still open"
```

`xray approve` decides a single item (it lists what is waiting), for example `xray approve --kind wp --target WP-001 --statement "Approved brief v2"`. Run by you, either command needs an interactive terminal, refuses known coding-agent environments, makes you type the target IDs and appends a hash-chained record that pins exactly what was approved. With SSH signing configured, every approval is also signed with your key. `xray check` rejects any authority that is not bound to such a record. Details: `START_HERE.md`.

## What makes sessions cheaper and safer

- **`xray scan`** — a deterministic inventory (languages, manifests, routes and other entry points, function handlers, data-access rules, schedules, billable providers, environment variable names, infrastructure, instruction files for AI coding tools, textual leads for dead code and broken references) written before the first sessions, so the agent interprets instead of enumerating. Candidates, never evidence. It works by pattern, so its report opens with **what it could not see** on this repository (an unrecognised stack, a language with no entry point found, a client that talks straight to a hosted backend); the session reads those parts of the code itself.
- **Launch files** — each session gets its role, scope, a minimal reading list and its write boundary; IDs and hashes sit at the end.
- **Guardrails outside the model** — generated Claude Code permission settings, a Codex sandbox command, in the Claude Code plugin a hook that refuses a stage sub-agent's file edits outside what its session was launched for (a tripwire: it does not see shell commands), and, in every agent, a source guard at session end. A fix session is not started for a work package that names no paths. Repository content, web pages and earlier handoffs are treated as data, never instructions. See `docs/HARNESSES.md`.
- **Twelve audit areas, any stack** — every X-Ray sweeps usage cost and abuse, server and other fixed costs, security, endpoints and other entry points, optimisation, code quality and tests, dead code, ghost references, documentation, agent instruction files, reference files, and build, deploy and operations. `common/12_AUDIT_AREAS.md` says what to examine in each without naming a language or framework. Each area ends with a coverage record that says what was opened and what was not; `xray check` warns about areas left without one and `xray report` lists every open finding by area.
- **Financial safety** — every project is assessed for denial-of-wallet and runaway cost; release is refused while P0/P1 findings are open or required controls are unverified. Add more must-assess concerns per project with `required_concerns` in the policy.
- **`xray agents-md`** — exports the recorded map, accepted rules and open P0/P1 issues as context for your everyday agent sessions (`--write-repo` maintains a managed block in the repo's `AGENTS.md`).
- **`xray refresh`** — after the code changes, shows which findings and evidence rest on the changed paths so only that scope is redone; they stay marked until it has been.

## By hand, and every command

An audit needs no `xray` command typed by you: the agent runs them. To drive the stages yourself in any agent (`xray init`, then `xray next` → do what it says → `xray done`, and `xray report` for the summary), to start the one-session run by hand (`xray autopilot`), or to look up what a command does, see [docs/COMMANDS.md](docs/COMMANDS.md). `START_HERE.md` is the longer walk-through of the same loop.

## Layout

- `common/CORE_BRIEF.md` — the one contract every session reads; other `common/` files are reference.
- `phases/` stage prompts (`QUICK_XRAY.md` is the one-session prompt, `LITE_*.md` the short LITE ones), `orchestrator/`, `templates/`, `schemas/`, `tools/`, `tests/`, `examples/`.
- `.claude-plugin/`, `skills/`, `agents/`, `hooks/` — the Claude Code plugin: manifests, the audit skill, the stage sub-agent and the edit guard. They call the same `xray` command. Codex installs the same manifests as a plugin and Pi the same `skills/` as a package; `skills/audit/SKILL.md` is the one set of instructions every agent follows.
- `evals/` — four seeded repositories with known issues and decoys (two small single-area ones, two with twenty issues across all audit areas); `tools/score_eval.py` scores runs by outcome.
- `docs/` — harnesses, the by-hand loop and command reference, validation, release notes, consolidated prompts.

## Verify the package

```sh
python3 tests/run_parallel.py
python3 tools/verify_prompt_contract.py
python3 tools/build_release.py dist/x-ray-5.4.zip
```

## Licence and security

MIT, see `LICENSE`. How to report a vulnerability and what X-RAY does and does not protect against when the audited code is not yours: `SECURITY.md`.

## Limits and changes

What X-RAY does not do and where its checks stop: `KNOWN_LIMITS.md`. What changed: `CHANGELOG.md`.
