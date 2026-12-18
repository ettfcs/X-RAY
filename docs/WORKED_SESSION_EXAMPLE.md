# Worked example — one project, from first look to an approved change

This shows the operational flow, not product truth. Commands are run in the project directory; `xray` finds the project's record by itself.

## 1. First look (QUICK, one session)

```sh
cd ~/code/app-one
xray init --profile QUICK
xray run 01
```

`run` writes a mechanical inventory (`scan`), prepares the session and prints one line. Open a new agent session (Claude Code, Codex, Cursor, …) and give it that line. The agent reads the core brief and the QUICK prompt, maps the system, records a handful of evidence-backed findings and the cost inventory, renders the atlas and reports the stage status.

```sh
xray done        # source untouched? records valid? → session logged
xray report      # what the system is, top findings with file references, what was not covered
xray agents-md   # optional: context for your everyday agent sessions
```

Nothing was approved because nothing was changed.

## 2. Decide to change something (LITE)

```sh
xray profile LITE
xray next        # → xray run 00A
```

- **00A** (new session): the agent indexes existing documents and proposes answers with their source; you confirm or correct. `xray done`, then `xray approve` to accept the proposed requirements and pass the gate.
- **01** (new session): the X-Ray is extended where QUICK was shallow. `xray approve` for the `01 → 04` gate.
- **04** (new session): the agent opens with the top findings and root causes, then proposes work packages with allowed paths, acceptance criteria and rollback. You approve the ones you want: `xray approve`.
- **05** (one new session per work package): `xray run 05 --wp WP-001`. The generated guardrails allow edits only inside the package's paths; `xray done` fails if anything else changed.
- **06** (new session): acceptance evidence for the changed flows, AS-BUILT atlas. The `06 → RELEASE` gate is refused while P0/P1 findings are open or required controls are unverified.

Between any two steps, `xray next` says where you are. Each step may be a different model or harness: everything a session needs is in the files its launch file names.

## 3. Larger systems (FULL)

`xray profile FULL` adds 00B (behaviour specs per feature), 02 (one session per investigation: `xray run 02 --inv INV-AUTH`, merged by `xray run 02 --coordinator`) and 03 (cross-system audit). Investigators write only their own dossier directory; the coordinator merges into the ledger.

## 4. Several projects

Each project has its own record (`app-one/.xray/`, or `app-one.engineering/` with `--outside`). Your defaults (`xray config`) are shared; evidence, decisions and approvals never are.

## 5. A wrong expectation

Dropping the framework ZIP into a chat and saying "stage 3" is not enough: the framework, the project's record and the source repository must be within the model's reach, and the session must start from its launch file. A new agent does not remember the old chat; `xray run` makes the handoff explicit.
