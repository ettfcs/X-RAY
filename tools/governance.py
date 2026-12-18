#!/usr/bin/env python3
"""Owner approvals, writer lock and release-readiness rules.

Approvals are appended to ``state/approvals.jsonl`` as a hash chain. Ledger and
state fields that grant authority (gate PASS/CONDITIONAL, approved WPs, accepted
requirements/decisions, accepted risks, APPROVED intent) must point at the
*newest* approval for that target in this project's chain, and the approval
pins the exact content that was approved (record digests, WP brief, product
documents, gate blockers, risk expiry) when ``approval_enforcement: ENFORCED``.

Assurance levels:

- ``ATTESTED_TTY``: a person typed the target IDs at an interactive terminal that
  did not carry a known coding-agent marker. Tamper-evident, not tamper-proof.
- ``SIGNED_SSH``: the record hash is signed with ``ssh-keygen -Y sign``. The
  signing key's fingerprint is stored in the record and pinned on first use;
  a key added later to the allowed-signers file is rejected.
"""

from __future__ import annotations

import contextlib
import datetime as dt
try:
    import fcntl
except ImportError:  # Windows: no flock(2); fall back to msvcrt byte-range locks
    fcntl = None
    import msvcrt
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from contract import atom_bytes, read_json, sha_bytes, sha_file, utc

APPROVAL_LOG = "state/approvals.jsonl"
LOCK_PATH = "state/writer.lock"
SIGN_NAMESPACE = "usep-approval"
GENESIS = "0" * 64
APPROVAL_KINDS = (
    "GATE",
    "WORK_PACKAGE",
    "RISK_ACCEPTANCE",
    "REQUIREMENT",
    "DECISION",
    "INTENT",
)
# Environment markers set by common coding agents. A heuristic, not a security boundary.
# CODEX_SANDBOX* are set only for commands Codex runs in its sandbox; CODEX_THREAD_ID is
# set for every command run in a Codex conversation, sandboxed or not. AI_AGENT is the
# shared marker several agents set for the commands they run (Pi and OpenCode among
# them); PI_CODING_AGENT and OPENCODE are those two tools' own.
AGENT_ENV_MARKERS = (
    "CLAUDECODE",
    "CLAUDE_CODE_ENTRYPOINT",
    "CODEX_SANDBOX",
    "CODEX_SANDBOX_NETWORK_DISABLED",
    "CODEX_THREAD_ID",
    "GEMINI_CLI",
    "CURSOR_AGENT",
    "AI_AGENT",
    "PI_CODING_AGENT",
    "OPENCODE",
)
OPEN_FINDING_EXCLUDED = {"VERIFIED_RESOLVED", "REFUTED", "ACCEPTED_RISK"}
RELEASE_BLOCKING_SEVERITIES = {"P0", "P1"}
# Fields that change through normal workflow without changing what was approved.
CONTENT_EXCLUDE = {
    "status",
    "approved_by",
    "approved_at",
    "risk_acceptance",
    "base_commit",
    "target_commit",
}
APR_REF = re.compile(r"^APR-\d{4,}$")
KEY_TYPE = re.compile(r"^(ssh-|ecdsa-|sk-)")

POLICY_DEFAULTS = {
    "profile": "FULL",
    "approval_enforcement": "LEGACY",
    "approval_signing": {"mode": "NONE"},
}


class GovernanceError(RuntimeError):
    pass


# --------------------------------------------------------------------------- policy


def load_policy(ws: Path) -> dict:
    path = ws / "state/project-policy.json"
    try:
        policy = read_json(path)
    except (OSError, ValueError):
        policy = {}
    merged = dict(POLICY_DEFAULTS)
    merged.update(policy if isinstance(policy, dict) else {})
    return merged


def enforced(policy: dict) -> bool:
    return policy.get("approval_enforcement") == "ENFORCED"


def signing_mode(policy: dict) -> str:
    return (policy.get("approval_signing") or {}).get("mode", "NONE")


# --------------------------------------------------------------------------- writer lock


def _lock(fd: int, exclusive: bool = True) -> None:
    """Non-blocking advisory lock; raises BlockingIOError when another process holds it."""
    if fcntl is not None:
        fcntl.flock(fd, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        return
    # Lock one byte far past any payload so the holder record stays readable.
    os.lseek(fd, 1 << 30, os.SEEK_SET)
    try:
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except OSError:
        raise BlockingIOError from None


def _unlock(fd: int) -> None:
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_UN)
        return
    os.lseek(fd, 1 << 30, os.SEEK_SET)
    with contextlib.suppress(OSError):
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)


def _read_holder(fd: int) -> bytes:
    os.lseek(fd, 0, os.SEEK_SET)
    return os.read(fd, 4096)


def _write_holder(fd: int, payload: bytes) -> None:
    os.ftruncate(fd, 0)
    os.lseek(fd, 0, os.SEEK_SET)
    os.write(fd, payload)

_HELD: dict[str, list] = {}


@contextlib.contextmanager
def writer_lock(ws: Path, command: str):
    """Exclusive, re-entrant (per process) sidecar writer lock using flock(2).

    The kernel releases the lock when the holder dies, so there is no stale-lock
    takeover race. It serialises CLI writers only; hand edits are what the
    approval chain and ``check`` detect.
    """
    state_dir = ws / "state"
    if not state_dir.is_dir():
        raise GovernanceError(f"Project state not found under {ws}. Run init first.")
    path = ws / LOCK_PATH
    key = str(path.resolve())
    if key in _HELD:
        _HELD[key][1] += 1
        try:
            yield
        finally:
            _HELD[key][1] -= 1
        return
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        _lock(fd)
    except BlockingIOError:
        try:
            holder = json.loads(_read_holder(fd).decode() or "{}")
        except ValueError:
            holder = {}
        os.close(fd)
        raise GovernanceError(
            "WRITER_LOCKED: another writer holds the sidecar "
            f"({holder.get('command', '?')} pid={holder.get('pid', '?')} host={holder.get('host', '?')} "
            f"since {holder.get('started_at', '?')}). Wait for it to finish."
        ) from None
    payload = json.dumps(
        {
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "command": command,
            "started_at": utc(),
        }
    ).encode()
    _write_holder(fd, payload)
    _HELD[key] = [fd, 1]
    try:
        yield
    finally:
        _HELD.pop(key, None)
        with contextlib.suppress(OSError):
            os.ftruncate(fd, 0)
        _unlock(fd)
        os.close(fd)


def writer_active(ws: Path) -> bool:
    path = ws / LOCK_PATH
    if not path.exists() or str(path.resolve()) in _HELD:
        return False
    fd = os.open(path, os.O_RDONLY if fcntl is not None else os.O_RDWR)
    try:
        _lock(fd, exclusive=False)
        _unlock(fd)
        return False
    except BlockingIOError:
        return True
    finally:
        os.close(fd)


# --------------------------------------------------------------------------- digests


def _canonical(obj) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()


def record_hash(record: dict) -> str:
    return sha_bytes(
        _canonical({k: v for k, v in record.items() if k not in ("hash", "signature")})
    )


def content_digest(record: dict) -> str:
    """Digest of what was approved, ignoring workflow-only fields."""
    return sha_bytes(
        _canonical({k: v for k, v in record.items() if k not in CONTENT_EXCLUDE})
    )


def documents_digest(pairs) -> str:
    return sha_bytes(_canonical(sorted([str(p), str(s)] for p, s in pairs)))


def product_truth_pairs(ws: Path) -> list[tuple[str, str]]:
    """Same selection as freeze-intent: product documents outside accepted-baselines."""
    src = ws / "00-product-truth"
    if not src.is_dir():
        return []
    return [
        (p.relative_to(src).as_posix(), sha_file(p))
        for p in sorted(src.rglob("*"))
        if p.is_file() and "accepted-baselines" not in p.relative_to(src).parts
    ]


# --------------------------------------------------------------------------- approval log


def read_approvals(ws: Path) -> tuple[list[dict], list[str]]:
    path = ws / APPROVAL_LOG
    if not path.exists():
        return [], []
    records, errors = [], []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError as exc:
            errors.append(f"approvals line {number}: invalid JSON ({exc})")
            continue
        if not isinstance(item, dict):
            errors.append(f"approvals line {number}: record must be an object")
            continue
        records.append(item)
    return records, errors


def _signers_path(policy: dict, ws: Path) -> Path | None:
    signers = (policy.get("approval_signing") or {}).get("allowed_signers_path")
    if not signers:
        return None
    path = Path(signers)
    return path if path.is_absolute() else ws / path


def _key_fingerprint(key_text: str) -> str | None:
    with tempfile.NamedTemporaryFile("w", suffix=".pub", delete=False) as handle:
        handle.write(key_text.strip() + "\n")
        name = handle.name
    try:
        proc = subprocess.run(
            ["ssh-keygen", "-l", "-f", name], capture_output=True, text=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return None
    finally:
        os.unlink(name)
    parts = proc.stdout.split()
    return parts[1] if proc.returncode == 0 and len(parts) > 1 else None


def _signer_lines(path: Path, principal: str) -> list[tuple[str, str]]:
    """(original line, key fingerprint) for allowed-signers entries of principal."""
    out = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            tokens = shlex.split(line)
        except ValueError:
            continue
        if not tokens or principal not in tokens[0].split(","):
            continue
        index = next((i for i, t in enumerate(tokens) if KEY_TYPE.match(t)), None)
        if index is None or index + 1 >= len(tokens):
            continue
        fingerprint = _key_fingerprint(tokens[index] + " " + tokens[index + 1])
        if fingerprint:
            out.append((line, fingerprint))
    return out


def _ssh_verify(record: dict, policy: dict, ws: Path) -> str | None:
    signers = _signers_path(policy, ws)
    if not signers:
        return "policy approval_signing.allowed_signers_path missing"
    principal = record.get("signer_principal")
    if not principal or principal != (policy.get("approval_signing") or {}).get(
        "principal"
    ):
        return "signer principal does not match policy principal"
    fingerprint = record.get("signer_fingerprint")
    lines = [
        line for line, fp in _signer_lines(signers, principal) if fp == fingerprint
    ]
    if not fingerprint or not lines:
        return "signing key is not in the allowed signers file"
    with tempfile.TemporaryDirectory() as tmp:
        only = Path(tmp) / "allowed"
        only.write_text(lines[0] + "\n", encoding="utf-8")
        sig = Path(tmp) / "sig"
        sig.write_text(record.get("signature") or "", encoding="utf-8")
        try:
            proc = subprocess.run(
                [
                    "ssh-keygen",
                    "-Y",
                    "verify",
                    "-f",
                    str(only),
                    "-I",
                    principal,
                    "-n",
                    SIGN_NAMESPACE,
                    "-s",
                    str(sig),
                ],
                input=str(record.get("hash", "")).encode(),
                capture_output=True,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return f"ssh-keygen verify unavailable: {exc}"
    return None if proc.returncode == 0 else "ssh signature verification failed"


def verify_chain(ws: Path, policy: dict, project_id: str | None = None) -> list[str]:
    records, errors = read_approvals(ws)
    prev = GENESIS
    signed_seen = False
    anchor = None
    for index, rec in enumerate(records, 1):
        label = rec.get("id", f"#{index}")
        if rec.get("seq") != index or rec.get("id") != f"APR-{index:04d}":
            errors.append(f"{label}: sequence/id break (expected APR-{index:04d})")
        if rec.get("prev_hash") != prev:
            errors.append(f"{label}: prev_hash does not chain to previous record")
        if rec.get("kind") not in APPROVAL_KINDS:
            errors.append(f"{label}: unknown kind {rec.get('kind')}")
        targets = rec.get("target_ids")
        if (
            not isinstance(targets, list)
            or not targets
            or not all(isinstance(t, str) for t in targets)
        ):
            errors.append(f"{label}: target_ids must be a non-empty list of strings")
        if not isinstance(rec.get("decision"), dict):
            errors.append(f"{label}: decision must be an object")
        if project_id is not None and rec.get("project_id") != project_id:
            errors.append(
                f"{label}: approval belongs to project {rec.get('project_id')!r}, not {project_id!r}"
            )
        if record_hash(rec) != rec.get("hash"):
            errors.append(f"{label}: hash mismatch (record edited after approval)")
        if rec.get("assurance") == "SIGNED_SSH":
            problem = _ssh_verify(rec, policy, ws)
            if problem:
                errors.append(f"{label}: {problem}")
            anchor = anchor or rec.get("signer_fingerprint")
            if rec.get("signer_fingerprint") != anchor:
                errors.append(
                    f"{label}: signing key changed from the first signed approval ({anchor})"
                )
            signed_seen = True
        elif signed_seen:
            errors.append(f"{label}: unsigned approval after signed approvals")
        prev = rec.get("hash", prev)
    if (
        records
        and not enforced(policy)
        and any(r.get("policy_enforcement") == "ENFORCED" for r in records)
    ):
        errors.append(
            "policy downgrade: approvals were recorded under ENFORCED but policy now says LEGACY"
        )
    if signed_seen and signing_mode(policy) != "SSH":
        errors.append(
            "policy downgrade: signed approvals exist but policy approval_signing.mode is not SSH"
        )
    return errors


def signing_warnings(ws: Path, policy: dict) -> list[str]:
    if signing_mode(policy) != "SSH":
        return []
    path = _signers_path(policy, ws)
    if not path:
        return []
    weak = [p for p in (path, path.parent) if p.exists() and os.access(p, os.W_OK)]
    if path.resolve().is_relative_to(ws.resolve()):
        weak.append(path)
    if weak:
        return [
            f"SIGNING TRUST ROOT WEAK: {path} (or its folder) is writable by this account or inside the "
            "sidecar; an agent running as you could add keys before the first signed approval. Keep it "
            "outside the sidecar and root-owned (sudo chown root, chmod 644)."
        ]
    return []


def approvals_by_id(ws: Path) -> dict[str, dict]:
    return {r.get("id"): r for r in read_approvals(ws)[0]}


def newest_approvals(ws: Path) -> tuple[dict, dict, dict]:
    """Newest approval per (kind, target), per gate transition and per gate from-stage."""
    by_target, by_pair, by_stage = {}, {}, {}
    for rec in read_approvals(ws)[0]:
        decision = rec.get("decision") if isinstance(rec.get("decision"), dict) else {}
        targets = (
            rec.get("target_ids") if isinstance(rec.get("target_ids"), list) else []
        )
        for target in targets:
            by_target[(rec.get("kind"), target)] = rec
        if rec.get("kind") == "GATE":
            by_pair[(decision.get("from_stage"), decision.get("to_stage"))] = rec
            by_stage[decision.get("from_stage")] = rec
    return by_target, by_pair, by_stage


def ensure_human(targets: list[str], *, stdin=None) -> None:
    stdin = stdin or sys.stdin
    markers = [m for m in AGENT_ENV_MARKERS if os.environ.get(m)]
    if markers:
        raise GovernanceError(
            "APPROVAL_REFUSED: running inside a coding-agent environment "
            f"({', '.join(markers)}). Owner approvals must be typed by the owner in their own terminal."
        )
    if not stdin.isatty():
        raise GovernanceError(
            "APPROVAL_REFUSED: approvals require an interactive terminal (stdin is not a TTY)"
        )
    expected = " ".join(targets)
    print(f"Type exactly '{expected}' to approve, anything else cancels:")
    typed = stdin.readline().strip()
    if typed != expected:
        raise GovernanceError("APPROVAL_CANCELLED: confirmation text did not match")


def _ssh_sign(digest: str, key_path: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        msg = Path(tmp) / "approval"
        msg.write_text(digest, encoding="utf-8")
        try:
            proc = subprocess.run(
                [
                    "ssh-keygen",
                    "-Y",
                    "sign",
                    "-f",
                    key_path,
                    "-n",
                    SIGN_NAMESPACE,
                    str(msg),
                ],
                capture_output=True,
                timeout=600,
            )
        except subprocess.TimeoutExpired:
            raise GovernanceError("SSH signing timed out") from None
        if proc.returncode != 0:
            raise GovernanceError(
                "SSH signing failed: " + proc.stderr.decode(errors="replace").strip()
            )
        return (msg.parent / "approval.sig").read_text(encoding="utf-8")


def append_approval(
    ws: Path,
    policy: dict,
    *,
    kind: str,
    target_ids: list[str],
    decision: dict,
    approver: str,
    statement: str,
    context: dict,
    sign_key: str | None = None,
    relayed: bool = False,
) -> dict:
    if kind not in APPROVAL_KINDS:
        raise GovernanceError(f"unknown approval kind {kind}")
    if not approver.strip() or not statement.strip():
        raise GovernanceError("--approver and --statement are required")
    records, _ = read_approvals(ws)
    chain_errors = verify_chain(ws, policy, context.get("project_id"))
    if chain_errors:
        raise GovernanceError(
            "Approval log is inconsistent; refusing to append: "
            + "; ".join(chain_errors[:4])
        )
    seq = len(records) + 1
    record = {
        "id": f"APR-{seq:04d}",
        "seq": seq,
        "kind": kind,
        "target_ids": list(target_ids),
        "decision": decision,
        "approver": approver.strip(),
        "statement": statement.strip(),
        "recorded_at": utc(),
        "prev_hash": records[-1]["hash"] if records else GENESIS,
        "policy_enforcement": policy.get("approval_enforcement"),
        "policy_signing": signing_mode(policy),
        **context,
    }
    if sign_key:
        principal = (policy.get("approval_signing") or {}).get("principal")
        if signing_mode(policy) != "SSH" or not principal:
            raise GovernanceError(
                "set approval_signing {mode: SSH, allowed_signers_path, principal} before signing"
            )
        pub = Path(str(sign_key) + ".pub")
        fingerprint = (
            _key_fingerprint(pub.read_text(encoding="utf-8")) if pub.is_file() else None
        )
        if not fingerprint:
            raise GovernanceError(
                f"public key {pub} not found or unreadable; it must sit next to the private key"
            )
        anchor = next(
            (
                r.get("signer_fingerprint")
                for r in records
                if r.get("assurance") == "SIGNED_SSH"
            ),
            None,
        )
        if anchor and anchor != fingerprint:
            raise GovernanceError(
                f"signing key {fingerprint} differs from the pinned owner key {anchor}"
            )
        record["assurance"] = "SIGNED_SSH"
        record["signer_principal"] = principal
        record["signer_fingerprint"] = fingerprint
    elif signing_mode(policy) == "SSH":
        raise GovernanceError("policy requires SSH-signed approvals: pass --sign-key")
    else:
        # RELAYED_CHAT: an agent session recorded what the owner said in conversation
        # (policy owner_channel CHAT). Weaker than a terminal attestation and labelled so.
        record["assurance"] = "RELAYED_CHAT" if relayed else "ATTESTED_TTY"
    record["hash"] = record_hash(record)
    if sign_key:
        record["signature"] = _ssh_sign(record["hash"], sign_key)
        problem = _ssh_verify(record, policy, ws)
        if problem:
            raise GovernanceError(
                "Signed approval does not verify against policy: " + problem
            )
    path = ws / APPROVAL_LOG
    existing = path.read_bytes() if path.exists() else b""
    line = (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode()
    atom_bytes(path, existing + line)
    return record


# --------------------------------------------------------------------------- bindings


def approval_binding_issues(
    ws: Path, state: dict, ledger: dict, policy: dict
) -> tuple[list[str], list[str]]:
    """Authority in effect must be the newest owner approval for its target and match what was approved.

    Returns (errors, warnings). In LEGACY mode problems are warnings so existing
    projects keep validating while they adopt the workflow; references to
    approval records that do not exist are errors in every mode.
    """
    issues: list[str] = []
    dangling: list[str] = []
    approvals = approvals_by_id(ws)
    by_target, by_pair, by_stage = newest_approvals(ws)
    require_signed = signing_mode(policy) == "SSH"

    def bound(ref, kind, target, label):
        if isinstance(ref, str) and APR_REF.match(ref) and ref not in approvals:
            dangling.append(f"{label}: references missing approval record {ref}")
        newest = by_target.get((kind, target))
        if not newest:
            issues.append(f"{label}: no {kind} approval record exists for {target}")
            return None
        if ref != newest.get("id"):
            issues.append(
                f"{label}: approved_by '{ref}' is not the newest {kind} approval for {target} "
                f"({newest.get('id')})"
            )
            return None
        if require_signed and newest.get("assurance") != "SIGNED_SSH":
            issues.append(
                f"{label}: authority in effect must be SSH-signed under the current policy"
            )
        return (
            newest.get("decision") if isinstance(newest.get("decision"), dict) else {}
        )

    def pinned(decision, field, target, actual, label, what):
        expected = (
            (decision.get(field) or {}).get(target)
            if isinstance(decision.get(field), dict)
            else None
        )
        if expected is None:
            issues.append(f"{label}: approval does not pin {what}; re-approve")
        elif expected != actual:
            issues.append(f"{label}: {what} changed since owner approval; re-approve")

    # Gates: the latest ledger gate per transition must be the newest owner decision for it.
    latest_gate = {}
    for gate in ledger.get("gates", []):
        latest_gate[(gate.get("from_stage"), gate.get("to_stage"))] = gate
    for pair, rec in by_pair.items():
        gate = latest_gate.get(pair)
        if not gate or gate.get("id") not in (rec.get("target_ids") or []):
            issues.append(
                f"gate {pair[0]}->{pair[1]}: newest owner decision {rec.get('id')} is not the latest "
                "ledger gate for this transition"
            )
    for pair, gate in latest_gate.items():
        if gate.get("outcome") not in ("PASS", "CONDITIONAL"):
            continue
        label = f"gate {gate.get('id')}"
        decision = bound(gate.get("approved_by"), "GATE", gate.get("id"), label)
        if decision is None:
            continue
        if by_pair.get(pair, {}).get("id") != gate.get("approved_by"):
            issues.append(f"{label}: not the newest decision for {pair[0]}->{pair[1]}")
        expected = {
            "from_stage": pair[0],
            "to_stage": pair[1],
            "outcome": gate.get("outcome"),
            "unresolved_blockers": sorted(gate.get("unresolved_blockers") or []),
        }
        got = {k: decision.get(k) for k in expected}
        got["unresolved_blockers"] = sorted(got["unresolved_blockers"] or [])
        if got != expected:
            issues.append(
                f"{label}: outcome/transition/blockers differ from the owner decision"
            )
    for stage, item in (state.get("stages") or {}).items():
        if item.get("gate") not in ("PASS", "CONDITIONAL"):
            continue
        rec = by_stage.get(stage)
        decision = (rec or {}).get("decision") or {}
        if (
            not rec
            or item.get("gate_approval") != rec.get("id")
            or decision.get("outcome") != item.get("gate")
        ):
            issues.append(
                f"stage {stage}: gate {item.get('gate')} is not the newest owner gate decision for this stage"
            )
        elif require_signed and rec.get("assurance") != "SIGNED_SSH":
            issues.append(
                f"stage {stage}: gate decision in effect must be SSH-signed under the current policy"
            )

    for wp in ledger.get("work_packages", []):
        if wp.get("status") not in ("APPROVED", "IN_PROGRESS", "DONE"):
            continue
        wid = wp.get("id")
        decision = bound(wp.get("approved_by"), "WORK_PACKAGE", wid, wid)
        if decision is None:
            continue
        pinned(decision, "content_sha256", wid, content_digest(wp), wid, "WP record")
        brief = ws / "04-engineering-blueprint/implementation-packages" / f"{wid}.md"
        pinned(
            decision,
            "brief_sha256",
            wid,
            sha_file(brief) if brief.is_file() else "missing",
            wid,
            "WP brief",
        )
    for kind, group in (("REQUIREMENT", "requirements"), ("DECISION", "decisions")):
        for item in ledger.get(group, []):
            if item.get("status") != "ACCEPTED":
                continue
            decision = bound(
                item.get("approved_by"), kind, item.get("id"), item.get("id")
            )
            if decision is not None:
                pinned(
                    decision,
                    "content_sha256",
                    item.get("id"),
                    content_digest(item),
                    item.get("id"),
                    "content",
                )
    for finding in ledger.get("findings", []):
        if finding.get("status") != "ACCEPTED_RISK":
            continue
        fid = finding.get("id")
        decision = bound(finding.get("approved_by"), "RISK_ACCEPTANCE", fid, fid)
        if decision is None:
            continue
        pinned(decision, "content_sha256", fid, content_digest(finding), fid, "finding")
        if (finding.get("risk_acceptance") or {}).get("expires_at") != decision.get(
            "expires_at"
        ):
            issues.append(
                f"{fid}: risk acceptance expiry differs from the owner decision"
            )
    intent = state.get("intent_baseline") or {}
    if intent.get("approval_state") == "APPROVED":
        decision = bound(
            intent.get("owner_approval_ref"),
            "INTENT",
            intent.get("version"),
            "intent baseline",
        )
        if decision is not None:
            manifest_path = (
                ws / str(intent.get("snapshot_path") or "") / "manifest.json"
            )
            try:
                files = read_json(manifest_path).get("files", [])
                actual = documents_digest(
                    (f.get("path"), f.get("sha256")) for f in files
                )
            except (OSError, ValueError, AttributeError):
                actual = "unreadable"
            if decision.get("documents_sha256") != actual:
                issues.append(
                    "intent baseline: frozen documents differ from the documents the owner approved"
                )
    if enforced(policy):
        return dangling + issues, []
    return dangling, [f"LEGACY_APPROVAL (not enforced): {x}" for x in issues]


# --------------------------------------------------------------------------- release readiness


def parse_time(value: str) -> dt.datetime:
    when = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return when if when.tzinfo else when.replace(tzinfo=dt.timezone.utc)


def _expired(finding: dict, now: dt.datetime) -> bool:
    expires = (finding.get("risk_acceptance") or {}).get("expires_at")
    if not expires:
        return False
    try:
        return parse_time(expires) < now
    except (ValueError, AttributeError):
        return True


def open_release_blockers(ledger: dict, now: dt.datetime | None = None) -> list[str]:
    now = now or dt.datetime.now(dt.timezone.utc)
    blockers = []
    for f in ledger.get("findings", []):
        if f.get("severity") not in RELEASE_BLOCKING_SEVERITIES:
            continue
        if f.get("status") == "ACCEPTED_RISK" and _expired(f, now):
            blockers.append(f.get("id"))
        elif f.get("status") not in OPEN_FINDING_EXCLUDED:
            blockers.append(f.get("id"))
    return blockers


def release_gate_issues(state: dict, ledger: dict, extra_rules) -> list[str]:
    """Production-readiness is separate from stage completion.

    Only the 06->RELEASE gate is evaluated here, so discovery work is never
    blocked by unresolved risks.
    """
    gates = [
        g
        for g in ledger.get("gates", [])
        if g.get("from_stage") == "06" and g.get("to_stage") == "RELEASE"
    ]
    latest = gates[-1] if gates else None
    stage_gate = (state.get("stages") or {}).get("06", {}).get("gate")
    outcome = latest.get("outcome") if latest else None
    if stage_gate in ("PASS", "CONDITIONAL") and outcome != stage_gate:
        outcome = stage_gate
    if outcome not in ("PASS", "CONDITIONAL"):
        return []
    blockers = open_release_blockers(ledger)
    issues = []
    if outcome == "PASS":
        if blockers:
            issues.append(
                "RELEASE PASS with open P0/P1 findings (resolve, refute or record approved risk acceptance): "
                + ", ".join(blockers)
            )
        issues.extend(extra_rules(ledger))
    else:
        listed = set((latest or {}).get("unresolved_blockers") or [])
        missing = [b for b in blockers if b not in listed]
        if missing:
            issues.append(
                "RELEASE CONDITIONAL must list every open P0/P1 finding in unresolved_blockers: "
                + ", ".join(missing)
            )
    return issues


def expired_acceptance_warnings(ledger: dict) -> list[str]:
    now = dt.datetime.now(dt.timezone.utc)
    return [
        f"RISK ACCEPTANCE EXPIRED: {f.get('id')} needs re-approval or remediation"
        for f in ledger.get("findings", [])
        if f.get("status") == "ACCEPTED_RISK" and _expired(f, now)
    ]
