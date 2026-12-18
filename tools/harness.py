#!/usr/bin/env python3
"""Harness guardrails for launched sessions, plus a harness-neutral session-end guard.

Prompt text cannot enforce boundaries; the agent harness and a deterministic
check can. ``prepare`` writes ready-made settings for harnesses whose
permission model is documented (Claude Code, Codex) and points every other
harness at ``pipeline.py guard``, which compares the local source before and
after a session and works with any agent.
"""

from __future__ import annotations

import fnmatch
import json
from pathlib import Path

from contract import XRAY_DIR, diff_source, inside, read_json, repo_of, show, source_scan

READ_ONLY_NOTE = "This session must not modify the project source. The sidecar is the only writable place."


def _abs_rule(path: Path) -> str:
    # Claude Code: a leading '//' anchors a permission pattern at the filesystem root.
    return "//" + str(path.resolve()).lstrip("/") + "/**"


def write_harness_files(
    ws: Path, repo: Path, launch_name: str, implementer_wp: dict | None
) -> list[Path]:
    out_dir = ws / "launch" / "harness"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = launch_name.removesuffix(".md")
    if implementer_wp is None:
        if ws.resolve().parent == repo.resolve() and ws.name == XRAY_DIR:
            # In-repo sidecar: deny rules outrank allow rules in Claude Code, so a
            # blanket repo deny would also block the sidecar. Deny each sibling.
            deny = []
            for entry in sorted(repo.iterdir()):
                if entry.name in (XRAY_DIR, ".git"):
                    continue
                root = "//" + str(entry.resolve()).lstrip("/")
                deny.append(f"Edit({root}/**)" if entry.is_dir() else f"Edit({root})")
            settings = {"permissions": {"deny": deny}}
        else:
            settings = {"permissions": {"deny": [f"Edit({_abs_rule(repo)})"]}}
    else:
        allowed = implementer_wp.get("allowed_paths") or []
        rules = [f"Edit(//{str((repo / g).resolve()).lstrip('/')})" for g in allowed]
        rules.append(
            f"Edit({_abs_rule(ws / '05-implementation' / implementer_wp['id'])})"
        )
        settings = {"permissions": {"allow": rules}}
    claude = out_dir / f"{stem}.claude-settings.json"
    claude.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    return [claude]


def harness_section(
    ws: Path, repo: Path, files: list[Path], implementer_wp: dict | None, receipt: str
) -> str:
    claude = files[0]
    if implementer_wp is None:
        codex = (
            f"cd {ws} && codex --sandbox workspace-write --ask-for-approval on-request\n"
            "   (the sidecar is the writable workspace; the project repo outside it is not writable)"
        )
        scope = READ_ONLY_NOTE
    else:
        codex = (
            f"cd {repo} && codex --sandbox workspace-write --ask-for-approval on-request\n"
            f"   and add {ws / '05-implementation' / implementer_wp['id']} to "
            "`sandbox_workspace_write.writable_roots` in your Codex config"
        )
        allowed = implementer_wp.get("allowed_paths") or []
        scope = "Source edits are allowed only inside the approved WP boundary: " + (
            ", ".join(f"`{g}`" for g in allowed)
            if allowed
            else "NONE (the WP has no `allowed_paths`; it cannot be implemented until they are added and approved)"
        )
    return f"""## HARNESS GUARDRAILS (enforced outside the model)

{scope}

- **Claude Code:** start with `claude --settings {claude}` (permission rules generated for this session; `Edit` rules cover built-in file tools and recognised shell file commands; enable Claude Code sandboxing for full shell coverage).
- **Codex CLI:** `{codex}`.
- **Any other harness** (OpenCode, Pi, Antigravity, Cursor, Gemini CLI, Aider, Windsurf, custom): nothing stops an edit while the session runs unless you switch on the tool's own read-only, plan or sandbox mode, so rely on the guard below.
- **Every harness, at session end:** run `python3 {Path(__file__).resolve().parent / 'pipeline.py'} guard --workspace {ws} --receipt {receipt}`. Add `--harness <your harness> --model <your model>` so the session log says what produced this work. It fails (exit 4) if the source changed outside this session's permission; it also checks and archives the handoff, so run it last.
"""


def _paths(value) -> list[str]:
    """The path patterns in a record or receipt field, whatever else was put there."""
    return [g for g in value if isinstance(g, str) and g.strip()] if isinstance(value, list) else []


def _listed(patterns: list[str]) -> str:
    return ", ".join("`" + show(g, 120) + "`" for g in patterns[:20]) + (
        f" … and {len(patterns) - 20} more" if len(patterns) > 20 else ""
    )


def guard(
    ws: Path, receipt: dict, ledger: dict, state: dict
) -> tuple[list[str], list[str], dict]:
    """Compare the source captured at launch with the source now."""
    manifest_rel = receipt.get("source_capture_manifest")
    if not manifest_rel:
        return (
            [],
            [
                "receipt predates guard support (no source_capture_manifest); nothing to compare"
            ],
            {},
        )
    manifest = inside(ws, manifest_rel)
    if manifest is None or not manifest.is_file():
        return (
            [f"launch receipt names a source capture outside the record or missing ({show(manifest_rel)})"],
            [],
            {},
        )
    before = read_json(manifest)
    now = source_scan(repo_of(ws, state), state["project_id"], state["source_id"])
    changes = diff_source(before, now)
    touched = sorted(set(changes["added"] + changes["changed"] + changes["deleted"]))
    errors, warnings = [], []
    implementer = receipt.get("role") == "IMPLEMENTER" and receipt.get("stage") == "05"
    if implementer:
        wp = next(
            (
                w
                for w in ledger.get("work_packages", [])
                if isinstance(w, dict) and w.get("id") == receipt.get("work_package_id")
            ),
            {},
        )
        now_named = _paths(wp.get("allowed_paths"))
        # The boundary is the one the session was launched with. The record is a file the
        # session itself can write, so what it says now cannot widen what the owner approved.
        launched_with = "allowed_paths" in receipt
        allowed = _paths(receipt.get("allowed_paths")) if launched_with else now_named
        if launched_with and sorted(set(now_named)) != sorted(set(allowed)):
            errors.append(
                f"{show(receipt.get('work_package_id'))}: "
                + (
                    "its `allowed_paths` changed after this session was launched (the record now "
                    f"says {_listed(now_named)})"
                    if now_named
                    else "the work package no longer names `allowed_paths` (or is no longer in the record)"
                )
                + f". It was launched with {_listed(allowed)}, and the changes were checked against "
                "that. A boundary changes only with the owner's approval: put the package's paths "
                "back, or have the owner approve the new ones before another session starts."
            )
    if not touched:
        return errors, warnings, changes
    if implementer:
        if not allowed:
            listed = ", ".join(show(p, 120) for p in touched[:20]) + (
                f" … and {len(touched) - 20} more" if len(touched) > 20 else ""
            )
            if launched_with:
                # A receipt that records an empty boundary: nothing was open to this session.
                errors.append(
                    f"{show(receipt.get('work_package_id'))}: the launch receipt records no "
                    f"`allowed_paths`, so {len(touched)} changed path(s) are outside any approved "
                    "boundary: " + listed
                )
            else:
                # Launched by a version that still started a package without paths. The session
                # did what it was allowed to then; it is closed, and the owner is told what to do.
                warnings.append(
                    f"{show(receipt.get('work_package_id'))}: this session was launched before X-RAY "
                    f"required `allowed_paths`, so nothing checked where it edited. It changed "
                    f"{len(touched)} path(s): {listed}. Review them yourself (`git diff`). No further "
                    "stage 05 session starts for this package until it names its paths and the owner "
                    "approves it again."
                )
            return errors, warnings, changes
        outside = [
            p for p in touched if not any(fnmatch.fnmatch(p, g) for g in allowed)
        ]
        if outside:
            errors.append(
                f"changes outside the approved WP boundary {allowed}: "
                + ", ".join(show(p, 120) for p in outside[:20])
                + (f" … and {len(outside) - 20} more" if len(outside) > 20 else "")
            )
    else:
        errors.append(
            f"source changed during a {receipt.get('stage')} {receipt.get('role')} session that must not "
            f"edit source ({len(touched)} paths): "
            + ", ".join(show(p, 120) for p in touched[:20])
            + " — if these are your own concurrent edits, review and rebaseline with snapshot-source"
        )
    return errors, warnings, changes
