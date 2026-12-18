# User-controlled sessions

Open a new chat with a separate model whenever you want. `xray run <stage>` produces the launch file with **real project paths filled in** and prints the one line to give the agent; `xray next` tells you which stage that is. See `SESSION_START_TEMPLATE.md`.

### Suggested manual launch order

- 00A: existing documents → main product intent → owner-accepted foundation.
- 01: AS-IS X-Ray → domain + flow maps → Phase2 investigation manifest.
- 00B: before the research, detailed decision questions to the owner **per feature/domain** → spec/ADR/contract baseline.
- 02: one or several new chats per `INV-ID`; dossier and evidence without writing to production code.
- 03: integrate the dossiers in a single model not merely as a long summary, but with a structured conflict+evidence graph.
- 04: target architecture and implementation package; no Phase5 without approval.
- 05: there can be a separate code session per approved work package.
- 06: acceptance and AS-BUILT atlas; release authority separately.

**Transition from one session to another:** `SESSION_HANDOFF.md` + stage-specific outputs + `project-state.json`; transferring the old chat text is not mandatory. `state/project-state.json` is the single state record (agents update it with the `stage` command, never by hand). The manual order is not a one-time straight line: on a new critical open decision you can return to 00B.
