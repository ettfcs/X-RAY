"""Package 5.2: owner approvals, writer lock, release readiness, financial safety, atlas, LITE, adoption."""

import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools/pipeline.py"
sys.path.insert(0, str(ROOT / "tools"))
from governance import AGENT_ENV_MARKERS  # noqa: E402

FIN = "FINANCIAL_SAFETY_AND_RESOURCE_ABUSE"
NOW = "2026-01-01T00:00:00+00:00"


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items() if k not in AGENT_ENV_MARKERS}
    env.update(extra)
    return env


def cli(*args, stdin=subprocess.DEVNULL, env=None):
    return subprocess.run(
        [sys.executable, str(CLI), *map(str, args)],
        cwd=ROOT,
        text=True,
        capture_output=True,
        stdin=stdin,
        env=env or clean_env(),
        timeout=120,
    )


def read(path):
    return json.loads(Path(path).read_text())


def put(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2))


class Base(unittest.TestCase):
    enforcement = "ENFORCED"
    profile = "FULL"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.repo = root / "app"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        (self.repo / "api.py").write_text("def handler():\n    return call_llm()\n")
        subprocess.run(["git", "-C", str(self.repo), "add", "."], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(self.repo),
                "-c",
                "user.email=t@example.invalid",
                "-c",
                "user.name=T",
                "commit",
                "-qm",
                "init",
            ],
            check=True,
        )
        self.ws = root / "app.engineering"
        self.ok(
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "App",
            "--approval-enforcement",
            self.enforcement,
            "--profile",
            self.profile,
        )
        self.ledger = self.ws / "project-ledger.json"
        self.state = self.ws / "state/project-state.json"
        self.policy = self.ws / "state/project-policy.json"

    def ok(self, *args, **kw):
        p = cli(*args, **kw)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def bad(self, needle, *args, **kw):
        p = cli(*args, **kw)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn(needle, p.stdout + p.stderr)
        return p

    def check(self):
        return cli("check", "--workspace", self.ws)

    def add(self, collection, record, ok=True):
        path = Path(self.tmp.name) / "record.json"
        path.write_text(json.dumps(record))
        p = cli(
            "add-record",
            "--workspace",
            self.ws,
            "--collection",
            collection,
            "--file",
            path,
        )
        if ok:
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def approve(self, *args, confirm, env=None):
        master, slave = pty.openpty()
        try:
            proc = subprocess.Popen(
                [
                    sys.executable,
                    str(CLI),
                    "approve",
                    "--workspace",
                    str(self.ws),
                    "--approver",
                    "Owner",
                    "--statement",
                    "Reviewed and approved",
                    *map(str, args),
                ],
                cwd=ROOT,
                stdin=slave,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env or clean_env(),
            )
            os.close(slave)
            os.write(master, (confirm + "\n").encode())
            out, err = proc.communicate(timeout=120)
        finally:
            os.close(master)
        return proc.returncode, out + err

    def approve_ok(self, *args, confirm):
        code, out = self.approve(*args, confirm=confirm)
        self.assertEqual(code, 0, out)
        return out

    def node(self, nid, **extra):
        record = {
            "id": nid,
            "title": nid,
            "kind": "COMPONENT",
            "reality": "AS_IS",
            "entity_id": nid,
            "snapshot_id": "s1",
        }
        record.update(extra)
        return record

    def wp(self, wid="WP-001"):
        self.add(
            "work_packages",
            {
                "id": wid,
                "title": "rate limit",
                "status": "PROPOSED",
                "finding_ids": [],
                "acceptance_criteria": ["429 after limit"],
                "depends_on": [],
                "allowed_paths": ["src/**"],
            },
        )
        brief = (
            self.ws / "04-engineering-blueprint/implementation-packages" / f"{wid}.md"
        )
        brief.write_text(f"# {wid}\nAdd a per-user limit.\n")
        return brief

    def finding(self, fid="FND-001", severity="P1", status="EVIDENCE_BACKED", **extra):
        record = {
            "id": fid,
            "title": "unbounded LLM calls",
            "severity": severity,
            "status": status,
            "observed": "no limit",
            "expected": "budget",
        }
        record.update(extra)
        self.add("findings", record)

    def concern_coverage(self):
        self.add(
            "coverage",
            {
                "scope_id": "CONCERN:" + FIN,
                "stage": "06",
                "discovery_status": "COMPLETE",
                "review_status": "COMPLETE",
                "verification_status": "COMPLETE",
                "acceptance_status": "COMPLETE",
                "rationale": "assessed with common/10",
            },
        )


class ApprovalTests(Base):
    def test_hand_edited_authority_is_rejected_when_enforced(self):
        self.wp()
        ledger = read(self.ledger)
        ledger["work_packages"][0].update(
            status="APPROVED", approved_by="owner-said-ok"
        )
        put(self.ledger, ledger)
        state = read(self.state)
        state["stages"]["04"]["gate"] = "PASS"
        put(self.state, state)
        p = self.check()
        self.assertEqual(p.returncode, 1, p.stdout)
        self.assertIn(
            "WP-001: no WORK_PACKAGE approval record exists",
            p.stdout,
        )
        self.assertIn(
            "stage 04: gate PASS is not the newest owner gate decision", p.stdout
        )
        self.bad(
            "APPROVALS",
            "prepare",
            "--workspace",
            self.ws,
            "--stage",
            "05",
            "--work-package",
            "WP-001",
        )

    def test_approve_requires_tty_and_refuses_agent_environment(self):
        self.wp()
        self.bad(
            "not a TTY",
            "approve",
            "--workspace",
            self.ws,
            "--kind",
            "wp",
            "--target",
            "WP-001",
            "--approver",
            "x",
            "--statement",
            "y",
        )
        code, out = self.approve(
            "--kind",
            "wp",
            "--target",
            "WP-001",
            confirm="WP-001",
            env=clean_env(CLAUDECODE="1"),
        )
        self.assertNotEqual(code, 0)
        self.assertIn("coding-agent environment", out)
        code, out = self.approve("--kind", "wp", "--target", "WP-001", confirm="WP-002")
        self.assertNotEqual(code, 0)
        self.assertIn("APPROVAL_CANCELLED", out)
        self.assertFalse((self.ws / "state/approvals.jsonl").exists())

    def test_wp_flow_brief_integrity_and_tamper_detection(self):
        brief = self.wp()
        self.approve_ok("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        self.approve_ok(
            "--kind",
            "gate",
            "--from",
            "04",
            "--to",
            "05",
            "--outcome",
            "PASS",
            confirm="GATE-04-05-1",
        )
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        self.ok(
            "prepare",
            "--workspace",
            self.ws,
            "--stage",
            "05",
            "--work-package",
            "WP-001",
        )
        brief.write_text("# WP-001\nRewrite everything.\n")
        p = self.check()
        self.assertIn("WP brief changed since owner approval", p.stdout)
        brief.write_text("# WP-001\nAdd a per-user limit.\n")
        log = self.ws / "state/approvals.jsonl"
        lines = log.read_text().splitlines()
        rec = json.loads(lines[0])
        rec["approver"] = "Someone else"
        log.write_text("\n".join([json.dumps(rec)] + lines[1:]) + "\n")
        self.assertIn("hash mismatch", self.check().stdout)

    def test_add_record_cannot_grant_authority(self):
        self.finding()
        p = self.add(
            "findings",
            {
                "id": "FND-002",
                "title": "x",
                "severity": "P2",
                "status": "ACCEPTED_RISK",
                "observed": "a",
                "expected": "b",
            },
            ok=False,
        )
        self.assertIn("grants owner authority", p.stderr)
        p = self.add(
            "requirements",
            {
                "id": "REQ-1",
                "title": "r",
                "statement": "s",
                "status": "OPEN",
                "acceptance_criteria": [],
                "approved_by": "me",
            },
            ok=False,
        )
        self.assertIn("set only by `approve`", p.stderr)

    def test_intent_freeze_requires_intent_approval_when_enforced(self):
        (self.ws / "00-product-truth/requirements/mission.md").write_text("# Mission\n")
        self.bad(
            "newest INTENT approval",
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1.0",
            "--owner-approval-ref",
            "owner-said-yes",
            "--approval-state",
            "APPROVED",
        )
        out = self.approve_ok("--kind", "intent", "--target", "v1.0", confirm="v1.0")
        self.assertIn("APPROVED APR-0001", out)
        self.ok(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1.0",
            "--owner-approval-ref",
            "APR-0001",
            "--approval-state",
            "APPROVED",
        )
        self.assertEqual(self.check().returncode, 0)

    @unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen unavailable")
    def test_signed_approvals_verify_and_cannot_be_downgraded(self):
        key = Path(self.tmp.name) / "owner_key"
        subprocess.run(
            ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True
        )
        signers = Path(self.tmp.name) / "allowed_signers"
        signers.write_text(
            'owner@example namespaces="usep-approval" '
            + key.with_suffix(".pub").read_text()
        )
        policy = read(self.policy)
        policy["approval_signing"] = {
            "mode": "SSH",
            "allowed_signers_path": str(signers),
            "principal": "owner@example",
        }
        put(self.policy, policy)
        self.wp()
        code, out = self.approve("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        self.assertIn("--sign-key", out)
        self.approve_ok(
            "--kind", "wp", "--target", "WP-001", "--sign-key", key, confirm="WP-001"
        )
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        policy["approval_signing"] = {"mode": "NONE"}
        put(self.policy, policy)
        self.assertIn("policy downgrade", self.check().stdout)
        policy["approval_signing"] = {
            "mode": "SSH",
            "allowed_signers_path": str(signers),
            "principal": "owner@example",
        }
        put(self.policy, policy)
        log = self.ws / "state/approvals.jsonl"
        rec = json.loads(log.read_text())
        rec["signature"] = rec["signature"].replace("A", "B", 3)
        log.write_text(json.dumps(rec) + "\n")
        self.assertIn("ssh signature verification failed", self.check().stdout)

    def test_enforcement_downgrade_detected(self):
        self.wp()
        self.approve_ok("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        policy = read(self.policy)
        policy["approval_enforcement"] = "LEGACY"
        put(self.policy, policy)
        self.assertIn("policy downgrade", self.check().stdout)


class ReleaseAndFinancialTests(Base):
    def test_release_gate_blocks_open_p0_p1(self):
        self.finding()
        code, out = self.approve(
            "--kind",
            "gate",
            "--from",
            "06",
            "--to",
            "RELEASE",
            "--outcome",
            "PASS",
            confirm="GATE-06-RELEASE-1",
        )
        self.assertNotEqual(code, 0)
        self.assertIn("open P0/P1", out)
        code, out = self.approve(
            "--kind",
            "gate",
            "--from",
            "06",
            "--to",
            "RELEASE",
            "--outcome",
            "CONDITIONAL",
            confirm="GATE-06-RELEASE-1",
        )
        self.assertIn("must list every open P0/P1", out)
        self.approve_ok(
            "--kind",
            "gate",
            "--from",
            "06",
            "--to",
            "RELEASE",
            "--outcome",
            "CONDITIONAL",
            "--blocker",
            "FND-001",
            confirm="GATE-06-RELEASE-1",
        )
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        state = read(self.state)
        state["stages"]["06"]["gate"] = "PASS"
        put(self.state, state)
        self.assertIn("RELEASE_READINESS", self.check().stdout)

    def test_risk_acceptance_is_time_boxed_and_release_needs_concern_assessment(self):
        self.finding()
        code, out = self.approve(
            "--kind", "risk", "--target", "FND-001", confirm="FND-001"
        )
        self.assertIn("--expires", out)
        self.approve_ok(
            "--kind",
            "risk",
            "--target",
            "FND-001",
            "--expires",
            "2999-01-01T00:00:00Z",
            confirm="FND-001",
        )
        code, out = self.approve(
            "--kind",
            "gate",
            "--from",
            "06",
            "--to",
            "RELEASE",
            "--outcome",
            "PASS",
            confirm="GATE-06-RELEASE-1",
        )
        self.assertIn("CONCERN:" + FIN, out)
        self.concern_coverage()
        self.approve_ok(
            "--kind",
            "gate",
            "--from",
            "06",
            "--to",
            "RELEASE",
            "--outcome",
            "PASS",
            confirm="GATE-06-RELEASE-1",
        )
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        ledger = read(self.ledger)
        ledger["findings"][0]["risk_acceptance"]["expires_at"] = "2001-01-01T00:00:00Z"
        put(self.ledger, ledger)
        p = self.check()
        self.assertIn("RISK ACCEPTANCE EXPIRED", p.stdout)

    def test_alert_only_cannot_be_a_spend_cap(self):
        p = self.add(
            "nodes",
            self.node(
                "CTL-cap",
                kind="MECHANISM",
                control={
                    "kind": "PROVIDER_SPEND_CAP",
                    "scope": "PROVIDER_ACCOUNT",
                    "enforcement": "ALERT_ONLY",
                    "status": "UNVERIFIED",
                    "provider": "ExampleCloud",
                },
            ),
            ok=False,
        )
        self.assertIn("is not a cap", p.stderr)
        p = self.add(
            "nodes",
            self.node(
                "CTL-alert",
                kind="MECHANISM",
                control={
                    "kind": "BILLING_ALERT",
                    "scope": "PROVIDER_ACCOUNT",
                    "enforcement": "HARD_BLOCK",
                    "status": "UNVERIFIED",
                    "provider": "ExampleCloud",
                },
            ),
            ok=False,
        )
        self.assertIn("alerts do not stop spend", p.stderr)

    def test_verified_controls_need_evidence_and_provider_source(self):
        p = self.add(
            "nodes",
            self.node(
                "CTL-limit",
                kind="MECHANISM",
                control={
                    "kind": "APP_RATE_LIMIT",
                    "scope": "USER",
                    "enforcement": "HARD_BLOCK",
                    "status": "VERIFIED",
                },
            ),
            ok=False,
        )
        self.assertIn("requires evidence_ids", p.stderr)

    def test_financial_exposure_never_invents_prices(self):
        self.add(
            "nodes",
            self.node(
                "CMP-api", cost_profile={"cost_bearing": True, "public_trigger": True}
            ),
        )
        p = self.add(
            "findings",
            {
                "id": "FND-9",
                "title": "LLM proxy",
                "severity": "P0",
                "status": "EVIDENCE_BACKED",
                "observed": "public",
                "expected": "budget",
                "concerns": [FIN],
                "financial": {
                    "category": "AI_AGENT_SPEND",
                    "usage_mode": "BOTH",
                    "entry_point_ids": ["CMP-api"],
                    "acceptance_criteria": ["per-user token budget enforced"],
                    "exposure": {
                        "assessment": "QUANTITATIVE",
                        "bound": "UNBOUNDED",
                        "level": "CRITICAL",
                        "unit": "USD",
                        "period": "day",
                        "currency": "USD",
                        "high": 5000,
                    },
                },
            },
            ok=False,
        )
        self.assertIn("pricing_evidence_ids", p.stderr)
        p = self.add(
            "findings",
            {
                "id": "FND-9",
                "title": "LLM proxy",
                "severity": "P0",
                "status": "EVIDENCE_BACKED",
                "observed": "public",
                "expected": "budget",
                "concerns": [FIN],
                "financial": {
                    "category": "AI_AGENT_SPEND",
                    "usage_mode": "BOTH",
                    "entry_point_ids": ["CMP-api"],
                    "acceptance_criteria": ["per-user token budget enforced"],
                    "validation_method": "unit test of budget guard",
                    "exposure": {
                        "assessment": "QUALITATIVE",
                        "bound": "UNBOUNDED",
                        "level": "CRITICAL",
                    },
                },
            },
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        p = self.add(
            "findings",
            {
                "id": "FND-10",
                "title": "x",
                "severity": "P2",
                "status": "HYPOTHESIS",
                "observed": "a",
                "expected": "b",
                "concerns": [FIN],
            },
            ok=False,
        )
        self.assertIn("requires a 'financial' risk record", p.stderr)

    def test_resolved_finding_cannot_rely_on_unverified_control(self):
        self.add(
            "nodes",
            self.node(
                "CTL-q",
                kind="MECHANISM",
                control={
                    "kind": "QUOTA",
                    "scope": "USER",
                    "enforcement": "HARD_BLOCK",
                    "status": "UNVERIFIED",
                },
            ),
        )
        p = self.add(
            "findings",
            {
                "id": "FND-3",
                "title": "quota",
                "severity": "P2",
                "status": "VERIFIED_RESOLVED",
                "observed": "a",
                "expected": "b",
                "concerns": [FIN],
                "financial": {
                    "category": "TRAFFIC_API_ABUSE",
                    "usage_mode": "ABUSE",
                    "existing_control_ids": ["CTL-q"],
                    "exposure": {
                        "assessment": "QUALITATIVE",
                        "bound": "BOUNDED",
                        "level": "LOW",
                    },
                },
            },
            ok=False,
        )
        self.assertIn("relies on unverified controls", p.stderr)
        p = self.add(
            "relationships",
            {
                "id": "EDGE-1",
                "title": "g",
                "source_id": "CTL-q",
                "target_id": "CTL-q",
                "relation_type": "GUARDS",
                "reality": "AS_IS",
            },
        )
        self.assertEqual(p.returncode, 0, p.stderr)


class AtlasLiteAdoptLockTests(Base):
    def test_render_atlas_from_ledger(self):
        self.add(
            "nodes",
            [
                self.node("CMP-app", kind="APPLICATION"),
                self.node(
                    "CMP-api", parent_id="CMP-app", cost_profile={"cost_bearing": True}
                ),
                self.node(
                    "SYS-llm", kind="EXTERNAL", cost_profile={"cost_bearing": True}
                ),
            ],
        )
        self.add(
            "relationships",
            {
                "id": "EDGE-1",
                "title": "call",
                "source_id": "CMP-api",
                "target_id": "SYS-llm",
                "relation_type": "CALLS",
                "reality": "AS_IS",
            },
        )
        self.add(
            "flows",
            {
                "id": "FLOW-1",
                "title": "chat",
                "reality": "AS_IS",
                "steps": [
                    {"node_id": "CMP-api", "action": "receive", "sequence": 1},
                    {
                        "node_id": "SYS-llm",
                        "action": "complete",
                        "sequence": 2,
                        "edge_id": "EDGE-1",
                    },
                ],
            },
        )
        p = self.ok("render-atlas", "--workspace", self.ws)
        self.assertIn("static check PASS", p.stdout)
        out = self.ws / "01-system-xray/atlas/generated-as-is"
        index = (out / "index.html").read_text()
        self.assertIn("CMP-api, SYS-llm", index)
        self.assertTrue((out / "FIN-financial-safety.mmd").is_file())
        self.assertTrue((out / "L4-flow-FLOW-1.mmd").is_file())

    def test_lite_profile_transition_only_in_lite(self):
        code, out = self.approve(
            "--kind",
            "gate",
            "--from",
            "01",
            "--to",
            "04",
            "--outcome",
            "PASS",
            confirm="GATE-01-04-1",
        )
        self.assertIn("invalid transition", out)
        policy = read(self.policy)
        policy["profile"] = "LITE"
        put(self.policy, policy)
        self.approve_ok(
            "--kind",
            "gate",
            "--from",
            "01",
            "--to",
            "04",
            "--outcome",
            "PASS",
            confirm="GATE-01-04-1",
        )
        self.assertEqual(self.check().returncode, 0)
        self.assertIn(
            "LITE profile",
            self.ok(
                "prepare", "--workspace", self.ws, "--stage", "02", "--coordinator"
            ).stdout,
        )

    def test_adopt_existing_project_without_rewriting_history(self):
        policy = read(self.policy)
        for field in ("profile", "approval_enforcement", "approval_signing"):
            policy.pop(field)
        put(self.policy, policy)
        brief = self.wp()
        ledger = read(self.ledger)
        ledger["work_packages"][0].update(
            status="APPROVED", approved_by="legacy-owner-note"
        )
        put(self.ledger, ledger)
        state = read(self.state)
        state["stages"]["01"]["status"] = "IN_PROGRESS"
        put(self.state, state)
        p = self.check()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("LEGACY_APPROVAL", p.stdout)
        self.assertIn("CONCERN NOT ASSESSED", p.stdout)
        self.ok("adopt-v52", "--workspace", self.ws)
        self.bad("Cannot enforce yet", "adopt-v52", "--workspace", self.ws, "--enforce")
        self.approve_ok("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        self.ok("adopt-v52", "--workspace", self.ws, "--enforce")
        self.assertEqual(read(self.policy)["approval_enforcement"], "ENFORCED")
        self.assertTrue(brief.is_file())
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    def test_writer_lock_blocks_concurrent_writers_and_survives_dead_holders(self):
        import fcntl

        lock = self.ws / "state/writer.lock"
        lock.write_text(json.dumps({"pid": 999999, "command": "crashed earlier"}))
        self.ok(
            "prepare", "--workspace", self.ws, "--stage", "00A"
        )  # leftover file never blocks
        with open(lock, "a+") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            self.bad(
                "WRITER_LOCKED",
                "snapshot-source",
                "--workspace",
                self.ws,
                "--reason",
                "x",
            )
            self.assertIn("WRITER ACTIVE", self.check().stdout)
        self.ok("prepare", "--workspace", self.ws, "--stage", "00A")

    def test_mistyped_workspace_is_not_created(self):
        typo = Path(self.tmp.name) / "typo.engineering"
        self.bad(
            "Project state not found", "prepare", "--workspace", typo, "--stage", "00A"
        )
        self.assertFalse(typo.exists())

    def test_prepare_reading_list_is_scoped_and_exists(self):
        self.ok("prepare", "--workspace", self.ws, "--stage", "01")
        text = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("common/CORE_BRIEF.md", text)
        self.assertNotIn("common/07_SOURCE_BASELINE_AND_DRIFT.md", text)
        for line in text.splitlines():
            if line.strip().startswith("- `" + str(ROOT)):
                path = Path(line.strip()[3:-1])
                self.assertTrue(path.is_file(), path)


class AuditRegressionTests(Base):
    """One test per finding of the independent 5.2 review."""

    def gate(self, frm, to, outcome, n, *extra):
        self.approve_ok(
            "--kind",
            "gate",
            "--from",
            frm,
            "--to",
            to,
            "--outcome",
            outcome,
            *extra,
            confirm=f"GATE-{frm}-{to}-{n}",
        )

    def test_reversed_gate_cannot_be_resurrected(self):
        self.gate("04", "05", "PASS", 1)
        self.gate("04", "05", "BLOCKED", 2)
        state = read(self.state)
        state["stages"]["04"].update(gate="PASS", gate_approval="APR-0001")
        put(self.state, state)
        self.assertIn("not the newest owner gate decision", self.check().stdout)
        self.bad(
            "APPROVALS",
            "prepare",
            "--workspace",
            self.ws,
            "--stage",
            "05",
            "--coordinator",
        )
        ledger = read(self.ledger)
        ledger["gates"] = ledger["gates"][:1]
        put(self.ledger, ledger)
        self.assertIn("is not the latest ledger gate", self.check().stdout)

    def test_approvals_do_not_replay_across_projects(self):
        self.wp()
        self.approve_ok("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        other = Path(self.tmp.name) / "other.engineering"
        self.ok("init", "--repo", self.repo, "--workspace", other, "--name", "Other")
        shutil.copy(self.ws / "state/approvals.jsonl", other / "state/approvals.jsonl")
        self.assertIn(
            "approval belongs to project", cli("check", "--workspace", other).stdout
        )

    def test_conditional_blockers_and_risk_expiry_are_pinned(self):
        self.finding()
        self.approve_ok(
            "--kind",
            "gate",
            "--from",
            "06",
            "--to",
            "RELEASE",
            "--outcome",
            "CONDITIONAL",
            "--blocker",
            "FND-001",
            confirm="GATE-06-RELEASE-1",
        )
        self.finding(
            "FND-002", severity="P0"
        )  # a new critical finding can still be recorded
        ledger = read(self.ledger)
        ledger["gates"][-1]["unresolved_blockers"].append("FND-002")
        put(self.ledger, ledger)
        self.assertIn("blockers differ from the owner decision", self.check().stdout)
        ledger["gates"][-1]["unresolved_blockers"] = ["FND-001"]
        put(self.ledger, ledger)
        self.approve_ok(
            "--kind",
            "risk",
            "--target",
            "FND-002",
            "--expires",
            "2999-01-01T00:00:00Z",
            confirm="FND-002",
        )
        ledger = read(self.ledger)
        ledger["findings"][1]["risk_acceptance"].pop("expires_at")
        put(self.ledger, ledger)
        self.assertIn("expiry differs from the owner decision", self.check().stdout)

    def test_accepted_requirement_content_is_pinned(self):
        self.add(
            "requirements",
            {
                "id": "REQ-1",
                "title": "cap",
                "statement": "hard cap 100 USD/day",
                "status": "PROPOSED",
                "acceptance_criteria": ["cap enforced"],
            },
        )
        self.approve_ok("--kind", "requirement", "--target", "REQ-1", confirm="REQ-1")
        ledger = read(self.ledger)
        changed = dict(ledger["requirements"][0], statement="no cap")
        path = Path(self.tmp.name) / "req.json"
        path.write_text(json.dumps(changed))
        p = cli(
            "add-record",
            "--workspace",
            self.ws,
            "--collection",
            "requirements",
            "--file",
            path,
            "--replace",
        )
        self.assertIn("content changed since owner approval", p.stderr)
        ledger["requirements"][0] = changed
        put(self.ledger, ledger)
        self.assertIn("content changed since owner approval", self.check().stdout)

    def test_intent_documents_are_pinned(self):
        doc = self.ws / "00-product-truth/requirements/mission.md"
        doc.write_text("# Mission\nPaid plans only.\n")
        self.approve_ok("--kind", "intent", "--target", "v1.0", confirm="v1.0")
        doc.write_text("# Mission\nEverything is free.\n")
        self.bad(
            "changed since the owner approved",
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1.0",
            "--owner-approval-ref",
            "APR-0001",
            "--approval-state",
            "APPROVED",
        )

    @unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen unavailable")
    def test_ssh_key_pinning_and_switching_to_signing(self):
        from governance import _ssh_sign, record_hash

        tmp = Path(self.tmp.name)
        owner, rogue = tmp / "owner", tmp / "rogue"
        for key in (owner, rogue):
            subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                check=True,
            )
        signers = tmp / "allowed_signers"
        signers.write_text(
            'owner@example namespaces="usep-approval" '
            + owner.with_suffix(".pub").read_text()
        )
        self.wp()
        self.approve_ok(
            "--kind", "wp", "--target", "WP-001", confirm="WP-001"
        )  # attested, before signing
        policy = read(self.policy)
        policy["approval_signing"] = {
            "mode": "SSH",
            "allowed_signers_path": str(signers),
            "principal": "owner@example",
        }
        put(self.policy, policy)
        self.assertIn("must be SSH-signed", self.check().stdout)
        self.approve_ok(
            "--kind", "wp", "--target", "WP-001", "--sign-key", owner, confirm="WP-001"
        )
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        with signers.open("a") as handle:  # rogue key added under the owner's principal
            handle.write(
                'owner@example namespaces="usep-approval" '
                + rogue.with_suffix(".pub").read_text()
            )
        log = self.ws / "state/approvals.jsonl"
        last = json.loads(log.read_text().splitlines()[-1])
        forged = dict(last, id="APR-0003", seq=3, prev_hash=last["hash"])
        forged.pop("signature")
        forged["signer_fingerprint"] = subprocess.run(
            ["ssh-keygen", "-lf", str(rogue.with_suffix(".pub"))],
            capture_output=True,
            text=True,
        ).stdout.split()[1]
        forged["hash"] = record_hash(forged)
        forged["signature"] = _ssh_sign(forged["hash"], str(rogue))
        with log.open("a") as handle:
            handle.write(json.dumps(forged) + "\n")
        out = self.check().stdout
        self.assertIn("signing key changed", out)
        self.assertIn("SIGNING TRUST ROOT WEAK", out)

    def test_adopt_enforce_with_historical_gates(self):
        policy = read(self.policy)
        policy["approval_enforcement"] = "LEGACY"
        put(self.policy, policy)
        ledger = read(self.ledger)
        ledger["gates"].append(
            {
                "id": "GATE-00A-01",
                "title": "old",
                "from_stage": "00A",
                "to_stage": "01",
                "outcome": "PASS",
                "rationale": "legacy",
                "approved_by": "owner email",
            }
        )
        put(self.ledger, ledger)
        state = read(self.state)
        state["stages"]["00A"]["gate"] = "PASS"
        put(self.state, state)
        self.bad("Cannot enforce yet", "adopt-v52", "--workspace", self.ws, "--enforce")
        self.gate("00A", "01", "PASS", 2)
        self.ok("adopt-v52", "--workspace", self.ws, "--enforce")

    def test_wp_reapproval_after_brief_change(self):
        brief = self.wp()
        self.approve_ok("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        brief.write_text("# WP-001\nAlso add a global budget.\n")
        self.assertNotEqual(self.check().returncode, 0)
        self.approve_ok("--kind", "wp", "--target", "WP-001", confirm="WP-001")
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    def test_malformed_approval_and_past_expiry_do_not_crash(self):
        self.finding()
        code, out = self.approve(
            "--kind",
            "risk",
            "--target",
            "FND-001",
            "--expires",
            "2001-01-01T00:00:00Z",
            confirm="FND-001",
        )
        self.assertIn("must be in the future", out)
        (self.ws / "state/approvals.jsonl").write_text(
            json.dumps({"id": "APR-0001", "decision": "PASS"}) + "\n"
        )
        p = self.check()
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("decision must be an object", p.stdout)
        self.assertNotIn("Traceback", p.stderr)


class ExampleTests(unittest.TestCase):
    def test_examples_validate_with_financial_records(self):
        from contract import schema_errors, verify_ledger
        from concerns import financial_issues

        ledger = read(ROOT / "examples/project-ledger.example.json")
        self.assertEqual(schema_errors(ledger, "project-ledger.schema.json"), [])
        self.assertEqual(verify_ledger(ledger), [])
        self.assertEqual(financial_issues(ledger), ([], []))
        self.assertTrue(
            any(FIN in (f.get("concerns") or []) for f in ledger["findings"])
        )


class LanguageTests(unittest.TestCase):
    def test_canonical_instructions_are_english(self):
        """One instruction language; historical references keep their original text."""
        import re

        turkish = re.compile("[çğıöşüÇĞİÖŞÜ]")
        offenders = []
        for folder in (
            "common",
            "phases",
            "orchestrator",
            "templates",
            "sessions",
            "docs",
        ):
            for path in sorted((ROOT / folder).rglob("*.md")):
                if "history" in path.parts:
                    continue
                for number, line in enumerate(
                    path.read_text(encoding="utf-8").splitlines(), 1
                ):
                    if turkish.search(line):
                        offenders.append(f"{path.relative_to(ROOT)}:{number}")
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
