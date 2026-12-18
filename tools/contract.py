#!/usr/bin/env python3
"""V4 shared validation, source snapshots, and atomic local file helpers.
Never sends repository content to a remote service; SHA256 file content digests only.
"""

from __future__ import annotations
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import subprocess
import tempfile
import unicodedata
from datetime import datetime, timezone
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAGES = ["00A", "01", "00B", "02", "03", "04", "05", "06"]
STAGE_TRANSITIONS = list(zip(STAGES, STAGES[1:])) + [("06", "RELEASE")]
# LITE profile: 00B, 02 and 03 are folded into 00A, 01 and 04 (common/11_PROFILES_AND_CONTEXT_BUDGET.md).
LITE_EXTRA_TRANSITIONS = [("01", "04")]


# QUICK profile: one read-only X-Ray session (phases/QUICK_XRAY.md); it shares
# the LITE transitions so a project can be upgraded without rewriting records.
PROFILE_PATHS = {
    "FULL": STAGES,
    "LITE": ["00A", "01", "04", "05", "06"],
    "QUICK": ["01"],
}
# In-repo sidecar directory (``init --in-repo``). Always outside the source fingerprint.
XRAY_DIR = ".xray"


def allowed_transitions(profile: str = "FULL"):
    return STAGE_TRANSITIONS + (
        LITE_EXTRA_TRANSITIONS if profile in ("LITE", "QUICK") else []
    )


def in_repo(state: dict) -> bool:
    return state.get("sidecar_layout") == "IN_REPO"


def repo_of(ws, state: dict) -> pathlib.Path:
    """Local source root. An in-repo sidecar is portable: the repo is its parent."""
    if in_repo(state):
        return pathlib.Path(ws).resolve().parent
    return pathlib.Path(state["source_repo_path"])


def _own_sidecar(rel: str) -> bool:
    return rel == XRAY_DIR or rel.startswith(XRAY_DIR + "/")


STAGE_STATUS = ["NOT_STARTED", "IN_PROGRESS", "PARTIAL", "COMPLETE", "BLOCKED"]
GATE_STATUS = ["UNASSESSED", "PASS", "CONDITIONAL", "BLOCKED"]
INV_STATUS = ["NOT_STARTED", "IN_PROGRESS", "PARTIAL", "COMPLETED", "BLOCKED"]
SECRET_PATTERNS = [
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa*",
    "id_ed25519*",
    "*.kdbx",
    "*credentials*.json",
    "*secret*.json",
]
FS_EXCLUDE = {
    ".git",
    ".hg",
    ".svn",
    ".engineering",
    ".xray",
    "node_modules",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "target",
    "coverage",
    ".cache",
}


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def json_bytes(obj: Any) -> bytes:
    return (
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")


def atom_bytes(path: pathlib.Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        dirfd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dirfd)
        finally:
            os.close(dirfd)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def atom_json(path, obj):
    atom_bytes(path, json_bytes(obj))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


# The audited project is somebody else's directory, and so is its ``.git``. Git runs
# programs named in a repository's own configuration (a filesystem monitor on
# ``ls-files``/``status``, hooks and a signing program on ``commit``). X-RAY never
# needs them, so every Git call switches them off on the command line, which
# outranks the repository's configuration.
GIT = (
    "git",
    "-c",
    "core.fsmonitor=false",
    "-c",
    "core.hooksPath=/dev/null",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.pager=cat",
)


def git_command(*args) -> list[str]:
    """``git`` with the repository-supplied programs switched off, then ``args``."""
    return [*GIT, *[str(a) for a in args]]


def git(repo, *args):
    try:
        p = subprocess.run(
            git_command("-C", repo, *args), capture_output=True, timeout=30
        )
        return p.stdout if p.returncode == 0 else None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")


def safe_id(value) -> bool:
    """True when ``value`` can be one path component and nothing else.

    Identifiers read back from a record (run id, stage, investigation, work package)
    end up in file names. A record can arrive with a project somebody else wrote, so
    they are checked before any path is built from them.
    """
    return isinstance(value, str) and bool(SAFE_ID.fullmatch(value)) and ".." not in value


def safe_component(value, fallback="unnamed") -> str:
    """``value`` reduced to one harmless path component."""
    text = re.sub(r"[^A-Za-z0-9._-]", "_", str(value or ""))[:120].strip(".")
    return text if safe_id(text) else fallback


def inside(root, rel):
    """``root / rel`` resolved, or None when it leaves ``root`` (``..``, absolute path, symlink)."""
    try:
        root = pathlib.Path(root).resolve()
        target = (root / str(rel)).resolve()
    except (OSError, ValueError, TypeError):
        return None
    return target if target == root or target.is_relative_to(root) else None


def show(value, limit: int = 240) -> str:
    """Project-controlled text made safe to place in a prompt or a Markdown report.

    File names and matched source lines come from the audited project. A name that
    holds a line break could otherwise add its own heading or instruction to the file a
    stage session is told to follow. The result is always one line: control and
    invisible formatting characters are shown escaped, a backtick becomes an
    apostrophe so the text cannot close the code span it is quoted in.
    """
    out = []
    for ch in str(value):
        if ch == "`":
            out.append("'")
        elif unicodedata.category(ch) in ("Cc", "Cf", "Zl", "Zp", "Cs", "Co", "Cn"):
            out.append(ch.encode("unicode_escape").decode("ascii"))
        else:
            out.append(ch)
    text = "".join(out)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def gt(repo, *args):
    res = git(repo, *args)
    return res.decode("utf-8", "replace").strip() if res is not None else None


def is_sensitive(rel):
    return any(
        fnmatch.fnmatch(part.lower(), g)
        for part in pathlib.PurePosixPath(rel).parts
        for g in SECRET_PATTERNS
    )


def source_capture_id(manifest: dict) -> str:
    """Capture identity includes source context. Fingerprint remains content-only.
    Distinct commit/branch/mode captures with identical content must coexist.
    """
    fields = (
        "version",
        "project_id",
        "source_id",
        "repo_local_path",
        "mode",
        "branch",
        "commit",
        "fingerprint",
    )
    return sha_bytes(
        json.dumps(
            {k: manifest.get(k) for k in fields}, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    )


def source_scan(
    repo: pathlib.Path,
    project_id: str,
    source_id: str,
    _depth: int = 0,
    local_label: str | None = None,
):
    """Hash the *local* Git worktree or a non-Git tree, including nested Git submodules.
    Sensitive/ignored locations remain intentionally out of scope, and unavailable
    source/submodule content is an explicit ERROR rather than a false empty snapshot.
    """
    repo = repo.resolve(strict=False)
    if not repo.is_dir():
        raise RuntimeError(f"SOURCE_MISSING: source directory is absent: {repo}")
    if not os.access(repo, os.R_OK | os.X_OK):
        raise RuntimeError(f"SOURCE_UNREADABLE: source directory inaccessible: {repo}")
    if _depth > 6:
        raise RuntimeError("SUBMODULE_DEPTH_UNSUPPORTED: nesting exceeds 6")
    head = gt(repo, "rev-parse", "HEAD")
    branch = gt(repo, "branch", "--show-current")
    raw = (
        git(repo, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
        if head
        else None
    )
    mode = "GIT_WORKTREE" if raw is not None else "FILESYSTEM_SNAPSHOT"
    gitlinks = {}
    if raw is not None:
        names = set(os.fsdecode(item) for item in raw.split(b"\0") if item)
        staged = git(repo, "ls-files", "--stage", "-z")
        if staged is None:
            raise RuntimeError(f"GIT_INDEX_UNAVAILABLE: cannot read index at {repo}")
        for item in staged.split(b"\0"):
            if not item or b"\t" not in item:
                continue
            meta, path = item.split(b"\t", 1)
            fields = meta.split()
            if len(fields) >= 2 and fields[0] == b"160000":
                gitlinks[os.fsdecode(path)] = fields[1].decode("ascii", "replace")
        names.update(gitlinks)
        names = {n for n in names if not _own_sidecar(n)}
    else:
        names = set()
        walk_errors = []
        for base, dirs, files in os.walk(
            repo, followlinks=False, onerror=lambda e: walk_errors.append(str(e))
        ):
            dirs[:] = sorted(
                d
                for d in dirs
                if d not in FS_EXCLUDE and not d.endswith(".engineering")
            )
            bp = pathlib.Path(base)
            for f in files:
                names.add((bp / f).relative_to(repo).as_posix())
            for d in dirs:
                if (bp / d).is_symlink():
                    names.add((bp / d).relative_to(repo).as_posix())
        if walk_errors:
            raise RuntimeError("SOURCE_UNREADABLE: " + ("; ".join(walk_errors[:4])))
    entries = []
    excluded = 0
    unreadable = []
    submodules = []
    for rel in sorted(names):
        path = repo / rel
        if is_sensitive(rel):
            excluded += 1
            continue
        try:
            if rel in gitlinks:
                # A gitlink is a separate worktree. The superproject SHA alone cannot
                # prove what its checked-out content contains.
                if not path.is_dir():
                    raise RuntimeError(
                        f"SUBMODULE_MISSING: {rel}; initialize or explicitly exclude and record scope"
                    )
                sub_head = gt(path, "rev-parse", "HEAD")
                if not sub_head or not (path / ".git").exists():
                    raise RuntimeError(
                        f"SUBMODULE_UNAVAILABLE: {rel}; initialize submodule before taking a complete baseline"
                    )
                sub = source_scan(path, project_id, source_id, _depth + 1)
                descriptor = {
                    "path": rel,
                    "gitlink_commit": gitlinks[rel],
                    "checked_out_commit": sub_head,
                    "fingerprint": sub["fingerprint"],
                    "capture_id": sub["capture_id"],
                    "file_count": len(sub["files"]),
                    "mode": sub["mode"],
                }
                submodules.append(descriptor)
                hashval = sha_bytes(
                    json.dumps(
                        descriptor, sort_keys=True, separators=(",", ":")
                    ).encode("utf-8")
                )
                entries.append(
                    {"path": rel, "type": "submodule", "sha256": hashval, "bytes": 0}
                )
                for item in sub["files"]:
                    nested = dict(item)
                    nested["path"] = rel + "/" + item["path"]
                    entries.append(nested)
                excluded += sub["excluded_sensitive_count"]
                unreadable.extend(
                    {"path": rel + "/" + x["path"], "error": x["error"]}
                    for x in sub["unreadable"]
                )
                continue
            if not path.is_file() and not path.is_symlink():
                # Deletion of a tracked regular file is a legitimate local worktree state.
                # Omitting it changes the fingerprint relative to the recorded baseline.
                continue
            if path.is_symlink():
                val = os.readlink(path).encode("utf-8", "surrogateescape")
                typ = "symlink"
                content_hash = sha_bytes(val)
                size = len(val)
            else:
                typ = "file"
                content_hash = sha_file(path)
                size = path.stat().st_size
            entries.append(
                {
                    "path": rel.replace("\\", "/"),
                    "type": typ,
                    "sha256": content_hash,
                    "bytes": size,
                }
            )
        except (OSError, ValueError) as exc:
            unreadable.append({"path": rel, "error": type(exc).__name__})
    if unreadable:
        raise RuntimeError(
            f"SOURCE_INCOMPLETE: {len(unreadable)} unreadable/missing items: {unreadable[:4]}"
        )
    payload = {
        "version": "4.0",
        "project_id": project_id,
        "source_id": source_id,
        "mode": mode,
        # An in-repo sidecar must validate on any machine: record a stable label.
        "repo_local_path": local_label
        or (
            "."
            if _depth == 0 and (repo / XRAY_DIR / "state/project-state.json").is_file()
            else str(repo)
        ),
        "branch": branch,
        "commit": head,
        "files": entries,
        "submodules": submodules,
        "excluded_sensitive_count": excluded,
        "unreadable": unreadable,
        "scope_note": "Local source including tracked staged/unstaged and nonignored untracked files; nested Git submodule contents hashed. Sensitive and Git-ignored paths excluded.",
    }
    payload["fingerprint"] = sha_bytes(
        json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )
    payload["capture_id"] = source_capture_id(payload)
    if mode == "GIT_WORKTREE":
        status = git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all")
        if status is None:
            raise RuntimeError(f"GIT_STATUS_UNAVAILABLE: {repo}")
        payload["worktree_status"] = {
            "status_entries": len([x for x in status.split(b"\0") if x]),
            "has_uncommitted_changes": bool(status),
        }
    else:
        payload["worktree_status"] = {
            "status_entries": None,
            "has_uncommitted_changes": None,
        }
    return payload


def source_id_for(repo: pathlib.Path):
    return sha_bytes(str(repo.resolve()).encode())[:24]


def diff_source(baseline, current):
    left = {x["path"]: (x["type"], x["sha256"]) for x in baseline.get("files", [])}
    right = {x["path"]: (x["type"], x["sha256"]) for x in current.get("files", [])}
    return {
        "added": sorted(right.keys() - left.keys()),
        "deleted": sorted(left.keys() - right.keys()),
        "changed": sorted(k for k in right.keys() & left.keys() if right[k] != left[k]),
    }


CLOSED_FINDING_STATUSES = ("REFUTED", "VERIFIED_RESOLVED")


def ref_path(ref):
    """Repository path named by a source reference: `file:a/b.py#L3`, `a/b.py:7-19` or `a/b.py`."""
    if not isinstance(ref, str):
        return None
    path = ref.removeprefix("file:").split("#")[0]
    path = re.sub(r":\d+(?:[-,:]\d+)*$", "", path).strip()
    return path or None


def _cites(record, paths):
    raw = record.get("source_paths") or [
        p for p in (ref_path(r) for r in record.get("source_refs") or []) if p
    ]
    return any(any(fnmatch.fnmatch(p, g) or p == g for p in paths) for g in raw)


def impacts(ws, changed, ledger, manifest=None):
    paths = set(changed["added"] + changed["changed"] + changed["deleted"])
    ev = []
    inv = []
    started = []
    for x in ledger.get("evidence", []):
        if _cites(x, paths):
            ev.append(x["id"])
    if manifest:
        for x in manifest.get("investigations", []):
            if any(
                any(fnmatch.fnmatch(p, g) for p in paths)
                for g in x.get("path_globs", [])
            ):
                inv.append(x["id"])
                # An investigation nobody has begun has nothing written that could be out of date.
                if x.get("status") != "NOT_STARTED":
                    started.append(x["id"])
    hit = set(ev)
    fnd = []
    for x in ledger.get("findings", []):
        if x.get("status") in CLOSED_FINDING_STATUSES:
            continue
        if hit.intersection(x.get("evidence_ids") or []) or _cites(x, paths):
            fnd.append(x["id"])
    return {
        "affected_evidence_ids": sorted(set(ev)),
        "affected_finding_ids": sorted(set(fnd)),
        "affected_investigation_ids": sorted(set(inv)),
        "affected_started_investigation_ids": sorted(set(started)),
        "unmapped_change_count": len(paths) if not ev and not inv else None,
        "note": "Path associations indicate possible staleness; absent associations cannot prove evidence unaffected.",
    }


def schema_errors(obj, filename):
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        return [
            "VALIDATION_UNAVAILABLE: jsonschema>=4.21 is REQUIRED. Run `xray setup` once (it creates a private environment; nothing is installed system-wide)"
        ]
    try:
        schema = read_json(ROOT / "schemas" / filename)
    except (OSError, ValueError) as e:
        return [f"schema read error {filename}: {e}"]
    try:
        return [
            f"{list(e.absolute_path)}: {e.message}"
            for e in Draft202012Validator(
                schema, format_checker=FormatChecker()
            ).iter_errors(obj)
        ]
    except Exception as exc:
        return [f"validator exception: {type(exc).__name__}: {exc}"]


def cycles(mapping, kind):
    errors = []
    seen = set()
    active = []

    def visit(node):
        if node in active:
            errors.append(
                f"{kind} dependency cycle: "
                + " -> ".join(active[active.index(node) :] + [node])
            )
            return
        if node in seen:
            return
        active.append(node)
        for dep in mapping.get(node, []):
            if dep not in mapping:
                errors.append(f"{kind} {node}: missing dependency {dep}")
            else:
                visit(dep)
        active.pop()
        seen.add(node)

    for k in mapping:
        visit(k)
    return errors


def verify_manifest(ws, manifest):
    errors = []
    invs = manifest.get("investigations", [])
    ids = [x.get("id") for x in invs if isinstance(x, dict)]
    if len(ids) != len(set(ids)):
        errors.append("duplicate investigation IDs")
    errors.extend(
        cycles(
            {
                x["id"]: x.get("depends_on", [])
                for x in invs
                if isinstance(x, dict) and "id" in x
            },
            "INV",
        )
    )
    return errors


def verify_ledger(ledger, transitions=None):
    transitions = transitions or STAGE_TRANSITIONS
    errors = []
    groups = [
        "nodes",
        "relationships",
        "flows",
        "requirements",
        "decisions",
        "evidence",
        "investigations",
        "findings",
        "work_packages",
        "verifications",
        "gates",
        "unknowns",
    ]
    indices = {
        group: {x.get("id") for x in ledger.get(group, []) if isinstance(x, dict)}
        for group in groups
    }
    ids = [
        (g, x.get("id"))
        for g in groups
        for x in ledger.get(g, [])
        if isinstance(x, dict)
    ]
    if len(ids) != len({x[1] for x in ids}):
        errors.append("duplicate canonical IDs")
    nodes = indices["nodes"]
    edges = indices["relationships"]
    for x in ledger.get("nodes", []):
        if x.get("parent_id") and x["parent_id"] not in nodes:
            errors.append(f'{x["id"]}: missing parent {x["parent_id"]}')
    for x in ledger.get("relationships", []):
        for k in ["source_id", "target_id"]:
            if x.get(k) not in nodes:
                errors.append(f'{x.get("id")}: invalid {k} {x.get(k)}')
    for x in ledger.get("flows", []):
        if x.get("entrypoint_id") and x["entrypoint_id"] not in nodes:
            errors.append(f'{x["id"]}: unknown entrypoint')
        for st in x.get("steps", []):
            if st.get("node_id") not in nodes:
                errors.append(f'{x["id"]}: invalid step node {st.get("node_id")}')
            if st.get("edge_id") and st["edge_id"] not in edges:
                errors.append(f'{x["id"]}: invalid step edge {st["edge_id"]}')
    ref_fields = {
        "evidence_ids": "evidence",
        "requirement_ids": "requirements",
        "related_requirement_ids": "requirements",
        "related_node_ids": "nodes",
        "scope_node_ids": "nodes",
        "node_ids": "nodes",
        "finding_ids": "findings",
        "work_package_ids": "work_packages",
        "related_flow_ids": "flows",
        "flow_ids": "flows",
        "affected_flows": "flows",
        "depends_on": None,
    }
    for g in groups:
        for x in ledger.get(g, []):
            for field, target in ref_fields.items():
                if field not in x or (
                    field == "depends_on"
                    and g not in ["work_packages", "investigations"]
                ):
                    continue
                refs = x.get(field, [])
                if not isinstance(refs, list):
                    continue
                tidx = indices[g if field == "depends_on" else target]
                for ref in refs:
                    if ref not in tidx:
                        errors.append(f'{x.get("id")}: {field} target missing: {ref}')
    for g in ["requirements", "decisions"]:
        chains = {
            x["id"]: x.get("superseded_by") for x in ledger.get(g, []) if "id" in x
        }
        for source, target in chains.items():
            if target and target not in chains:
                errors.append(
                    f"{g} {source}: superseded_by {target} missing or wrong type"
                )
            if (
                target
                and next((x for x in ledger[g] if x.get("id") == source), {}).get(
                    "status"
                )
                != "SUPERSEDED"
            ):
                errors.append(
                    f"{g} {source}: superseded_by set but status is not SUPERSEDED"
                )
        errors.extend(
            cycles(
                {k: ([v] if v else []) for k, v in chains.items()}, f"{g} supersession"
            )
        )
    for g in ["requirements", "decisions"]:
        for x in ledger.get(g, []):
            if x.get("status") == "ACCEPTED" and not x.get("approved_by"):
                errors.append(f'{x.get("id")}: owner approval ref missing')
    errors.extend(
        cycles(
            {
                x["id"]: x.get("depends_on", [])
                for x in ledger.get("work_packages", [])
                if "id" in x
            },
            "WP",
        )
    )
    errors.extend(
        cycles(
            {
                x["id"]: x.get("depends_on", [])
                for x in ledger.get("investigations", [])
                if "id" in x
            },
            "INV",
        )
    )
    for x in ledger.get("coverage", []):
        for ref in x.get("evidence_ids", []):
            if ref not in indices["evidence"]:
                errors.append(f'coverage {x.get("scope_id")}: unknown evidence {ref}')
    for x in ledger.get("work_packages", []):
        if x.get("status") in ["APPROVED", "IN_PROGRESS", "DONE"] and not x.get(
            "approved_by"
        ):
            errors.append(f'{x["id"]}: approved WP missing approval ref')
    for x in ledger.get("gates", []):
        pair = (x.get("from_stage"), x.get("to_stage"))
        if pair not in transitions:
            errors.append(f'{x.get("id")}: invalid stage transition {pair}')
    return errors


def verify_source_baseline(ws, state, ledger):
    """Verify saved capture context and file content without opening source secrets."""
    errors = []
    cb = state.get("code_baseline", {})
    try:
        mf = (ws / cb["manifest_path"]).resolve()
        if not mf.is_relative_to(ws.resolve()):
            return ["source manifest escapes workspace"]
        stored = read_json(mf)
        if not isinstance(stored, dict):
            return ["saved source manifest root must be an object"]
        for field, actual in [
            ("project_id", state.get("project_id")),
            ("source_id", state.get("source_id")),
            ("fingerprint", cb.get("fingerprint")),
        ]:
            if stored.get(field) != actual:
                errors.append("saved source manifest " + field + " mismatch")
        entries = stored.get("files", [])
        if not isinstance(entries, list):
            return errors + ["saved source manifest files must be an array"]
        for item in entries:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("path"), str)
                or not isinstance(item.get("sha256"), str)
            ):
                return errors + ["saved source manifest invalid files entry"]
        computed = sha_bytes(
            json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
        if computed != cb.get("fingerprint"):
            errors.append("saved source manifest fingerprint invalid")
        for field in ("commit", "branch", "mode"):
            if stored.get(field) != cb.get(field):
                errors.append(f"saved source manifest {field} mismatch")
        if stored.get("capture_id") is not None:
            if source_capture_id(stored) != stored.get("capture_id"):
                errors.append("saved source manifest capture_id invalid")
            if stored.get("capture_id") != cb.get("capture_id"):
                errors.append("saved source manifest capture_id mismatch")
        elif cb.get("capture_id") is not None:
            errors.append("saved source manifest missing capture_id")
    except (ValueError, OSError, TypeError, KeyError, AttributeError) as exc:
        errors.append("saved source manifest unreadable or malformed: " + str(exc))
    return errors


def snapshot_integrity(ws, state, ledger):
    errors = []
    ib = state.get("intent_baseline", {})
    if ib.get("version") is None:
        return errors
    if ib.get("approval_state") != ledger.get("intent_baseline", {}).get(
        "approval_state"
    ):
        errors.append("state/ledger intent approval_state mismatch")
    if ib.get("version") != ledger.get("intent_baseline", {}).get("version"):
        errors.append("state/ledger intent version mismatch")
    snaprel = ib.get("snapshot_path")
    if not isinstance(snaprel, str):
        return ["snapshot path missing"]
    snap = (ws / snaprel).resolve()
    if not snap.is_relative_to(ws.resolve()):
        return ["snapshot escapes workspace"]
    if not snap.is_dir():
        return ["snapshot directory missing"]
    mf = snap / "manifest.json"
    if not mf.is_file():
        return ["snapshot manifest missing"]
    if sha_file(mf) != ib.get("sha256_manifest"):
        errors.append("snapshot manifest SHA changed")
    try:
        meta = read_json(mf)
    except (ValueError, OSError):
        return errors + ["snapshot manifest malformed"]
    if not isinstance(meta, dict):
        return errors + ["snapshot manifest root must be an object"]
    if not isinstance(meta.get("files"), list):
        return errors + ["snapshot manifest files must be an array"]
    for item in meta["files"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or not item["path"]
            or not isinstance(item.get("sha256"), str)
            or not re.fullmatch("[0-9a-f]{64}", item["sha256"])
        ):
            return errors + [
                "snapshot manifest files entry invalid (path/sha256 types)"
            ]
    if meta.get("project_id") != state.get("project_id"):
        errors.append("snapshot project_id mismatch")
    if meta.get("source_id") != state.get("source_id"):
        errors.append("snapshot source_id mismatch")
    if meta.get("version") != ib.get("version"):
        errors.append("snapshot intent version mismatch")
    if meta.get("approval_state") != ib.get("approval_state"):
        errors.append("snapshot approval_state mismatch")
    expected = {
        x.get("path"): x.get("sha256")
        for x in meta.get("files", [])
        if isinstance(x, dict)
    }
    actual = {
        str(p.relative_to(snap))
        for p in snap.rglob("*")
        if p.is_file() or p.is_symlink()
    } - {"manifest.json"}
    symlinks = sorted(
        str(p.relative_to(snap)) for p in snap.rglob("*") if p.is_symlink()
    )
    if symlinks:
        errors.append("snapshot contains forbidden symlink(s): " + str(symlinks))
    if actual != set(expected):
        errors.append(
            f"snapshot file-set mismatch added={sorted(actual-set(expected))} removed={sorted(set(expected)-actual)}"
        )
    for path, digest in expected.items():
        raw = snap / path
        pp = raw.resolve()
        if (
            raw.is_symlink()
            or not pp.is_relative_to(snap)
            or not pp.is_file()
            or any(x.is_symlink() for x in [raw, *raw.parents] if x != snap)
        ):
            errors.append("invalid snapshot document " + str(path))
            continue
        if sha_file(pp) != digest:
            errors.append("snapshot document hash changed " + str(path))
    return errors
