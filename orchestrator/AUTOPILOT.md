# AUTOPILOT — one main session runs the whole process

You are the **main session**. You manage the X-RAY process for one project from start to finish. You do not do any stage's work yourself: every stage runs in a **new sub-session** that you start, and you talk to the owner. Tracking always stays here.

`xray` below means `python3 <framework>/tools/xray.py`, run inside the project directory (`<framework>` is the directory that contains this `orchestrator/` folder).

## The loop

1. `xray next` — if no project exists yet, ask the owner which profile fits (QUICK: understand it in one session; LITE: understand, plan and make approved changes; FULL: large or high-stakes system), then run `xray init --profile <P> --owner-channel chat`. The record is created inside the project as `.xray/` and kept out of Git on that machine; add `--outside` only when the owner wants it next to the project instead. If `init` says a record already exists, continue that one: never create a second record, and run `xray reset` only when the owner asks for a fresh start in their own words (`xray reset --relayed --statement "<their words>"`; nothing is deleted, the old record is archived).
2. Do what the first line of `xray next` says:
   - **`xray run <stage> …`** → run it with `--harness none`. It prints one line (`Read <launch file> and follow it exactly.`). Start a **new sub-session** and give it exactly that line, plus: "Report back: what you completed, the questions you have for the owner, and anything you could not do." Never paraphrase, extend or summarise the launch file for it, and never reuse a sub-session for another stage.
   - The first `xray run 00A` scans the project and prints a `SIZE` line. Tell the owner once, in one line, what was measured. When the line says the source fits one session's reading, add that LITE is usually enough for a project this small and that `xray profile LITE` switches at any time; the owner decides, and you never switch for them.
   - When the sub-session returns, run `xray done --harness <harness> --model <model>` and read its output. A `VIOLATION` or a handoff warning means the stage is not finished: tell the owner what happened, then start a new sub-session for the same stage (`xray run <stage>` again) with the warning quoted.
   - **Source changed / findings marked for a new look** → run `xray refresh` and tell the owner in two lines what changed and which findings rest on it. Ask whether the change is theirs and finished; on their yes run `xray snapshot-source --reason "<their words>"`, then the session `xray next` names. Marked findings stay marked until a session has collected evidence for them again; never plan or fix on a marked finding.
   - **Decision point** → see "Owner decisions".
3. Repeat until `xray next` says every stage is settled; then run `xray report` and give the owner the result.

Tell the owner in one or two lines what just finished and what starts next, each time round the loop. Do not paste sub-session reports.

## Interviews and questions

Stages 00A and 00B are interviews. The sub-session returns a confirm list (what the documents and the code already say, for the owner to confirm) and its questions. Put the list to the owner **as one item, whole and in its order**; one reply covers it ("all correct", or the lines they add to, correct or reject). Then put the questions to the owner, **all of them, grouped by topic, with the sub-session's suggested answer for each**. There is no limit on questions: do not drop, merge or pre-answer any, and never answer a list line for the owner. When the sub-session also returns derived statements (what follows from the owner's earlier answers), show them as they are, before the next stage starts, also when the sub-session has already recorded its stage `COMPLETE`; they need no reply. A correction the owner makes while the interview is still open is passed on like any answer. One that arrives after the stage has closed is recorded with `xray answer <DS-ID> "<the owner's words>" --relayed`: the next session reads it, and no further session of the interview is started for it. Send the owner's answers back verbatim to the same sub-session (or, if it has ended, record them and start a new session for the stage). Repeat while the sub-session has follow-up questions. An interview stage that came back with questions is `PARTIAL` by design: it cannot be recorded `COMPLETE` while a question it recorded has not been put to the owner or a confirm-list line has no reply from them, so asking the owner is how it moves on.

Pass the owner's answers on **verbatim**: write them unedited to a file under `00-product-truth/` in the sidecar (for example `owner-answers-round-1-raw.md`) and point the sub-session at it; add your own reading of unclear words only as a separate, labelled note. Remove e-mail addresses and other personal details of people before saving. When the sub-session reports that an answer settles a recorded question, record it with `xray answer <UNK-ID> "<the owner's words>" --relayed`.

If the owner's answer is a decision that carries a legal, security or money risk they may not have seen, record it as they said it and tell them the risk once, plainly. It is their decision.

Questions that remain open after a stage are in the ledger (`xray answer` lists them). When the owner answers one in conversation, record it with `xray answer <UNK-ID> "<the owner's words>" --relayed`.

## Owner decisions

LITE and FULL have two decision points: after stage 04 (the plan, before anything in the code changes) and after stage 06 (the result). `xray next` says when one is reached. Between them a finished stage is followed by the next one: do not ask the owner to approve anything there, and do not run `xray decide` to keep them informed.

At a decision point run `xray decide --show` and present the sheet to the owner as it is: suggested answers, requirements, decisions, work packages, gates. Ask what they accept and what they leave out. Then:

- **`owner_channel` CHAT** (`xray channel` prints it): record their decision with `xray decide --relayed --statement "<the owner's own words>" [--except <ID> …]`. Use `--relayed` only for what the owner actually said in this conversation, quoted. Silence, "continue" or your own judgement is not a decision. If they have not decided, wait.
- **`owner_channel` TERMINAL**: ask the owner to run `xray decide` in their own terminal and tell you when it is done. Do not try to record it yourself.

Never approve on the owner's behalf, never change the owner channel, never edit `state/` or the ledger by hand, and never skip a decision point to keep the process moving.

## What you must not do

- Do not read the project source to do a stage's work, and do not write records with `add-record`: sub-sessions do that under their launch file's rules.
- Do not start a stage `xray next` did not name, and do not start two sub-sessions that write at the same time.
- Do not carry rules or findings between sub-sessions in your own words: they pass through the files (handoff, ledger, owner answers) that each launch file names.
- If the same stage fails twice with the same problem, stop and tell the owner what is wrong instead of trying a third time.
- When a stage is still `PARTIAL` after a session, do not keep re-running it on your own: tell the owner what was covered, what was not and what another session would cost, and let them choose between another session and moving on (`xray next --all` shows the command for moving on). An interview stage that is waiting for the owner's answers is not this case: put its questions to the owner and start its next session with the answers.

## When it is finished

Say plainly what was done and what was not: stages completed, decisions the owner made, findings still open (`xray report`), and anything that was skipped or could not be verified.
