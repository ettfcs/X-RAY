"""Regression tests for the 8 reported defects plus local-first and multi-session handoff."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
TOOL = BASE / "tools/pipeline.py"


def cli(*args, env=None):
    return subprocess.run(
        [sys.executable, str(TOOL), *map(str, args)],
        text=True,
        capture_output=True,
        env={**os.environ, **(env or {})},
    )


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], text=True, capture_output=True, check=True
    )


def read(path):
    return json.loads(path.read_text())


def put(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n")


class V3Regression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "test@example.invalid")
        git(self.repo, "config", "user.name", "Test")
        (self.repo / "app.py").write_text("VALUE = 1\n")
        git(self.repo, "add", "app.py")
        git(self.repo, "commit", "-qm", "initial")
        self.ws = self.root / "project.engineering"
        p = cli(
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "Test Project",
            # Structural regressions hand-write gates/approvals; approval
            # enforcement is covered in test_v52_governance.py.
            "--approval-enforcement",
            "LEGACY",
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.state = self.ws / "state/project-state.json"
        self.ledger = self.ws / "project-ledger.json"

    def runok(self, *args, env=None):
        p = cli(*args, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def checkbad(self, needle):
        p = cli("check", "--workspace", self.ws)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn(needle, p.stdout)
        return p

    def freeze(
        self, version="v1", approval="PARTIAL", ref="explicit-owner-1", env=None
    ):
        self.ws.joinpath("00-product-truth/product.md").write_text(
            "Current product truth\n"
        )
        return cli(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            version,
            "--owner-approval-ref",
            ref,
            "--approval-state",
            approval,
            env=env,
        )

    def test_same_head_unstaged_tracked_change_and_untracked(self):
        state = read(self.state)
        original = state["code_baseline"]["commit"]
        (self.repo / "app.py").write_text("VALUE = 2\n")
        self.assertEqual(read(self.state)["code_baseline"]["commit"], original)
        self.checkbad("SOURCE DRIFT")
        self.assertIn(
            "LOCAL SOURCE DRIFT",
            self.runok("prepare", "--workspace", self.ws, "--stage", "01").stdout,
        )
        (self.repo / "added.py").write_text("untracked = 1\n")
        p = self.checkbad("SOURCE DRIFT")
        self.assertIn("added=1", p.stdout)
        git(self.repo, "add", "app.py")  # staged change still baseline drift
        self.checkbad("SOURCE DRIFT")
        self.runok(
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "reviewed local source changes",
        )
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 0)
        self.assertTrue(list((self.ws / "baselines/drift").glob("*.json")))

    def test_other_project_ledger_rejected(self):
        repo2 = self.root / "second"
        repo2.mkdir()
        (repo2 / "app.py").write_text("app 2\n")
        ws2 = self.root / "second.engineering"
        self.assertEqual(
            cli(
                "init", "--repo", repo2, "--workspace", ws2, "--name", "Different"
            ).returncode,
            0,
        )
        self.ledger.write_bytes((ws2 / "project-ledger.json").read_bytes())
        self.checkbad("project_id mismatch")

    def test_intent_status_mismatch_detected(self):
        self.assertEqual(self.freeze(version="v1", approval="APPROVED").returncode, 0)
        ledger = read(self.ledger)
        ledger["intent_baseline"]["approval_state"] = "PARTIAL"
        put(self.ledger, ledger)
        self.checkbad("approval_state mismatch")

    def test_freeze_preflight_invalid_ledger_does_not_mutate(self):
        self.ledger.write_text("{corrupt")
        original = self.state.read_bytes()
        p = self.freeze()
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(original, self.state.read_bytes())
        self.assertFalse(
            (self.ws / "00-product-truth/accepted-baselines/intent-v1").exists()
        )

    def test_interrupted_freeze_recovery_and_idempotent_retry(self):
        before_state = self.state.read_bytes()
        before_ledger = self.ledger.read_bytes()
        p = self.freeze(env={"PIPELINE_TEST_FAILPOINT": "crash_after_ledger"})
        self.assertNotEqual(p.returncode, 0)
        self.checkbad("pending freeze-intent transaction")
        self.runok("recover-freeze", "--workspace", self.ws)
        self.assertEqual(self.state.read_bytes(), before_state)
        self.assertEqual(self.ledger.read_bytes(), before_ledger)
        self.assertFalse(
            (self.ws / "00-product-truth/accepted-baselines/intent-v1").exists()
        )
        self.assertEqual(self.freeze().returncode, 0)
        p = cli(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1",
            "--owner-approval-ref",
            "explicit-owner-1",
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("IDEMPOTENT", p.stdout)

    def test_controlled_failure_rolls_back_immediately(self):
        before_state = self.state.read_bytes()
        before_ledger = self.ledger.read_bytes()
        p = self.freeze(version="v6", env={"PIPELINE_TEST_FAILPOINT": "after_ledger"})
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.state.read_bytes(), before_state)
        self.assertEqual(self.ledger.read_bytes(), before_ledger)
        self.assertFalse((self.ws / "state/transactions/freeze-intent.json").exists())
        self.assertFalse(
            (self.ws / "00-product-truth/accepted-baselines/intent-v6").exists()
        )
        self.assertEqual(self.freeze(version="v6").returncode, 0)

    def test_snapshot_added_file_rejected(self):
        self.assertEqual(self.freeze().returncode, 0)
        dst = self.ws / "00-product-truth/accepted-baselines/intent-v1"
        (dst / "injected.md").write_text("not in approval file set")
        self.checkbad("file-set mismatch")

    def test_stage_records_00A_00B_valid_and_wrong_order_rejected(self):
        l = read(self.ledger)
        l["gates"] = [
            {
                "id": "GATE-1",
                "title": "foundation",
                "from_stage": "00A",
                "to_stage": "01",
                "outcome": "PASS",
                "rationale": "owner reviewed",
            },
            {
                "id": "GATE-2",
                "title": "architecture",
                "from_stage": "01",
                "to_stage": "00B",
                "outcome": "PASS",
                "rationale": "verified",
            },
        ]
        put(self.ledger, l)
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 0)
        l["gates"][0]["to_stage"] = "03"
        put(self.ledger, l)
        self.checkbad("invalid stage transition")
        l["gates"][0].pop("to_stage")
        l["gates"][0]["to_phase"] = 1
        put(self.ledger, l)
        self.checkbad("LEDGER")

    def test_manifest_invalid_enum_rejected_in_all_supported_environments(self):
        s = read(self.state)
        mp = self.ws / "01-system-xray/phase2/investigation-manifest.json"
        manifest = {
            "manifest_version": "4.0",
            "project_id": s["project_id"],
            "source_id": s["source_id"],
            "code_fingerprint": s["code_baseline"]["fingerprint"],
            "intent_version": "UNCONFIRMED",
            "investigations": [
                {
                    "id": "INV-A",
                    "type": "DOMAIN",
                    "title": "test",
                    "scope": "all",
                    "primary_owner": "one",
                    "status": "INVALID_STATUS",
                    "node_ids": [],
                    "flow_ids": [],
                    "related_requirement_ids": [],
                    "path_globs": ["*.py"],
                    "depends_on": [],
                    "wave": 1,
                    "questions": [],
                    "deliverable_dir": "test",
                }
            ],
        }
        put(mp, manifest)
        self.checkbad("MANIFEST")
        shadow = self.root / "shadow"
        shadow.mkdir()
        (shadow / "jsonschema.py").write_text('raise ImportError("deliberate")\n')
        p = cli("check", "--workspace", self.ws, env={"PYTHONPATH": str(shadow)})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("VALIDATION_UNAVAILABLE", p.stdout)

    def test_wp_cycle_and_missing_supersession(self):
        l = read(self.ledger)
        l["work_packages"] = [
            {
                "id": "WP-A",
                "title": "A",
                "status": "PROPOSED",
                "finding_ids": [],
                "acceptance_criteria": [],
                "depends_on": ["WP-B"],
            },
            {
                "id": "WP-B",
                "title": "B",
                "status": "PROPOSED",
                "finding_ids": [],
                "acceptance_criteria": [],
                "depends_on": ["WP-A"],
            },
        ]
        put(self.ledger, l)
        self.checkbad("WP dependency cycle")
        l["work_packages"] = []
        l["requirements"] = [
            {
                "id": "REQ-A",
                "title": "A",
                "statement": "A",
                "status": "SUPERSEDED",
                "acceptance_criteria": [],
                "superseded_by": "REQ-MISSING",
            }
        ]
        put(self.ledger, l)
        self.checkbad("superseded_by REQ-MISSING")

    def test_coordinator_scope_and_conflicts(self):
        self.runok("prepare", "--workspace", self.ws, "--stage", "02", "--coordinator")
        prompt = (self.ws / "launch/START_02_COORDINATOR.md").read_text()
        self.assertIn("COORDINATOR", prompt)
        self.assertNotIn("investigations/NONE/", prompt)
        self.assertNotIn("Work ONLY on investigation `NONE`", prompt)
        fail = cli(
            "prepare",
            "--workspace",
            self.ws,
            "--stage",
            "02",
            "--coordinator",
            "--investigation",
            "INV-A",
        )
        self.assertNotEqual(fail.returncode, 0)
        fail = cli(
            "prepare", "--workspace", self.ws, "--stage", "01", "--work-package", "WP-A"
        )
        self.assertNotEqual(fail.returncode, 0)

    def test_gitless_local_project_source_snapshot(self):
        repo = self.root / "non_git"
        repo.mkdir()
        (repo / "app.swift").write_text("source")
        ws = self.root / "non_git.engineering"
        self.assertEqual(
            cli(
                "init", "--repo", repo, "--workspace", ws, "--name", "NonGit"
            ).returncode,
            0,
        )
        s = read(ws / "state/project-state.json")
        self.assertEqual(s["code_baseline"]["mode"], "FILESYSTEM_SNAPSHOT")
        (repo / "app.swift").write_text("changed")
        p = cli("check", "--workspace", ws)
        self.assertEqual(p.returncode, 3, p.stdout + p.stderr)
        self.assertIn("SOURCE DRIFT", p.stdout)

    def test_project_scoped_evidence_impact_map(self):
        l = read(self.ledger)
        l["evidence"] = [
            {
                "id": "EV-1",
                "title": "source checked",
                "kind": "SOURCE",
                "assertion": "code contains VALUE",
                "collected_at": "2026-11-06T10:00:00Z",
                "source_paths": ["app.py"],
            }
        ]
        put(self.ledger, l)
        (self.repo / "app.py").write_text("VALUE = 3\n")
        p = self.checkbad("SOURCE DRIFT")
        self.assertIn("EV-1", p.stdout)

    def test_manifest_cross_project_reference_and_invalid_inv_cycle(self):
        st = read(self.state)
        p = self.ws / "01-system-xray/phase2/investigation-manifest.json"
        root = {
            "manifest_version": "4.0",
            "project_id": st["project_id"],
            "source_id": st["source_id"],
            "code_fingerprint": st["code_baseline"]["fingerprint"],
            "intent_version": "UNCONFIRMED",
            "investigations": [
                {
                    "id": "INV-A",
                    "title": "A",
                    "type": "DOMAIN",
                    "scope": "s",
                    "primary_owner": "owner",
                    "status": "NOT_STARTED",
                    "node_ids": [],
                    "flow_ids": [],
                    "related_requirement_ids": [],
                    "path_globs": ["app.py"],
                    "depends_on": ["INV-B"],
                    "wave": 1,
                    "questions": ["q"],
                    "deliverable_dir": "02-domain-audits/investigations/INV-A",
                },
                {
                    "id": "INV-B",
                    "title": "B",
                    "type": "END_TO_END",
                    "scope": "s",
                    "primary_owner": "owner",
                    "status": "NOT_STARTED",
                    "node_ids": [],
                    "flow_ids": [],
                    "related_requirement_ids": [],
                    "path_globs": ["app.py"],
                    "depends_on": ["INV-A"],
                    "wave": 2,
                    "questions": ["q"],
                    "deliverable_dir": "02-domain-audits/investigations/INV-B",
                },
            ],
        }
        put(p, root)
        self.checkbad("dependency cycle")
        root["investigations"][1]["depends_on"] = []
        root["project_id"] = "wrong-project"
        put(p, root)
        self.checkbad("MANIFEST: project_id mismatch")

    def test_adr_supersession_cycle(self):
        l = read(self.ledger)

        def adr(i, target):
            return {
                "id": i,
                "title": i,
                "status": "SUPERSEDED",
                "context": "x",
                "decision": "x",
                "rationale": "x",
                "superseded_by": target,
            }

        l["decisions"] = [adr("ADR-A", "ADR-B"), adr("ADR-B", "ADR-A")]
        put(self.ledger, l)
        self.checkbad("decisions supersession dependency cycle")

    def test_explicit_v2_migration_preserves_history(self):
        st = read(self.state)
        lg = read(self.ledger)
        st["schema_version"] = "2.0"
        st["framework_version"] = "2.0"
        st.pop("source_id", None)
        st["code_baseline"] = {
            "branch": st["code_baseline"]["branch"],
            "commit": st["code_baseline"]["commit"],
            "captured_at": "2026-11-06T00:00:00Z",
        }
        lg["schema_version"] = "1.0"
        lg.pop("source_id", None)
        lg["code_baseline"] = {
            "repository": str(self.repo),
            "branch": "main",
            "commit": "a" * 40,
            "scope": "old-git-only",
        }
        put(self.state, st)
        put(self.ledger, lg)
        p = self.runok("migrate-v2", "--workspace", self.ws)
        self.assertIn("MIGRATED", p.stdout)
        self.assertTrue(
            (self.ws / "state/legacy-v2-backup/project-state-v2.json").is_file()
        )
        self.assertTrue((self.ws / "state/project-policy.json").exists())
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 0)

    def test_malformed_type_reports_schema_without_traceback(self):
        l = read(self.ledger)
        l["nodes"] = "not-an-array"
        put(self.ledger, l)
        p = cli("check", "--workspace", self.ws)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("LEDGER:", p.stdout)
        self.assertNotIn("Traceback", p.stdout + p.stderr)
        p = cli("prepare", "--workspace", self.ws, "--stage", "01")
        self.assertNotEqual(p.returncode, 0)
        self.assertNotIn("Traceback", p.stdout + p.stderr)

    def test_source_manifest_swap_detected(self):
        st = read(self.state)
        mp = self.ws / st["code_baseline"]["manifest_path"]
        m = read(mp)
        m["project_id"] = "fake-project"
        put(mp, m)
        self.checkbad("saved source manifest project_id mismatch")

    def test_controlled_failure_after_snapshot_also_rolls_back(self):
        before = self.state.read_bytes()
        p = self.freeze(version="v7", env={"PIPELINE_TEST_FAILPOINT": "after_snapshot"})
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.state.read_bytes(), before)
        self.assertFalse(
            (self.ws / "00-product-truth/accepted-baselines/intent-v7").exists()
        )
        self.assertEqual(self.freeze(version="v7").returncode, 0)

    def test_node_view_preserves_multiple_reality_records(self):
        l = read(self.ledger)
        l["nodes"] = [
            {
                "id": "CMP-auth-as-is",
                "entity_id": "CMP-auth",
                "snapshot_id": "baseline-1",
                "title": "Auth old",
                "kind": "MODULE",
                "reality": "AS_IS",
            },
            {
                "id": "CMP-auth-to-be",
                "entity_id": "CMP-auth",
                "snapshot_id": "intent-v2",
                "title": "Auth new",
                "kind": "MODULE",
                "reality": "TO_BE",
            },
        ]
        put(self.ledger, l)
        p = cli("check", "--workspace", self.ws)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
