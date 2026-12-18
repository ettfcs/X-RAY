#!/usr/bin/env python3
"""xray — the everyday front end of the Universal System Engineering Pipeline.

    xray init            create the project record (run inside the repository)
    xray next            what to do now
    xray run <stage>     prepare one session and show (or start) the agent
    xray done            close the session: source guard, validation, record
    xray answer          the questions sessions left for you
    xray decide          one sheet: accept answers, proposals and gates together
    xray report          one page: findings, decisions waiting, next step
    xray autopilot       let one main agent session run all of the above

It never selects a stage, starts the next one or grants authority by itself.
Every command of ``pipeline.py`` is available here under the same name.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _bootstrap  # noqa: E402,F401  (may re-exec under .venv)

import agentskill  # noqa: E402
import insight  # noqa: E402
import pipeline as core  # noqa: E402
import scan as scanner  # noqa: E402
import userconfig  # noqa: E402
from contract import atom_bytes, atom_json, read_json, repo_of, schema_errors  # noqa: E402
from governance import AGENT_ENV_MARKERS, load_policy, writer_lock  # noqa: E402

SCAN_DIR = "01-system-xray/scan"


def _ws(args) -> Path:
    return Path(args.workspace).resolve()


def _context(ws: Path):
    state = core.existing(ws)
    errors, warnings, parts = core.validate_files(ws)
    ledger = read_json(core.ledger_path(ws)) if not parts.get("LEDGER") else {}
    policy = load_policy(ws)
    drift = (parts.get("SOURCE") or {}).get("status") == "DRIFT"
    return state, ledger, policy, errors, drift, core.session_log(ws)


def _steps(ws: Path):
    state, ledger, policy, errors, drift, rows = _context(ws)
    steps = insight.next_steps(ws, state, ledger, policy, errors, drift, rows)
    return state, ledger, policy, errors, drift, rows, steps


def cmd_next(args):
    ws = _ws(args)
    state, _, policy, _, _, _, steps = _steps(ws)
    print(f"{state.get('project_name', state['project_id'])} — profile {policy.get('profile')}")
    if getattr(args, "all", False) or len(steps) == 1:
        for index, step in enumerate(steps, 1):
            print(f"{index}. {step}")
        return
    print("NEXT: " + steps[0])
    print(f"(+{len(steps) - 1} more: xray next --all)")


def cmd_status(args):
    core.cmd_status(args)
    print()
    cmd_next(args)


def _sheet(ws, state, ledger, policy, skip):
    """Everything the owner can decide now, as one list."""
    waiting = insight.pending_approvals(ws, state, ledger, policy)
    answers = [
        u
        for u in insight.open_questions(ledger)
        if u.get("proposed_answer") and u["id"] not in skip
    ]
    groups = {"requirement": [], "decision": [], "wp": []}
    gates = []
    for item in waiting:
        if item["kind"] == "gate":
            gates.append((item["from"], item["to"]))
        else:
            groups[item["kind"]] += [t for t in item["targets"] if t not in skip]
    return answers, groups, gates


def cmd_decide(args):
    """One sheet, one confirmation: accept suggested answers, proposed records and the due gates."""
    ws = _ws(args)
    state, ledger, policy, errors, _, _ = _context(ws)
    blocking = [e for e in errors if not e.startswith(("APPROVALS: ", "RELEASE_READINESS: "))]
    if blocking:
        core.error("Fix validation errors first (`xray check`): " + blocking[0])
    skip = set(args.exclude or [])
    answers, groups, gates = _sheet(ws, state, ledger, policy, skip)
    titles = {
        r["id"]: r.get("title", "")
        for g in ("requirements", "decisions", "work_packages")
        for r in ledger.get(g, [])
    }
    lines = [f"# Decision sheet — {state.get('project_name')}", ""]
    if answers:
        lines += ["## Suggested answers to open questions (accepting records them as your answers)", ""]
        lines += [f"- **{u['id']}** {u.get('question')}\n  - suggested: {u['proposed_answer']}" for u in answers]
        lines.append("")
    for kind, heading in (("requirement", "Requirements to accept"), ("decision", "Decisions (ADRs) to accept"), ("wp", "Work packages to approve for implementation")):
        if groups[kind]:
            lines += [f"## {heading}", ""] + [f"- **{t}** {titles.get(t, '')}" for t in groups[kind]] + [""]
    if gates:
        lines += ["## Gates to pass", ""] + [f"- {a} → {b}" for a, b in gates] + [""]
    unsuggested = [u for u in insight.open_questions(ledger) if not u.get("proposed_answer")]
    if unsuggested:
        lines += ["## Open questions without a suggestion (not decided here: `xray answer`)", ""]
        lines += [f"- {u['id']} {u.get('question')}" for u in unsuggested] + [""]
    if skip:
        lines += ["Left out: " + ", ".join(sorted(skip)), ""]
    total = len(answers) + sum(len(v) for v in groups.values()) + len(gates)
    text = "\n".join(lines)
    core.atom_bytes(ws / "DECISIONS.md", text.encode("utf-8"))
    print(text)
    if not total:
        print("Nothing to decide now. `xray next` shows the next step.")
        return 0
    if args.show:
        print(f"{total} item(s). Record them: xray decide --statement \"…\" [--except ID …]")
        return 0
    relayed = core.owner_relay(policy, args)
    approver = args.approver or userconfig.load().get("owner")
    if not approver:
        core.error('--approver is required (or set it once: xray config owner "Your Name")')
    interactive = sys.stdin.isatty() and not any(os.environ.get(m) for m in AGENT_ENV_MARKERS)
    try:
        if not args.statement and interactive:
            print("One line on what you are accepting and why (an empty line leaves without recording anything):")
            args.statement = sys.stdin.readline().strip()
            if not args.statement:
                print("Nothing was recorded. Leave items out with: xray decide --except ID …")
                return 1
        if not args.statement:
            core.error("--statement is required")
        if not relayed:
            core.ensure_human([f"ACCEPT-{total}"])
    except KeyboardInterrupt:
        print("\nCancelled. Nothing was recorded.")
        return 1

    def call(fn, **fields):
        base = dict(
            workspace=str(ws), approver=approver, statement=args.statement, sign_key=None,
            relayed=relayed, confirmed=True, target=None, from_stage=None, to_stage=None,
            outcome=None, blocker=None, expires=None,
        )
        base.update(fields)
        return fn(argparse.Namespace(**base))

    failures = []
    with writer_lock(ws, "decide"):
        for u in answers:
            call(core.cmd_answer, id=u["id"], text=u["proposed_answer"])
        for kind in ("requirement", "decision", "wp"):
            if groups[kind]:
                try:
                    call(core.cmd_approve, kind=kind, target=groups[kind])
                except RuntimeError as exc:
                    failures.append(f"{kind}: {exc}")
        for frm, to in gates:
            try:
                call(core.cmd_approve, kind="gate", from_stage=frm, to_stage=to, outcome="PASS")
            except RuntimeError as exc:
                failures.append(f"gate {frm} → {to}: {exc}")
                break
    print()
    for failure in failures:
        print("NOT RECORDED —", failure)
    core.sidecar_git(ws, "xray: owner decisions")
    cmd_next(args)
    return 1 if failures else 0


def cmd_autopilot(args):
    """Print the one instruction that makes a main agent session run the whole process."""
    ws = _ws(args)
    policy = load_policy(ws)
    guide = core.ROOT / "orchestrator/AUTOPILOT.md"
    print("Give this to ONE main agent session; it runs every stage in sub-sessions and comes back")
    print("to you only for the interview and at decision points:\n")
    print(f"    Read {guide} and run the X-RAY process for the project at {repo_of(ws, core.existing(ws))}.\n")
    if policy.get("owner_channel") != "CHAT":
        print(
            "owner_channel is TERMINAL: at each decision point the main session will ask you to run "
            "`xray decide` in your own terminal.\nTo let it record what you say in the conversation instead "
            "(weaker assurance, labelled RELAYED_CHAT): run `xray channel chat` in your own terminal."
        )
    else:
        print("owner_channel is CHAT: the main session records your answers and decisions from the conversation.")


def cmd_scan(args):
    ws = _ws(args)
    state = core.existing(ws)
    repo = repo_of(ws, state)
    current, _, _, _ = core.source_status(ws, state)
    paths = [f["path"] for f in current["files"] if f.get("type") == "file"]
    result = scanner.scan(repo, paths)
    result["source_fingerprint"] = current["fingerprint"]
    out = ws / SCAN_DIR
    atom_bytes(out / "scan.md", scanner.render(result).encode("utf-8"))
    atom_json(out / "scan.json", result)
    print(
        f"SCAN {len(paths)} files: {len(result['languages'])} languages, "
        f"{len(result['http_routes'])} route candidates, {len(result['schedules'])} schedule candidates, "
        f"{len(result['billable_providers'])} billable providers\n"
        f"SIZE {scanner.size_line(result['size'])}\n"
        f"{len(result['blind_spots'])} thing(s) this scan could not see are listed at the top of the report; "
        f"an empty table means no pattern matched, not that nothing is there.\n{out / 'scan.md'}"
    )


# What stands between a session started this way and the project's source while it runs.
# `xray done` checks the source afterwards whichever agent ran the session.
LIVE_GUARD = {
    "claude": "edit rules for this session",
    "codex": "sandbox",
    "opencode": "no live guard",
    "pi": "no live guard",
}


def _launch_commands(ws: Path, repo: Path, launch: Path, implementer: bool) -> dict:
    ask = f"Read {launch} and follow it exactly."
    settings = ws / "launch/harness" / (launch.stem + ".claude-settings.json")
    return {
        "claude": (["claude", "--settings", str(settings), ask], repo),
        "codex": (
            ["codex", "--sandbox", "workspace-write", "--ask-for-approval", "on-request", ask],
            repo if implementer else ws,
        ),
        "opencode": (["opencode", "--prompt", ask], repo),
        "pi": (["pi", ask], repo),
    }


def cmd_run(args):
    ws = _ws(args)
    if args.investigation and args.stage != "02":
        core.error("--inv belongs to stage 02")
    with writer_lock(ws, "run"):
        state = core.existing(ws)
        scan_md = ws / SCAN_DIR / "scan.md"
        if args.stage in ("00A", "01") and not args.no_scan:
            stale = True
            if scan_md.is_file():
                try:
                    recorded = read_json(ws / SCAN_DIR / "scan.json").get("source_fingerprint")
                    stale = recorded != core.source_status(ws, state)[0]["fingerprint"]
                except (OSError, ValueError):
                    stale = True
            if stale:
                cmd_scan(args)
        launch = core.cmd_prepare(
            argparse.Namespace(
                workspace=str(ws),
                stage=args.stage,
                investigation=args.investigation,
                work_package=args.work_package,
                coordinator=args.coordinator,
                announce=False,
            )
        )
        state = core.existing(ws)
        if state["stages"][args.stage]["status"] == "NOT_STARTED":
            state["stages"][args.stage]["status"] = "IN_PROGRESS"
            state["stages"][args.stage]["updated_at"] = core.utc()
            state["active_stage"] = args.stage
            atom_json(core.state_path(ws), state)
    repo = repo_of(ws, state)
    harness = args.harness or userconfig.load().get("harness") or "none"
    commands = _launch_commands(ws, repo, launch, bool(args.work_package))
    in_agent = [m for m in AGENT_ENV_MARKERS if os.environ.get(m)]
    ask = f"Read {launch} and follow it exactly."
    closing = "xray done   (it checks the project's files whichever agent ran)"
    print()
    if harness != "none" and not in_agent and sys.stdin.isatty():
        argv, cwd = commands[harness]
        if shutil.which(argv[0]):
            print(f"Starting {harness} in {cwd} …")
            subprocess.call(argv, cwd=str(cwd))
            print("\nSession ended — closing it.")
            return cmd_done(
                argparse.Namespace(
                    workspace=str(ws), receipt=None, harness=harness, model=None, tokens=None, note=None
                )
            )
        print(f"'{argv[0]}' is not on PATH; start it yourself:")
    print(f"Stage {args.stage} is prepared. Nothing has started yet and no gate is approved.\n")
    if in_agent or not sys.stdout.isatty():
        # The reader is most likely the agent that ran this command, not the owner. Told only
        # to "open a new session", one agent starts the stage and the next one stops and waits.
        print("A coding agent ran this command, or its output is not going to a terminal.")
        print("If you are that agent, one rule decides what you do next:\n")
        print("  1. This conversation has done no X-RAY stage and is not the main session of the X-RAY")
        print("     skill or of AUTOPILOT.md (the owner opened it to run this stage): it is the stage")
        print("     session. Do this now, and do not ask for another session:\n")
        print(f"         {ask}\n")
        print("  2. This conversation already ran a stage, or is that main session: never do the stage")
        print("     here. Give the same line to a fresh sub-session; if you cannot start one, ask the")
        print("     owner to open a new conversation and paste it.\n")
        print(f"When the stage session has finished:  {closing}")
        return None
    print("Open a new agent session and give it this one instruction:")
    print(f"\n    {ask}\n")
    print("Or start the session from here (in brackets: what guards the project's files while it runs):")
    for name, (argv, cwd) in commands.items():
        quoted = " ".join(f'"{a}"' if " " in a else a for a in argv)
        print(f"  {name:8}  cd {cwd} && {quoted}   [{LIVE_GUARD[name]}]")
    print("In Antigravity or any other agent: open a new conversation in the project and paste the line above,")
    print(f"or type `xray run {args.stage}` to the agent there: it prepares the stage and carries it out.")
    print(f"\nWhen the agent has finished:  {closing}")


def cmd_done(args):
    """Close a session: guard, validate, record what it cost, version the sidecar."""
    ws = _ws(args)
    with writer_lock(ws, "done"):
        guard = core.cmd_guard(args)
    print()
    check = core.cmd_check(args)
    receipts = core.session_log(ws)
    label = f"{receipts[-1].get('stage')} {receipts[-1].get('scope') or ''}".strip() if receipts else "session"
    if core.sidecar_git(ws, f"xray: session end {label}"):
        print("Sidecar committed to its own Git history.")
    if receipts and receipts[-1].get("stage") in core.INTERVIEW_STAGES:
        derived = core.derived_statement_ids(ws)
        if derived:
            # Derived statements need no reply, so nothing else makes sure the owner sees them.
            print(
                f"READ-BACK: {core.DERIVED_STATEMENTS} holds {len(derived)} derived statement(s). The owner "
                "reads the ones this session wrote before the next stage starts; a correction is recorded "
                'with `xray answer <DS-ID> "<the owner\'s words>"`.'
            )
    print()
    cmd_next(args)
    return guard or (check if check != 3 else 0)


def cmd_report(args):
    ws = _ws(args)
    state, ledger, policy, _, drift, rows, steps = _steps(ws)
    text = insight.report(ws, state, ledger, policy, steps, rows, drift)
    if not args.no_write:
        atom_bytes(ws / "REPORT.md", text.encode("utf-8"))
    print(text)
    if not args.no_write:
        print(f"Written to {ws / 'REPORT.md'}")


def cmd_agents_md(args):
    ws = _ws(args)
    state = core.existing(ws)
    ledger = read_json(core.ledger_path(ws))
    block = insight.agents_md(ws, state, ledger, load_policy(ws))
    out = ws / "exports/AGENTS.xray.md"
    atom_bytes(out, block.encode("utf-8"))
    print(f"Agent context written to {out}")
    if not args.write_repo:
        print(
            "Not copied into the repository. To maintain it as a managed block in the repo's "
            f"{args.file}: xray agents-md --write-repo"
        )
        return
    target = repo_of(ws, state) / args.file
    if not target.resolve().is_relative_to(repo_of(ws, state).resolve()):
        core.error("--file must stay inside the repository")
    existing_text = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.write_text(insight.merge_agents_block(existing_text, block), encoding="utf-8")
    print(
        f"Updated the generated block in {target} (text outside the block is untouched).\n"
        "This changes the source tree: review it, then `xray snapshot-source --reason \"agents-md export\"`."
    )


def cmd_refresh(args):
    """Explain source drift in terms of the record, so only the affected scope is redone."""
    ws = _ws(args)
    state = core.existing(ws)
    ledger = read_json(core.ledger_path(ws))
    _, changed, drift, impact = core.source_status(ws, state, ledger)
    if not drift:
        print("Local source matches the recorded baseline; nothing to refresh.")
        return
    touched = sorted(set(changed["added"] + changed["changed"] + changed["deleted"]))
    print(
        f"Source changed since the baseline: {len(changed['added'])} added, "
        f"{len(changed['changed'])} changed, {len(changed['deleted'])} deleted."
    )
    for path in touched[:40]:
        print("  ", path)
    if len(touched) > 40:
        print(f"   … {len(touched) - 40} more")
    hit = [
        n
        for n in ledger.get("nodes", [])
        if any(str(ref).split(":")[0].split("#")[0] in touched for ref in n.get("source_refs") or [])
    ]
    print("\nRecords that cite the changed paths:")
    print("  nodes:         ", ", ".join(n["id"] for n in hit) or "none")
    print("  evidence:      ", ", ".join(impact["affected_evidence_ids"]) or "none")
    print("  findings:      ", ", ".join(impact.get("affected_finding_ids") or []) or "none")
    print("  investigations:", ", ".join(impact["affected_investigation_ids"]) or "none")
    with writer_lock(ws, "refresh"):
        cmd_scan(args)
    print(
        "\nNext:\n"
        "  - nothing structural changed (edits inside already-mapped components): "
        "`xray snapshot-source --reason \"…\"`\n"
        "  - structure, entry points or cost paths changed: `xray run 01` — the launch file carries "
        "this change list as its REFRESH SCOPE so only the affected parts are redone — then "
        "`xray snapshot-source --reason \"…\"`\n"
        "Either way the findings and evidence listed above stay marked for a new look after the snapshot, "
        "until a session has collected their evidence again."
    )
    return 3


def cmd_profile(args):
    ws = _ws(args)
    path = ws / "state/project-policy.json"
    policy = read_json(path)
    if not args.profile:
        print(policy.get("profile", "FULL"))
        return
    policy["profile"] = args.profile
    problems = schema_errors(policy, "project-policy.schema.json")
    if problems:
        core.error("Policy invalid: " + "; ".join(problems))
    atom_json(path, policy)
    print(f"Profile is now {args.profile}. Recorded work stays valid.")
    cmd_next(args)


def cmd_config(args):
    if args.key is None:
        data = userconfig.load()
        print(f"# {userconfig.path()}")
        for key, text in userconfig.KEYS.items():
            print(f"{key} = {data.get(key, '(unset)')}    # {text}")
        return
    if args.value is None and not args.unset:
        print(userconfig.load().get(args.key, "(unset)"))
        return
    userconfig.save(args.key, None if args.unset else args.value)
    print(f"{args.key} {'unset' if args.unset else 'saved'} in {userconfig.path()}")


def cmd_setup(args):
    """Make the one dependency available without touching the system Python."""
    found = _bootstrap.jsonschema_version()
    if _bootstrap.usable(found):
        print(f"READY: jsonschema is available to {sys.executable}; nothing to install.")
        return 0
    if found is not None:
        print(
            f"jsonschema {'.'.join(map(str, found))} is installed for {sys.executable}, but X-RAY needs "
            f"{_bootstrap.REQUIRED_TEXT}; a private environment will hold the right one."
        )
    env = _bootstrap.user_env()
    python = _bootstrap.env_python(env)
    requirements = str(core.ROOT / "requirements.txt")
    # Every helper below runs from X-RAY's own directory, not from the project this command
    # was typed in: `python -m venv`, `python -m pip` and `python -c` all look in the current
    # directory first, and `uv` reads configuration from it. A project must not be able to
    # supply the module or the package index that setup uses.
    neutral = str(core.ROOT)
    probe = (
        "import sys, jsonschema; from importlib import metadata; "
        "v = [int(''.join(c for c in p if c.isdigit()) or 0) "
        "for p in metadata.version('jsonschema').split('.')[:2]]; "
        f"sys.exit(0 if tuple(v) >= {_bootstrap.REQUIRED_FROM!r} and v[0] < {_bootstrap.REQUIRED_BELOW} else 1)"
    )
    print(f"Creating a private environment for X-RAY's one dependency (jsonschema) in {env}")
    steps = [
        [sys.executable, "-m", "venv", str(env)],
        [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-r", requirements],
    ]
    if shutil.which("uv"):
        fallback = [
            ["uv", "venv", "--quiet", str(env)],
            ["uv", "pip", "install", "--quiet", "--python", str(python), "-r", requirements],
        ]
    else:
        fallback = None
    for attempt in (steps, fallback):
        if attempt is None:
            continue
        failed = None
        for command in attempt:
            try:
                done = subprocess.run(command, capture_output=True, text=True, timeout=600, cwd=neutral)
            except (OSError, subprocess.TimeoutExpired) as exc:
                failed = f"{command[0]}: {exc}"
                break
            if done.returncode != 0:
                failed = (done.stderr or done.stdout or "").strip().splitlines()[-1:] or ["failed"]
                failed = f"{' '.join(command[:3])}: {failed[0]}"
                break
        if failed is None:
            try:
                works = subprocess.run(
                    [str(python), "-c", probe], capture_output=True, timeout=120, cwd=neutral
                ).returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                works = False
            if works:
                print("READY: X-RAY will use it automatically. Nothing was installed system-wide; "
                      f"to undo, delete {env.parent}")
                return 0
        print("  did not work:", failed or f"jsonschema {_bootstrap.REQUIRED_TEXT} still not importable")
    print(
        "ERROR: could not create the private environment. Either install Python's venv module "
        "(Debian/Ubuntu: `sudo apt install python3-venv`) and rerun `xray setup`, or install the "
        f"dependency yourself: python3 -m pip install -r {requirements}",
        file=sys.stderr,
    )
    return 1


def cmd_agents(args):
    """Write, show or remove the small `xray` skill other coding agents find X-RAY through."""
    if args.remove:
        results = agentskill.remove()
    elif args.show:
        results = agentskill.status()
    else:
        if agentskill.in_plugin_cache():
            print(
                f"ERROR: this copy of X-RAY ({core.ROOT}) was installed by a plugin manager, which replaces "
                "the folder on every update, so nothing should point at it. The agent that installed it "
                "already has the skill. For other agents, clone the repository and run `sh install.sh` there.",
                file=sys.stderr,
            )
            return 1
        try:
            results = agentskill.install()
        except (OSError, ValueError) as exc:
            print("ERROR:", exc, file=sys.stderr)
            return 1
    for r in results:
        print(f"  {r['action']:8} {r['path']}   ({r['readers']})" + (f": {r['why']}" if r["why"] else ""))
    if args.remove or args.show:
        return 0
    if any(r["action"] in ("WROTE", "CURRENT") for r in results):
        print(
            f"\nThese agents now have a skill named `{agentskill.SKILL_NAME}`. Open one in a project and ask it to "
            "audit the project with X-RAY, or call the skill by name: `$xray` in Codex, `/skill:xray` in Pi, "
            "`/xray` in Antigravity, `@xray` in OpenCode.\n"
            f"The skill only points at {agentskill.SOURCE}, so updating X-RAY updates it.\n"
            "Take it out again with: xray agents --remove"
        )
    return 1 if any(r["action"] == "FAILED" for r in results) else 0


def cmd_approve(args):
    """`approve` with no --kind lists what is waiting and lets the owner pick."""
    ws = _ws(args)
    interactive = sys.stdin.isatty() and not any(os.environ.get(m) for m in AGENT_ENV_MARKERS)
    if not args.kind:
        state, ledger, policy, _, _, _ = _context(ws)
        waiting = insight.pending_approvals(ws, state, ledger, policy)
        if not waiting:
            print("Nothing is waiting for an owner decision. `xray next` shows the next step.")
            return 0
        print("Waiting for your decision:")
        for index, item in enumerate(waiting, 1):
            print(f"  {index}. {item['label']}")
        if not interactive:
            print("\nRun one of these in your own terminal:")
            for item in waiting:
                print("  " + insight.approve_command(item))
            return 1
        print("Number to decide now (anything else cancels):")
        choice = sys.stdin.readline().strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(waiting):
            print("Cancelled.")
            return 1
        item = waiting[int(choice) - 1]
        args.kind = item["kind"]
        args.target = item["targets"] or None
        if item["kind"] == "gate":
            args.from_stage, args.to_stage = item["from"], item["to"]
            if not args.outcome:
                print("Outcome — PASS, CONDITIONAL or BLOCKED [PASS]:")
                args.outcome = sys.stdin.readline().strip().upper() or "PASS"
    if not args.statement and interactive:
        print("One line on what you are approving and why:")
        args.statement = sys.stdin.readline().strip()
    with writer_lock(ws, "approve"):
        return core.cmd_approve(args)


def main(argv=None):
    parser, add = core.build_parser()
    parser.description = __doc__
    parser.formatter_class = argparse.RawDescriptionHelpFormatter
    # Replace the two commands this front end extends.
    choices = parser._subparsers._group_actions[0].choices  # noqa: SLF001
    choices["status"].set_defaults(fn=cmd_status)
    choices["approve"].set_defaults(fn=cmd_approve)
    q = add("next", cmd_next, "what to do now")
    q.add_argument("--all", action="store_true", help="every pending item, not only the next step")
    q = add("decide", cmd_decide, "one decision sheet: accept suggested answers, proposals and due gates")
    q.add_argument("--show", action="store_true", help="only show the sheet")
    q.add_argument("--except", dest="exclude", nargs="+", metavar="ID", help="leave these IDs out")
    q.add_argument("--statement")
    q.add_argument("--approver")
    q.add_argument("--relayed", action="store_true", help="see `approve --relayed`")
    add("autopilot", cmd_autopilot, "one instruction for a main agent session that runs everything")
    q = add("run", cmd_run, "prepare one session and show or start the agent")
    q.add_argument("stage", choices=core.STAGES)
    q.add_argument("--inv", "--investigation", dest="investigation")
    q.add_argument("--wp", "--work-package", dest="work_package")
    q.add_argument("--coordinator", action="store_true")
    q.add_argument("--harness", choices=["claude", "codex", "opencode", "pi", "none"])
    q.add_argument("--no-scan", action="store_true", help="skip the mechanical inventory")
    q = add("done", cmd_done, "close a session: guard, check, record, next step")
    q.add_argument("--receipt")
    for flag in ("--harness", "--model", "--tokens", "--note"):
        q.add_argument(flag, help="recorded in sessions/session-log.jsonl")
    add("scan", cmd_scan, "mechanical inventory of the repository (candidates, not evidence)")
    q = add("report", cmd_report, "one-page owner report")
    q.add_argument("--no-write", action="store_true", help="print only; do not write REPORT.md")
    q = add("agents-md", cmd_agents_md, "export recorded context for everyday agent sessions")
    q.add_argument("--write-repo", action="store_true", help="maintain a managed block in the repo file")
    q.add_argument("--file", default="AGENTS.md", help="repo-relative target (default AGENTS.md)")
    add("refresh", cmd_refresh, "explain source drift and what it affects")
    q = add("profile", cmd_profile, "show or change the profile")
    q.add_argument("profile", nargs="?", choices=["QUICK", "LITE", "FULL"])
    q = add("config", cmd_config, "owner defaults for every project", workspace=False)
    q.add_argument("key", nargs="?")
    q.add_argument("value", nargs="?")
    q.add_argument("--unset", action="store_true")
    add("setup", cmd_setup, "once per machine: private environment for the one dependency", workspace=False)
    q = add("agents", cmd_agents, "once per machine: let Codex, OpenCode, Pi and Antigravity find X-RAY", workspace=False)
    q.add_argument("--remove", action="store_true", help="take out what this command wrote")
    q.add_argument("--show", action="store_true", help="only show where the skill is and is not")
    owner = (
        "init", "next", "run", "done", "answer", "decide", "approve", "report",
        "status", "autopilot", "profile", "config", "setup", "agents", "channel", "refresh", "reset",
        "share", "agents-md",
    )
    group = parser._subparsers._group_actions[0]  # noqa: SLF001
    group.metavar = "<command>"
    group._choices_actions = sorted(  # noqa: SLF001
        (a for a in group._choices_actions if a.dest in owner),  # noqa: SLF001
        key=lambda a: owner.index(a.dest),
    )
    parser.epilog = (
        "Used by agent sessions and for maintenance (each has --help): check, describe, add-record, stage, "
        "guard, scan, render-atlas, prepare, snapshot-source, freeze-intent, recover-freeze, adopt-v52, "
        "migrate-v2, migrate-v3."
    )
    args = parser.parse_args(argv)
    if args.command == "config":
        try:
            cmd_config(args)
            return 0
        except (ValueError, OSError) as exc:
            print("ERROR:", exc, file=sys.stderr)
            return 1
    if args.command == "setup":
        return cmd_setup(args)
    if args.command == "agents":
        return cmd_agents(args)
    # These take the writer lock themselves so it is never held while an agent runs.
    own_lock = {"approve", "guard"} if args.command == "approve" else set()
    try:
        return core.dispatch(args, core.WRITE_COMMANDS - own_lock | {"scan", "profile", "report", "agents-md"})
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
