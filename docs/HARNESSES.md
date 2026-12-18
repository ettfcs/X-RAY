# Harness support

X-RAY works with any coding agent that can read local files. Claude Code, Codex, OpenCode, Pi and Antigravity find it by themselves and run a whole audit as one conversation; Cursor, Gemini CLI, Aider, Windsurf or a custom harness run it by hand, one stage per session. Prompts state the rules; the harness and a deterministic check enforce them. Since 5.3 every `prepare` writes `launch/harness/<launch>.claude-settings.json` and adds a **HARNESS GUARDRAILS** section to the launch file.

By hand, the short path is `xray run <stage> --harness claude|codex|opencode|pi`: it prepares the session, starts the agent and runs `xray done` (guard, check, session record) when the agent exits. `claude` and `codex` start with the guardrails below; `opencode` and `pi` have none while the session runs. Without `--harness` it prints the same commands for you to run.

## Layers

| Layer | Works with | What it does |
|---|---|---|
| Launch file rules + `CORE_BRIEF.md` | every harness | states scope, precedence and untrusted-content rules |
| Generated harness settings | harnesses with a documented permission model | blocks source edits during read-only stages; scopes edits to the WP in stage 05 |
| Plugin edit guard (`hooks/source_guard.py`) | Claude Code with the X-RAY plugin | refuses a stage sub-agent's file edits to project source as they are attempted; in stage 05 allows only the approved package's paths |
| The `xray` skill (`xray agents`) | Codex, OpenCode, Pi, Antigravity | lets the agent find X-RAY and run the audit as one conversation; it points at `skills/audit/SKILL.md` and enforces nothing |
| `pipeline.py guard` | every harness | after the session, compares the local source with the capture taken at launch; exit 4 on a violation |
| `pipeline.py check` / approvals | every harness | rejects unbound authority, drift and invalid records |

## Claude Code

`claude --settings <sidecar>/launch/harness/START_<stage>….claude-settings.json`

- Read-only stages (00A–04, 06, coordinators, investigators): `permissions.deny` contains `Edit(//<repo>/**)`. In Claude Code a leading `//` anchors a rule at the filesystem root; `Edit` rules apply to the built-in file-editing tools and to shell file commands Claude Code recognises (redirects, `tee`, `sed` …). Arbitrary shell programs are not covered by permission rules — enable Claude Code sandboxing for full shell coverage, and rely on `guard`.
- Stage 05 implementer: `permissions.allow` lists `Edit` rules for the WP's `allowed_paths` and its `05-implementation/<WP>` folder; other edits still prompt.

- In-repo sidecar (`.xray/`): because deny rules outrank allow rules, the generated settings deny each existing top-level entry of the repository except `.xray/` instead of the repository as a whole. A top-level path created during the session is covered by `guard` only.

Source: Claude Code "Configure permissions" documentation (code.claude.com/docs/en/permissions), checked 2026-11-09.

## Claude Code plugin

Installed with `/plugin install xray --marketplace ettfcs/X-RAY`, X-RAY runs as one conversation: the `audit` skill is the main session of `orchestrator/AUTOPILOT.md`, and each stage runs in a fresh `xray-stage` sub-agent that receives only the launch line. Sub-agents do not get the generated settings file, so the plugin adds a `PreToolUse` hook on the file-editing tools:

- It acts only inside an `xray-stage` sub-agent. The main session, other agents and other projects are never touched.
- Writes inside the record (`.xray/` or the sidecar) and outside the project are allowed, except the record files that carry authority (`state/project-state.json`, `state/project-policy.json`, `state/approvals.jsonl`, launch receipts, source captures): those change only through `xray` commands.
- Any write to project source is refused with the reason, unless the latest launch is a stage 05 implementer for a package that is in the record, approved, and names `allowed_paths`; then exactly the paths recorded in the launch receipt are open. If the package names other paths by then, nothing is open until a new session is launched. The project's `.git` directory is never open.
- It is a tripwire, not a sandbox: it covers the editing tools, not shell commands, and it reads the same record a session can reach through the shell. An event it cannot read is allowed (the hook must not break unrelated work); once the call is known to be a stage agent editing an audited project, a record it cannot read refuses the edit. `xray done` remains the check that decides.

Checked on Claude Code 2.1.346 on 2026-12-13: the plugin validates, installs from a local path and installs straight from this repository on GitHub with the one command above, and a session lists the skill, the sub-agent and the command. The hook's decisions are covered by unit tests with the documented input; the hook has not been observed firing inside a signed-in session.

## One conversation in any agent

The same instructions drive every agent: `skills/audit/SKILL.md`, which follows `orchestrator/AUTOPILOT.md`. The Claude Code plugin ships that file as its skill. For the other agents `xray agents` (run by `install.sh`) writes a small skill named `xray` that only points at it, so there is one source and `git pull` updates every agent at once:

| Folder | Read by |
|---|---|
| `~/.agents/skills/xray/SKILL.md` | Codex, OpenCode, Pi |
| `~/.gemini/config/skills/xray/SKILL.md` (written only when `~/.gemini` exists) | Antigravity |

`xray agents --show` lists what is there, `xray agents --remove` takes it out; a skill of the same name that X-RAY did not write is left alone.

What the user does is the same everywhere: open the agent in the project, say "audit this project with X-RAY", answer the interview, approve the plan, approve the result. What the agent does:

1. Runs `xray next`, `xray run <stage> --harness none` and `xray done` itself. The user types no command.
2. Gives the one line `xray run` prints to a **fresh sub-session** per stage, so every stage starts with a clean context: a sub-agent where the tool has them (Claude Code, Codex, OpenCode, Antigravity), a separate `pi -p "<line>"` process in Pi, and, where neither is possible, a new conversation the owner opens.
3. Brings the interview questions to the owner in the conversation, all of them.
4. Stops at the decision points. LITE and FULL have two: the plan (after stage 04, before anything in the code changes) and the result (after stage 06). QUICK has none.

**How often the owner leaves the conversation in one full audit**

| Owner channel | Leaves the conversation | How approvals are recorded |
|---|---|---|
| `chat` (what the skill sets up) | never | the agent records the owner's quoted words with `--relayed`; labelled `RELAYED_CHAT`; nothing verifies the owner said them (`KNOWN_LIMITS.md` 7a) |
| `terminal` (`xray channel terminal`, the default by hand) | twice: once for the plan, once for the result | the owner runs `xray decide` in their own terminal; the command refuses to run inside an agent |

This is the same in all five agents. There is no third way that is both inside the conversation and out of the agent's reach: whatever the conversation can record, the agent in it can record too. SSH-signed approvals (`START_HERE.md`) are the strongest form and need the terminal.

## What protects the project in each agent

| | Claude Code plugin | Claude Code by hand | Codex | OpenCode | Pi | Antigravity |
|---|---|---|---|---|---|---|
| An edit outside the stage's permission is refused **while the stage runs** | yes, for the file-editing tools (plugin hook; a tripwire, not a sandbox) | yes, generated permission rules | only by hand, when the session is started with the sandbox command `xray run` prints | no | no | no |
| Such an edit is reported **after the stage** (`xray done`) | yes | yes | yes | yes | yes | yes |
| Stage 05 starts only for an owner-approved work package with named paths | yes | yes | yes | yes | yes | yes |
| `decide`, `approve`, `answer`, `channel` refuse to run inside the agent | yes | yes | yes | yes | yes | only by the no-terminal rule |

- The live edit guard exists only in Claude Code. In the other agents nothing from X-RAY stops an edit as it happens; the tool's own read-only, plan, permission or sandbox mode is the way to get that, and X-RAY does not configure it.
- The check after the stage is the same code everywhere: it compares the project's files with the capture taken when the stage was launched and fails on any change the stage was not allowed to make.
- Owner commands are refused two ways: the environment variables an agent sets for the commands it runs (`CLAUDECODE`, `CODEX_SANDBOX`, `CODEX_THREAD_ID`, `OPENCODE`, `PI_CODING_AGENT`, `AI_AGENT` and others in `tools/governance.py`), and the rule that they need an interactive terminal. No variable is known for Antigravity, so there only the second applies.
- A session that ignores its instructions can still write the record through the shell in every agent (`KNOWN_LIMITS.md` 7a3).

## Codex

- **Finding X-RAY.** The `xray` skill above (call it with `$xray`), or as a Codex plugin from this repository: `codex plugin marketplace add ettfcs/X-RAY`, then `codex plugin add xray@x-ray`; the skill is then `xray:audit`. Codex reads the same `.claude-plugin/` manifests the Claude Code plugin uses; no separate manifest exists.
- **Stages.** A Codex sub-agent per stage in the one-conversation route.
- **By hand, read-only stages:** `cd <sidecar> && codex --sandbox workspace-write --ask-for-approval on-request`: the sidecar is the writable workspace, the project repository outside it is not writable.
- **By hand, stage 05:** `cd <repo> && codex --sandbox workspace-write --ask-for-approval on-request`, with `<sidecar>/05-implementation/<WP>` added to `sandbox_workspace_write.writable_roots` in the Codex config.
- **The plugin's edit guard does nothing in Codex.** It acts only for Claude Code's `xray-stage` sub-agent type.

Source for the sandbox: Codex sandboxing documentation (learn.chatgpt.com/docs/sandboxing), checked 2026-11-09. Not verified there: whether reads outside the workspace are allowed in every Codex version, and CLI flags other than `--sandbox` and `--ask-for-approval`. Check your version's docs.

## OpenCode

- **Finding X-RAY.** The `xray` skill above; mention it as `@xray` or just ask for an X-RAY audit.
- **Stages.** An OpenCode sub-agent per stage.
- **While a stage runs.** Nothing from X-RAY. OpenCode's own permission settings can deny edits and shell commands; X-RAY writes none.
- OpenCode sets `OPENCODE=1` for the commands it runs, which is how owner commands recognise it.

## Pi

- **Finding X-RAY.** The `xray` skill above (`/skill:xray`), or `pi install git:github.com/ettfcs/X-RAY`, which reads this repository's `skills/` folder; the skill is then `/skill:audit`.
- **Stages.** Pi has no sub-agents. The main session starts each stage as a separate process from its shell, `pi -p "<the line>"`, and reads its printed reply as the stage's report. That process has an empty context, which is what a stage needs.
- **While a stage runs.** Nothing: Pi has no sandbox and no approval prompts of its own.
- Pi sets `PI_CODING_AGENT=true` and `AI_AGENT=pi`, which is how owner commands recognise it.

## Antigravity

- **Finding X-RAY.** The `xray` skill in `~/.gemini/config/skills/xray/` (call it with `/xray`). `xray agents` writes it only when `~/.gemini` exists, so install Antigravity first or run `xray agents` again afterwards.
- **Stages.** An Antigravity sub-agent per stage.
- **Reading outside the project.** By default Antigravity asks before it reads files outside the workspace. The stage prompts live in the X-RAY folder, so allow that folder when it asks.
- **Everything in this section is taken from Antigravity's documentation. None of it was run.**

## Other harnesses

Cursor, Gemini CLI, Aider, Windsurf or a custom harness: use the tool's read-only, plan or sandbox mode when it has one, give it access to the framework, the record and the repository, give each stage's printed line to a new session, and run `xray done` (or `guard`) at the end of every session.

## What was run and what was only read

Everything below was done on Linux, on 2026-12-13, 2026-12-14 and 2026-12-18, without a signed-in model in any of the four tools. So the parts that need a model answering (the skill being picked up from a plain sentence, a sub-agent carrying out a stage, the interview in the conversation) were **not run here in any of them**.

| Agent | Version | Run | Only read from its documentation |
|---|---|---|---|
| Codex | CLI 0.177.4 | `install.sh` and `xray agents`; `codex plugin marketplace add` and `codex plugin add xray@x-ray` from this repository; the skill appears in the prompt Codex builds for the model; Codex sets `CODEX_THREAD_ID` for the commands it runs (that owner commands refuse when it is set is covered by a unit test, not by a Codex session) | sub-agents; whether Codex loads the plugin's hook file |
| OpenCode | 1.19.6 and 2.5.1 | install; the skill is found in `~/.agents/skills`; `OPENCODE=1` is set | sub-agents; `@xray`; permission settings |
| Pi | 1.10.0 | install; the skill is found in `~/.agents/skills`; `pi install git:github.com/ettfcs/X-RAY`; `PI_CODING_AGENT` and `AI_AGENT` are set | `pi -p` as a stage session |
| Antigravity | not installed | the file `xray agents` writes for it, in a scratch home folder | everything else |

The one-conversation route has not been run with a real model in Codex, OpenCode, Pi or Antigravity.

## guard

`python3 tools/pipeline.py guard --workspace <sidecar> [--receipt <launch receipt>]` (default: the latest receipt)

- Non-implementer sessions: any added, changed or deleted source path → `VIOLATION`, exit 4. If the changes were your own concurrent edits, review them and rebaseline with `snapshot-source`.
- Stage 05 implementer: paths outside the WP's `allowed_paths` → `VIOLATION`. A WP without `allowed_paths` is not launched at all (`prepare` refuses it and says how to add them; `check` warns while the package is still a proposal). The launch receipt records the boundary, and changes are checked against that record, not against what the package says when the session is closed. If the package names other paths by then, or none, that is a `VIOLATION`, also when no source changed. A session launched by a version from before this rule has no boundary in its receipt: it is closed with a `WARNING` that lists every path it changed and tells the owner to review them and to add paths before the next session, so an audit that was under way is not failed for a rule that did not exist when it started.
- Sensitive and Git-ignored paths, and the in-repo sidecar `.xray/`, are outside the fingerprint and therefore outside `guard`.
- `guard` (and `xray done`, which wraps it) appends the session to `sessions/session-log.jsonl`: stage, scope, wall-clock minutes between launch and close, and whatever you pass as `--harness`, `--model`, `--tokens`, `--note`. `xray report` totals them. Token counts are never guessed; they are recorded only when you supply them.
