#!/usr/bin/env python3
"""Which project records this machine has agreed to use.

A record holds approvals, policy and the instructions audit sessions follow. One that
sits inside or beside a project can arrive with the project itself: committed by
somebody else, or packed in a downloaded archive. Opening such a record as if the owner
had made it would hand its author the owner's approvals and settings.

So a record is used only after this machine has registered it: ``init`` (and ``reset``,
``move``) register the records they create, and ``trust-record`` registers one that came
from elsewhere, on the owner's word. The list lives outside every project
(``$XRAY_KNOWN_RECORDS``, else next to X-RAY's private environment), one small file per
record, so it cannot arrive with a project.

This is a consent step, not a sandbox: anything running with the owner's rights can
write to the list. It stops a record from being adopted silently.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from contract import atom_bytes, utc


def folder() -> Path:
    override = os.environ.get("XRAY_KNOWN_RECORDS")
    if override:
        return Path(override).expanduser()
    home = os.environ.get("XRAY_HOME")
    if home:
        return Path(home).expanduser() / "known-records"
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "xray" / "known-records"


def entry_path(ws) -> Path:
    key = hashlib.sha256(str(Path(ws).resolve()).encode("utf-8")).hexdigest()
    return folder() / f"{key}.json"


def entry(ws) -> dict | None:
    try:
        data = json.loads(entry_path(ws).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def is_known(ws, state: dict) -> bool:
    """Registered at this path, for this project id (a record swapped in later is not)."""
    found = entry(ws)
    return (
        found is not None
        and bool(state.get("project_id"))
        and found.get("project_id") == state.get("project_id")
    )


def register(ws, state: dict, how: str, statement: str | None = None) -> bool:
    """Remember this record. Returns False when the list cannot be written."""
    data = {
        "path": str(Path(ws).resolve()),
        "project_id": state.get("project_id"),
        "registered_at": utc(),
        "how": how,
    }
    if statement:
        data["statement"] = statement
    target = entry_path(ws)
    try:
        atom_bytes(target, (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        os.chmod(target, 0o600)
    except OSError:
        return False
    return True
