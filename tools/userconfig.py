#!/usr/bin/env python3
"""Owner-level defaults shared by every project on this machine.

Stored outside any project (``~/.config/xray/config.json`` or ``$XRAY_CONFIG``).
It only pre-fills choices the owner would otherwise repeat for each project;
project records, evidence and approvals are never shared between projects.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

KEYS = {
    "owner": "name recorded as --approver when omitted",
    "profile": "default profile for init: QUICK, LITE or FULL",
    "harness": "default harness for run: claude, codex, opencode, pi or none",
    "in_repo": "where init keeps the record: true (default) inside the repo as .xray/, false next to it",
    "sign_key": "SSH private key path used for signed approvals",
    "owner_channel": "terminal (default) or chat: default for new projects, see `init --owner-channel`",
    "max_helper_agents": "policy ceiling written at init",
    "max_independent_reviews_per_deliverable": "policy ceiling written at init",
}
CHOICES = {
    "profile": {"QUICK", "LITE", "FULL"},
    "harness": {"claude", "codex", "opencode", "pi", "none"},
    "owner_channel": {"terminal", "chat"},
}
BOOLS = {"in_repo"}
INTS = {"max_helper_agents", "max_independent_reviews_per_deliverable"}


def path() -> Path:
    override = os.environ.get("XRAY_CONFIG")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "xray" / "config.json"


def load() -> dict:
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def parse(key: str, value: str):
    if key not in KEYS:
        raise ValueError(f"unknown key '{key}'; known: {', '.join(sorted(KEYS))}")
    if key in BOOLS:
        if value.lower() not in ("true", "false"):
            raise ValueError(f"{key} must be true or false")
        return value.lower() == "true"
    if key in INTS:
        number = int(value)
        if number < 0:
            raise ValueError(f"{key} must be >= 0")
        return number
    if key in CHOICES:
        fixed = value.upper() if key == "profile" else value.lower()
        if fixed not in CHOICES[key]:
            raise ValueError(f"{key} must be one of {', '.join(sorted(CHOICES[key]))}")
        return fixed
    return value


def save(key: str, value: str | None) -> dict:
    data = load()
    if value is None:
        data.pop(key, None)
    else:
        data[key] = parse(key, value)
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", "utf-8")
    return data
