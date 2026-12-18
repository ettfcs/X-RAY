# X-RAY by hand: the loop and every command

An audit needs none of this typed by you. In the one-conversation route (the quick starts in the [README](../README.md)) the agent runs these commands itself. This page is for driving the stages yourself in any agent, and for looking up what a command does. `START_HERE.md` walks through the same loop in more detail.

## By hand, in any agent

Install as in the README. You need Python 3.10+ and Git:

```sh
git clone https://github.com/ettfcs/X-RAY ~/tools/X-RAY
sh ~/tools/X-RAY/install.sh
```

`xray config owner "Your Name"` records your name on your approvals (optional). Updating is `git pull` in that directory. Every route runs the same stage prompts, the same checks and the same record; the plugin and the skill only remove the setup steps.

### Use it on any project

```sh
cd ~/code/my-project
xray init --profile QUICK         # once per project
xray next                         # always tells you the next step
xray run 01                       # prepares one session and prints the single line to give your agent
xray done                         # when the agent finishes: source guard, validation, session record
xray report                       # one page: findings, decisions waiting for you, next step
```

That is the whole loop: **`xray next` → do what it says → `xray done`**. You never type a workspace path; `xray` finds the project from the current directory.

### Or let one session run everything

```sh
xray init --profile LITE --owner-channel chat
xray autopilot                    # prints one instruction for a main agent session
```

Give that instruction to one main agent session (one that can start sub-sessions). It runs every stage in a fresh sub-session, keeps track of the process, brings you the interview questions — as many as it takes — and stops at the two decision points (the plan and the result) with one sheet for you to accept or amend. With `--owner-channel chat` it records what you say in the conversation (labelled `RELAYED_CHAT`, weaker than a terminal approval); without it, it asks you to run `xray decide` in your own terminal. See `orchestrator/AUTOPILOT.md`.

`xray run 01 --harness claude` (or `codex`, `opencode`, `pi`) starts the agent for you and closes the session when it exits; `claude` and `codex` start with the session's guardrails, the other two have none while the session runs. Set it once with `xray config harness claude`.

## Commands

| Command | Purpose |
|---|---|
| `xray setup` | Check, and create if missing, the private environment for the one dependency |
| `xray agents` | Write the small `xray` skill that lets Codex, OpenCode, Pi and Antigravity find X-RAY (`--show`, `--remove`) |
| `xray init` | Create the project record (`--profile`, `--outside`, `--shared`; defaults: current repo, its name, `.xray/` inside it) |
| `xray next` | What to do now |
| `xray run <stage>` | Prepare one session (`--inv INV-…`, `--wp WP-…`, `--coordinator`, `--harness`) |
| `xray done` | Close a session: guard, check, session log, sidecar commit, next step |
| `xray decide` | One decision sheet; records everything you accept in one step (`--show`, `--except`) |
| `xray approve` | A single owner decision (interactive, optional SSH signature) |
| `xray autopilot` | One instruction for a main agent session that runs the whole process |
| `xray reset` | Owner only: archive the whole record and begin a new audit; nothing is deleted |
| `xray share` | Let Git see the in-project record so you can commit it (`--stop` hides it again, `--status`) |
| `xray trust-record` | Owner only: accept a record this machine did not create (`--show` only prints what it holds) |
| `xray move --in-repo` | Turn an external record into a portable `.xray/` inside the repo (to continue on another machine) |
| `xray channel` | Show or change who may record your decisions (`terminal`, `chat`) |
| `xray answer` | List the open questions sessions left for you, or answer one (`xray answer UNK-003 "…"`); correct a statement a session derived from your answers (`xray answer DS-012 "…"`) |
| `xray report` | One-page owner report (also written to `REPORT.md`) |
| `xray status` / `xray check` | Stage table / mechanical validation (exit 3 = source drift) |
| `xray scan` | Mechanical inventory of the repository |
| `xray agents-md` | Export recorded context for everyday agent sessions |
| `xray refresh` | Explain source drift and which findings and evidence it affects |
| `xray profile` | Show or change the profile |
| `xray config` | Owner defaults for every project (owner, profile, harness, in_repo, sign_key) |
| `xray stage` | Validated stage-status update (used by agents; never the gate) |
| `xray describe` | Record fields and allowed values of a ledger collection (used by agents) |
| `xray add-record` | Validated ledger upsert (used by agents; cannot grant authority) |
| `xray render-atlas` | Generate the atlas (HTML + Mermaid + financial overlay) from the ledger |
| `xray snapshot-source` | Deliberate rebaseline after reviewing drift |
| `xray freeze-intent` / `recover-freeze` | Freeze an approved product-document set |
| `xray prepare`, `guard`, `adopt-v52`, `migrate-v2`, `migrate-v3` | Lower-level and legacy commands |

Every command also works as `python3 tools/pipeline.py <command> --workspace <sidecar>`; that is the form launch files give to agents.
