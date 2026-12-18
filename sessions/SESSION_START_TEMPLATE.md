# Starting a session

Do not fill in a template by hand. In the project directory run:

```sh
xray run <stage>            # 00A | 01 | 00B | 02 | 03 | 04 | 05 | 06
xray run 02 --inv INV-…     # one investigation
xray run 05 --wp WP-…       # one approved work package
```

It writes `launch/START_<stage>….md` in the project's sidecar and prints the single line to give a **new** agent session:

> Read `<sidecar>/launch/START_<stage>.md` and follow it exactly.

The launch file is the session's whole contract: role, scope, the exact reading list (`common/CORE_BRIEF.md`, the stage prompt and stage-specific files only), the write boundary, harness guardrails and the session identity (project, source fingerprint, intent version). A new session has no memory of earlier chats; everything it needs is in the files the launch file names.

When the agent has finished, run `xray done`.

If you cannot use the CLI at all, the minimum to tell an agent is: the absolute paths of the framework, the repository and the sidecar; the stage; that it must read `common/CORE_BRIEF.md` and the stage prompt in `phases/` first; that it may write only in the sidecar (and, in stage 05, the approved work-package scope); and that it must not start another stage or record owner authority.
