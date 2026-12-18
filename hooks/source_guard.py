#!/usr/bin/env python3
"""PreToolUse guard for X-RAY stage sub-agents (plugin hook).

A stage sub-agent may write the project record freely, except the few files that carry
authority (state, approvals, policy, launch receipts, source captures): those change only
through `xray` commands. It may edit project source with the file tools only when the
session it was launched for is a stage-05 work package the owner approved, and then only
inside the allowed paths that package had when the session was launched (the launch receipt
records them). If the package names other paths by now, nothing is editable: a boundary
changes with the owner's approval and a new session, not during one. A package without
allowed paths has no boundary, so nothing is editable for it. The project's `.git`
directory is never editable.

Nothing else is affected: the main session, other agents and files outside an audited
project are always allowed.

This is a tripwire, not a sandbox. It sees the file tools only, not the shell, and it
reads the same record a session can write to through the shell. The check that counts is
`xray done`, which compares the project before and after a session. An unreadable hook
event allows the call (the hook must never break unrelated work); once the call is known
to be a stage agent editing an audited project, an unreadable record refuses it.
"""

import fnmatch
import json
import sys
from pathlib import Path

STAGE_AGENT = "xray-stage"
MARKER = "state/project-state.json"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def find_record(start):
    """Return (record, repository) for the audited project that contains ``start``."""
    for folder in [start, *start.parents]:
        inside = folder / ".xray"
        if (inside / MARKER).is_file():
            return inside, folder
        beside = folder.parent / (folder.name + ".engineering")
        if (beside / MARKER).is_file():
            return beside, folder
    return None, None


def latest_receipt(record):
    receipts = []
    for path in (record / "sessions/launch-receipts").glob("*.json"):
        try:
            receipts.append(read(path))
        except (OSError, ValueError):
            continue
    return max(receipts, key=lambda r: r.get("recorded_at", ""), default=None)


# Record files that only `xray` commands change. A session that rewrote them could give
# itself an approval, a wider boundary or a clean starting point.
PROTECTED_RECORD = (
    "state/project-state.json",
    "state/project-policy.json",
    "state/approvals.jsonl",
    "sessions/launch-receipts/",
    "baselines/sources/",
)


def decide(event):
    if str(event.get("agent_type", "")).split(":")[-1] != STAGE_AGENT:
        return None
    tool_input = event.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return None
    target = Path(raw).expanduser()
    if not target.is_absolute():
        target = Path(event.get("cwd") or ".") / target
    target = target.resolve()
    record, repo = find_record(target.parent)
    if record is None:
        return None
    record, repo = record.resolve(), repo.resolve()
    if target.is_relative_to(record):
        inner = target.relative_to(record).as_posix()
        if any(inner == p or (p.endswith("/") and inner.startswith(p)) for p in PROTECTED_RECORD):
            return (
                f"X-RAY: `{inner}` in the record is changed only by `xray` commands "
                "(`xray stage`, `xray add-record`; approvals and policy are the owner's). It was not edited."
            )
        return None
    if not target.is_relative_to(repo):
        return None
    relative = target.relative_to(repo).as_posix()
    if relative == ".git" or relative.startswith(".git/"):
        return "X-RAY: a stage session does not edit the project's `.git` directory."
    try:
        return source_decision(record, relative)
    except Exception:  # the record cannot be read: no boundary can be shown, so no edit
        return (
            f"X-RAY: the project record at {record} could not be read, so `{relative}` was not "
            "changed. Report this to the main session."
        )


def paths(value):
    """The path patterns in a record or receipt field, whatever else was put there."""
    return [g for g in value if isinstance(g, str) and g.strip()] if isinstance(value, list) else []


def source_decision(record, relative):
    receipt = latest_receipt(record) or {}
    stage = receipt.get("stage") or "?"
    if receipt.get("role") == "IMPLEMENTER" and stage == "05":
        wanted = receipt.get("work_package_id")
        packages = read(record / "project-ledger.json").get("work_packages", [])
        package = next((w for w in packages if isinstance(w, dict) and w.get("id") == wanted), None)
        if package is None:
            return (
                f"X-RAY: this session was launched for work package {wanted}, which is not in the "
                f"record, so `{relative}` was not changed. Report this to the main session."
            )
        if package.get("status") not in ("APPROVED", "IN_PROGRESS"):
            return (
                f"X-RAY: {wanted} is {package.get('status') or 'without a status'}, not approved by "
                f"the owner, so `{relative}` was not changed."
            )
        named = paths(package.get("allowed_paths"))
        allowed = named
        if "allowed_paths" in receipt:
            # The boundary this session was launched with. The ledger is a file the session can
            # write, so what it says now must not widen what the owner approved.
            allowed = paths(receipt.get("allowed_paths"))
            if sorted(set(named)) != sorted(set(allowed)):
                return (
                    f"X-RAY: the `allowed_paths` of {wanted} are not the ones this session was "
                    f"launched with ({', '.join(allowed) or 'none'}), so `{relative}` was not changed. "
                    "A boundary changes only with the owner's approval and a new session; report "
                    "this to the main session."
                )
        if not allowed:
            return (
                f"X-RAY: {wanted} has no `allowed_paths`, so there is no approved boundary to edit "
                f"inside and `{relative}` was not changed. The package needs its paths added and the "
                "owner's approval again; report this to the main session."
            )
        if any(fnmatch.fnmatch(relative, g) for g in allowed):
            return None
        return (
            f"X-RAY: `{relative}` is outside the approved boundary of {wanted} "
            f"({', '.join(allowed)}). Do not edit it; report it to the main session instead."
        )
    return (
        f"X-RAY: stage {stage} is read-only for project source, so `{relative}` was not changed. "
        f"Write only inside the record ({record}). A fix belongs in a work package the owner approves."
    )


def main():
    try:
        reason = decide(json.load(sys.stdin))
    except Exception:  # an event this hook cannot read is not its business
        return 0
    if reason:
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": reason,
                    }
                }
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
