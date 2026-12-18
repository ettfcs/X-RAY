"""V4.1 findings: true V3 migration, capture metadata, init retry, extracted ZIP."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V4 = ROOT / "tools/pipeline.py"
V3 = ROOT / "tests/fixtures/actual_v3_engine/tools/pipeline.py"


def run(tool, *args, timeout=45):
    return subprocess.run(
        [sys.executable, str(tool), *map(str, args)],
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *map(str, args)],
        text=True,
        capture_output=True,
        check=True,
        timeout=20,
    )


def read(p):
    return json.loads(p.read_text())


def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2) + "\n")


class V41FinalFindings(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        self.repo = self.home / "project"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Fixture")
        git(self.repo, "config", "user.email", "fixture@example.invalid")
        (self.repo / "main.py").write_text("A = 1\n")
        git(self.repo, "add", "main.py")
        git(self.repo, "commit", "-qm", "initial")
        self.ws = self.home / "project.engineering"

    def ok(self, tool, *args):
        p = run(tool, *args)
        self.assertEqual(p.returncode, 0, p.stdout + "\n" + p.stderr)
        return p

    def bad(self, tool, *args):
        p = run(tool, *args)
        self.assertNotEqual(p.returncode, 0, p.stdout + "\n" + p.stderr)
        return p

    def init(self, tool):
        self.ok(
            tool,
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "LocalProject",
        )
        if tool != V4:
            # A record made by an older engine is not on this machine's list of known
            # records; the owner agrees to it once before the current engine uses it.
            self.ok(
                V4,
                "trust-record",
                "--workspace",
                self.ws,
                "--relayed",
                "--statement",
                "fixture: my own audit from the older version",
            )

    def manifest(self, version):
        st = read(self.ws / "state/project-state.json")
        x = {
            "manifest_version": version,
            "project_id": st["project_id"],
            "source_id": st["source_id"],
            "code_fingerprint": st["code_baseline"]["fingerprint"],
            "code_commit": st["code_baseline"]["commit"],
            "intent_version": st["intent_baseline"]["version"] or "UNCONFIRMED",
            "investigations": [
                {
                    "id": "INV-LEGACY",
                    "type": "DOMAIN",
                    "title": "Historic legacy study",
                    "scope": "initial",
                    "primary_owner": "fixture",
                    "status": "NOT_STARTED",
                    "node_ids": [],
                    "flow_ids": [],
                    "related_requirement_ids": [],
                    "path_globs": ["main.py"],
                    "depends_on": [],
                    "wave": 1,
                    "questions": ["How does it work?"],
                    "deliverable_dir": "02-domain-audits/investigations/INV-LEGACY",
                }
            ],
        }
        p = self.ws / "01-system-xray/phase2/investigation-manifest.json"
        write(p, x)
        return p

    def test_01_real_v3_policy_manifest_approved_docs_migrate_and_recheck(self):
        self.init(V3)
        pol = self.ws / "state/project-policy.json"
        old_pol = read(pol)
        old_pol.update(
            max_helper_agents=1,
            max_independent_reviews_per_deliverable=0,
            policy_source="team settings",
        )
        write(pol, old_pol)
        (self.ws / "00-product-truth/product.md").write_text(
            "Owner decision X, approved\n"
        )
        self.ok(
            V3,
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1",
            "--owner-approval-ref",
            "owner-2026",
            "--approval-state",
            "APPROVED",
        )
        mp = self.manifest("3.0")
        self.ok(V3, "check", "--workspace", self.ws)
        snap = self.ws / "00-product-truth/accepted-baselines/intent-v1/manifest.json"
        snap_hash = snap.read_bytes()
        old_manifest = mp.read_bytes()
        old_state = (self.ws / "state/project-state.json").read_bytes()
        self.ok(V4, "migrate-v3", "--workspace", self.ws)
        self.ok(V4, "check", "--workspace", self.ws)
        self.assertEqual(read(pol)["version"], "4.0")
        self.assertEqual(read(pol)["policy_source"], "team settings")
        self.assertEqual(read(pol)["max_helper_agents"], 1)
        self.assertEqual(read(pol)["max_independent_reviews_per_deliverable"], 0)
        self.assertEqual(read(mp)["manifest_version"], "4.0")
        self.assertEqual(snap.read_bytes(), snap_hash)
        backup = self.ws / "state/legacy-v3-backup"
        self.assertEqual((backup / "project-state-v3.json").read_bytes(), old_state)
        self.assertEqual(
            (backup / "investigation-manifest-v3.json").read_bytes(), old_manifest
        )
        self.assertEqual(
            read(self.ws / "state/project-state.json")["intent_baseline"][
                "approval_state"
            ],
            "APPROVED",
        )
        # Idempotence: no mutation on second call.
        seen = {
            p.relative_to(self.ws).as_posix(): p.read_bytes()
            for p in [
                pol,
                mp,
                self.ws / "state/project-state.json",
                self.ws / "project-ledger.json",
            ]
        }
        self.assertIn(
            "ALREADY V4", self.ok(V4, "migrate-v3", "--workspace", self.ws).stdout
        )
        self.assertEqual(
            seen,
            {
                p.relative_to(self.ws).as_posix(): p.read_bytes()
                for p in [
                    pol,
                    mp,
                    self.ws / "state/project-state.json",
                    self.ws / "project-ledger.json",
                ]
            },
        )

    def test_01_incomplete_old_v4_migration_is_repairable(self):
        self.init(V3)
        mp = self.manifest("3.0")
        self.ok(V4, "migrate-v3", "--workspace", self.ws)
        p = self.ws / "state/project-policy.json"
        oldp = read(p)
        oldp["version"] = "3.0"
        write(p, oldp)
        oldm = read(mp)
        oldm["manifest_version"] = "3.0"
        write(mp, oldm)
        x = self.bad(V4, "check", "--workspace", self.ws)
        self.assertIn("POLICY:", x.stdout)
        self.assertIn("MANIFEST:", x.stdout)
        self.assertIn(
            "REPAIRED", self.ok(V4, "migrate-v3", "--workspace", self.ws).stdout
        )
        self.ok(V4, "check", "--workspace", self.ws)

    def test_01_invalid_v3_manifest_fails_before_writes(self):
        self.init(V3)
        mp = self.manifest("3.0")
        mf = read(mp)
        mf["investigations"][0]["status"] = "INVALID"
        write(mp, mf)
        before = (self.ws / "state/project-state.json").read_bytes()
        x = self.bad(V4, "migrate-v3", "--workspace", self.ws)
        self.assertIn("V3 investigation manifest invalid", x.stderr)
        self.assertEqual((self.ws / "state/project-state.json").read_bytes(), before)
        self.assertFalse((self.ws / "state/legacy-v3-backup").exists())

    def test_02_a_to_b_to_a_with_staged_index(self):
        self.init(V4)
        before = read(self.ws / "state/project-state.json")["code_baseline"]
        (self.repo / "main.py").write_text("A = 2\n")
        git(self.repo, "add", "main.py")
        self.ok(
            V4,
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "B staged and in worktree",
        )
        b = read(self.ws / "state/project-state.json")["code_baseline"]
        self.assertNotEqual(before["capture_id"], b["capture_id"])
        (self.repo / "main.py").write_text("A = 1\n")  # index still has B
        self.ok(
            V4,
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "A restored in worktree, B remains staged",
        )
        a = read(self.ws / "state/project-state.json")["code_baseline"]
        self.assertEqual(a["capture_id"], before["capture_id"])
        self.assertEqual(a["manifest_path"], before["manifest_path"])
        self.ok(V4, "check", "--workspace", self.ws)
        self.assertIn("M", git(self.repo, "status", "--short").stdout)
        self.assertTrue((self.ws / b["manifest_path"]).is_file())

    def test_03_init_failed_submodule_retry_same_workspace(self):
        outside = self.home / "external"
        outside.mkdir()
        git(outside, "init", "-q")
        git(outside, "config", "user.name", "Fixture")
        git(outside, "config", "user.email", "fixture@example.invalid")
        (outside / "src.py").write_text("X = 1\n")
        git(outside, "add", "src.py")
        git(outside, "commit", "-qm", "initial")
        git(
            self.repo,
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "add",
            str(outside),
            "external",
        )
        git(self.repo, "commit", "-qam", "submodule added")
        git(self.repo, "submodule", "deinit", "-f", "external")
        x = self.bad(
            V4,
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "LocalProject",
        )
        self.assertIn("SUBMODULE_", x.stderr)
        self.assertFalse(self.ws.exists() and any(self.ws.iterdir()))
        git(
            self.repo,
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "update",
            "--init",
            "external",
        )
        self.ok(
            V4,
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "LocalProject",
        )
        self.ok(V4, "check", "--workspace", self.ws)

    def test_04_documented_discovery_works_in_extract(self):
        # The release verifier actually extracts ZIP. This asserts the needed layout.
        self.assertTrue((ROOT / "tests/__init__.py").is_file())
        p = subprocess.run(
            [
                sys.executable,
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-t",
                ".",
                "-p",
                "test_bundle.py",
                "-v",
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_05_interview_rule_consistency(self):
        text = (ROOT / "common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md").read_text()
        ledger = (ROOT / "templates/QUESTION_AND_DECISION_LEDGER.md").read_text()
        self.assertNotIn("kullanıcı bugün açıkça doğrulamadıkça", text)
        self.assertNotIn(
            "ACCEPTED requires explicit approval of resulting exact statement", ledger
        )
        self.assertIn("do not ask for re-approval of the same decision", text)
        self.assertIn("previously accepted", ledger.lower())

    def test_01_migration_crash_retry(self):
        import os

        self.init(V3)
        mp = self.manifest("3.0")
        crash = subprocess.run(
            [sys.executable, str(V4), "migrate-v3", "--workspace", str(self.ws)],
            text=True,
            capture_output=True,
            timeout=45,
            env={**os.environ, "PIPELINE_TEST_FAILPOINT": "crash_migrate_after_ledger"},
        )
        self.assertNotEqual(crash.returncode, 0)
        self.assertTrue((self.ws / "state/transactions/migrate-v3.json").exists())
        self.ok(V4, "migrate-v3", "--workspace", self.ws)
        self.ok(V4, "check", "--workspace", self.ws)
        self.assertEqual(read(mp)["manifest_version"], "4.0")
        self.assertFalse((self.ws / "state/transactions/migrate-v3.json").exists())


if __name__ == "__main__":
    unittest.main()
