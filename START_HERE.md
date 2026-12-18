# START HERE — running X-RAY 5.4 on one or several projects

## 0. Once per machine

1. In Claude Code, install the plugin (`/plugin install xray --marketplace ettfcs/X-RAY`) and ask it to audit your project; it runs `xray setup` for you. Otherwise keep this framework in one stable directory and run `./install.sh` (links `xray` onto your PATH and lets Codex, OpenCode, Pi and Antigravity find it as the skill `xray`; see the README). `jsonschema` ≥4.21 is mandatory: `xray setup` creates a private environment for it when it is missing, and `check` fails loudly without it. Never put project data in the framework directory.
2. Optional defaults, stored outside every project in `~/.config/xray/config.json`:

```sh
xray config owner "Your Name"      # used as the approver on your approvals
xray config profile QUICK          # default profile for new projects
xray config harness claude         # `xray run` starts this agent for you (claude | codex | opencode | pi | none)
xray config in_repo false          # keep each project's record next to its repo, not inside it as .xray/
```

## 1. Start a project

```sh
cd /projects/A
xray init                          # or: xray init --profile LITE | FULL, --outside
xray next
```

Pick the profile by what you want, not by project size: **QUICK** to understand a system in one read-only session, **LITE** to plan and make approved changes on a small project, **FULL** when real users, money or personal data are at stake. `xray profile <P>` moves between them; recorded work stays valid.

The record (the "sidecar") is `A/.xray/` inside the project, or `A.engineering/` next to it with `--outside`. Inside the project it is kept out of Git on your machine until you run `xray share`; it still keeps its own history. Each project has exactly one record: a second `xray init` is refused and tells you how to continue or start over. Evidence is never shared between projects.

## 2. The loop

```sh
xray next          # says exactly what to do
xray run 01        # prepares the session; prints one line to give the agent (or starts it with --harness)
#   … the agent works; you answer its questions …
xray done          # source guard + validation + session record; then shows the next step
```

- Open a **new** agent session for each `run`, in any harness with local file access to the framework, the sidecar and the repo. The launch file tells the agent exactly what to read and where it may write.
- A finished session is not a finished stage: the agent reports the stage status; `xray next` shows whether to continue, decide something, or move on.
- Stage 02 runs once per investigation (`xray run 02 --inv INV-…`) plus a coordinator (`xray run 02 --coordinator`); stage 05 once per approved work package (`xray run 05 --wp WP-…`). `xray next` names them.
- `xray report` is the page to read between sessions: it shows, per audit area, whether the area was reviewed and how many findings are open, then every open finding grouped by area. An area marked NOT ASSESSED was not looked at; it is not a clean result. `xray render-atlas` regenerates the navigable atlas from the ledger.

## 3. Record your decisions (owner only)

Agents prepare decisions; you record them. At a decision point:

```sh
xray decide --show     # the sheet: suggested answers, requirements, decisions, work packages, gates
xray decide            # accept it (asks for one line of reasoning and a typed confirmation)
xray decide --except REQ-004 UNK-002 --statement "Plan accepted; these two stay open"
```

LITE and FULL have two decision points: after the plan (stage 04), before anything in the code changes, and after acceptance (stage 06). The gates in between are recorded with them, so a finished stage moves on to the next one without asking you. To pass a single gate earlier, name it with `xray approve --kind gate …`; a gate you record as `CONDITIONAL` or `BLOCKED` holds the process until you decide it again.

`xray approve` decides one item at a time. It lists what is waiting (proposed requirements and decisions, work packages with a brief, the gate of a completed stage), asks which one you are deciding and for one line of reasoning, then makes you type the target IDs. The explicit forms are:

```sh
xray approve --kind gate --from 01 --to 04 --outcome PASS --statement "X-Ray accepted"
xray approve --kind requirement --target REQ-001 --target REQ-002 --statement "..."
xray approve --kind wp --target WP-001 --statement "Approved brief v2"
xray approve --kind risk --target FND-007 --expires 2027-03-31T00:00:00Z --statement "Accept until Q1"
xray approve --kind intent --target v1.0 --statement "Scope v1 approved"
xray freeze-intent --version v1.0 --owner-approval-ref APR-0001 --approval-state APPROVED
```

**Questions sessions leave for you.** Agents record what they could not decide as open questions. `xray answer` lists them; `xray answer UNK-003 "Hard cap, 200 USD a month in total"` records your answer in the ledger and in `00-product-truth/owner-answers.md`, which the next session reads. An answer is your statement, not an approval: the session turns it into a proposed requirement or decision, and you approve that. Answer in your own terminal between sessions; it is the fastest way to unblock a plan.

**Interviews.** Stages 00A and 00B are conversations: the agent asks as many questions as it needs and you answer in that session. Documents and code can be wrong; your answers are what counts. Expect to be asked about the basics too (what the product is for, who uses it, what is out of scope, what must never happen, what it may cost), even when your README already says so: the agent confirms them with you instead of assuming. What your documents and the code already say comes as one list to confirm in a single reply: say "all correct", or name the lines you add to, correct or reject. What follows from your own answers is written down instead of asked and shown to you ("say if one is wrong"); you can correct such a statement later too, with `xray answer DS-012 "…"`. An interview stage cannot be closed while a question it recorded has not been put to you or a line of the list has no reply from you.

**Autopilot.** `xray autopilot` prints one instruction for a main agent session that runs every stage in its own sub-session and comes back to you only for the interview and the decision sheets (`orchestrator/AUTOPILOT.md`). By default it asks you to run `xray decide` yourself. To let it record what you say in the conversation, create the project with `--owner-channel chat` or run `xray channel chat` in your own terminal; such records are labelled `RELAYED_CHAT`. Keep `terminal` (or SSH signing) for anything high-stakes.

QUICK needs no approvals: nothing is changed.

**SSH-signed approvals (recommended for FULL):** create `allowed_signers` with a line `you@example namespaces="usep-approval" ssh-ed25519 AAAA…`, set in `state/project-policy.json`
`"approval_signing": {"mode": "SSH", "allowed_signers_path": "/abs/allowed_signers", "principal": "you@example"}`, then `xray config sign_key ~/.ssh/id_ed25519` (or pass `--sign-key` each time). Keep the private key out of the agent's reach (passphrase or hardware-backed key).

**Working from a cloud agent session:** run `xray share`, commit `.xray/` with your branch, and run `xray approve` on any machine where you have a terminal and that checkout. There is no approval path from inside an agent session, by design. Remember that a committed record shows its findings to everyone who can read the repository.

## 4. Financial safety and other concerns

Every X-Ray (QUICK, LITE stage 01, FULL stages 01 to 03) sweeps twelve audit areas listed in `common/12_AUDIT_AREAS.md`: usage cost and abuse, server and other fixed costs, security, endpoints and other entry points, optimisation, code quality and tests, dead code, ghost references, documentation, agent instruction files, reference files, and build, deploy and operations. The areas are described without naming a language or framework. Where `xray scan` does not recognise part of a project it says so at the top of its report, and the session reads that part of the code itself.

In 00A you are asked who pays, your acceptable monthly ceiling, per-user budgets and what should happen when a budget runs out. The X-Ray inventories cost-bearing components; 04 proposes controls; 06 verifies them. Release is refused while P0/P1 risks are open unless you explicitly accept them for a limited time. To require an assessment of more concerns before release, add for example `"required_concerns": ["SECURITY", "PRIVACY"]` to `state/project-policy.json`.

## 5. When the code changes

- `xray check` exit `3` (and `xray next`) = your local source changed since the baseline.
- `xray refresh` lists the changed paths and the findings and evidence that rest on them.
- Nothing structural changed: `xray snapshot-source --reason "..."`. Otherwise `xray run 01` — the launch file carries the change list as its refresh scope — then snapshot.
- A snapshot accepts the new code as the baseline; it does not make old conclusions true again. Findings and evidence that rest on the changed paths stay marked for a new look: `xray next` and `xray check` say so, `xray report` lists them, the next X-Ray session is told to re-check them first, and a fix session for a marked finding is refused. A record is cleared when a session collects its evidence again.
- To throw the audit away and begin again: `xray reset`, in your own terminal. The old record, approvals included, moves to `archive/<run id>/` inside the record; nothing is deleted.
- To catch drift automatically, run `xray check` in the project's CI or a pre-push hook and treat exit `3` as "refresh the record".
- `xray agents-md --write-repo` keeps a generated system map in the repo's `AGENTS.md` for everyday agent sessions; it is a source change, so snapshot afterwards.

## 6. Existing sidecars

5.3 sidecars work unchanged with 5.4. 5.1/V4: `xray adopt-v52` (see `docs/MIGRATION_TO_V5_2.md`). V3: back up, then `xray migrate-v3` first.

## What to give another model

The framework directory, that project's sidecar and the local repo, plus the one line `xray run` prints. A model without file access cannot resume from a pasted summary.
