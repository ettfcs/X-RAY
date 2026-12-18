#!/usr/bin/env python3
"""Make X-RAY's skill visible to coding agents that have no plugin route to it.

The instructions an agent follows live in one file, ``skills/audit/SKILL.md``. Claude Code,
Codex and Pi can install this repository as a plugin or a package and read that file where
it is. Every other route goes through a small skill named ``xray`` that this module writes
into the folders agents scan in the user's home directory:

- ``~/.agents/skills/`` (read by Codex, OpenCode and Pi)
- ``~/.gemini/config/skills/`` (read by Antigravity), when Antigravity is on this computer

The written skill carries no instructions of its own. It names the real file inside this
checkout, so updating X-RAY (``git pull``) is all an update takes. It is a real file in a
real folder, not a link: every agent reads that, on every system.

Only a file this module wrote is ever replaced or removed. A folder called ``xray`` that
somebody else put there is left alone and reported.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills" / "audit" / "SKILL.md"
SKILL_NAME = "xray"
MARKER = "xray-agent-skill"


def targets(home: Path) -> list[dict]:
    """Where the skill goes. ``needs`` names a folder that shows the agent is installed."""
    return [
        {
            "path": home / ".agents" / "skills",
            "readers": "Codex, OpenCode, Pi",
            "needs": None,
        },
        {
            "path": home / ".gemini" / "config" / "skills",
            "readers": "Antigravity",
            "needs": home / ".gemini",
        },
    ]


def description() -> str:
    """The description line of the real skill, verbatim, so agents pick it for the same asks."""
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{SOURCE} does not start with a frontmatter block")
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("description:"):
            return line
    raise ValueError(f"{SOURCE} has no description line")


def render(dest: Path) -> str:
    return f"""---
name: {SKILL_NAME}
{description()}
---

<!-- {MARKER}: written by `xray agents` from {ROOT}. Remove with `xray agents --remove`. -->

# X-RAY

The instructions for this skill are kept in one place, inside the X-RAY folder on this computer, so they are never out of date:

    {SOURCE}

Read that file now and follow it exactly, as if its text stood here.

- Where it says `xray` and no such command is found, use `{ROOT / "bin" / "xray"}`.
- If that file does not exist, X-RAY was moved or removed. Tell the user to run `sh install.sh` again inside the X-RAY folder, or to delete `{dest}`, and stop.
"""


def _ours(skill_file: Path) -> bool:
    try:
        return MARKER in skill_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def _state(dest: Path) -> str:
    """ABSENT, OURS, or FOREIGN (something there that this module did not write)."""
    if dest.is_symlink():
        return "FOREIGN"
    if not dest.exists():
        return "ABSENT"
    if not dest.is_dir():
        return "FOREIGN"
    skill_file = dest / "SKILL.md"
    if skill_file.is_symlink():
        return "FOREIGN"
    if not skill_file.exists():
        return "ABSENT"  # a folder with no skill in it: adding ours replaces nothing
    return "OURS" if _ours(skill_file) else "FOREIGN"


def in_plugin_cache() -> bool:
    """A copy a plugin manager installed is replaced on update, so nothing should point at it."""
    parts = [p.lower() for p in ROOT.parts]
    return any(a == "plugins" and b == "cache" for a, b in zip(parts, parts[1:]))


def install(home: Path | None = None) -> list[dict]:
    home = home or Path.home()
    results = []
    for target in targets(home):
        dest = target["path"] / SKILL_NAME
        entry = {"path": dest, "readers": target["readers"]}
        if target["needs"] is not None and not target["needs"].is_dir():
            entry.update(action="SKIPPED", why=f"{target['readers']} not found on this computer")
            results.append(entry)
            continue
        state = _state(dest)
        if state == "FOREIGN":
            entry.update(action="LEFT", why="a skill with this name is already there and X-RAY did not write it")
            results.append(entry)
            continue
        text = render(dest)
        skill_file = dest / "SKILL.md"
        try:
            if state == "OURS" and skill_file.read_text(encoding="utf-8") == text:
                entry.update(action="CURRENT", why="")
            else:
                dest.mkdir(parents=True, exist_ok=True)
                tmp = dest / f".SKILL.md.{os.getpid()}.tmp"
                tmp.write_text(text, encoding="utf-8")
                os.replace(tmp, skill_file)
                entry.update(action="WROTE", why="")
        except OSError as exc:
            entry.update(action="FAILED", why=str(exc))
        results.append(entry)
    return results


def remove(home: Path | None = None) -> list[dict]:
    home = home or Path.home()
    results = []
    for target in targets(home):
        dest = target["path"] / SKILL_NAME
        entry = {"path": dest, "readers": target["readers"]}
        state = _state(dest)
        if state == "OURS":
            try:
                (dest / "SKILL.md").unlink()
                try:
                    dest.rmdir()  # only when nothing else is in it
                except OSError:
                    pass
                entry.update(action="REMOVED", why="")
            except OSError as exc:
                entry.update(action="FAILED", why=str(exc))
        elif state == "FOREIGN":
            entry.update(action="LEFT", why="X-RAY did not write it")
        else:
            entry.update(action="ABSENT", why="")
        results.append(entry)
    return results


def status(home: Path | None = None) -> list[dict]:
    home = home or Path.home()
    results = []
    for target in targets(home):
        dest = target["path"] / SKILL_NAME
        state = _state(dest)
        if state == "OURS":
            current = False
            try:
                current = (dest / "SKILL.md").read_text(encoding="utf-8") == render(dest)
            except (OSError, ValueError):
                pass
            action, why = ("CURRENT", "") if current else ("STALE", "points at another X-RAY folder; run `xray agents`")
        elif state == "FOREIGN":
            action, why = "LEFT", "a skill with this name is there and X-RAY did not write it"
        elif target["needs"] is not None and not target["needs"].is_dir():
            action, why = "SKIPPED", f"{target['readers']} not found on this computer"
        else:
            action, why = "ABSENT", "run `xray agents`"
        results.append({"path": dest, "readers": target["readers"], "action": action, "why": why})
    return results
