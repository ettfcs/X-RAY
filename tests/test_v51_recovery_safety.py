"""V5.1 hotfix: interrupted migration is never ready and recovery never drops user edits.
Real V3 engine fixture is used; no synthetic V4 downgrade in these tests.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools/pipeline.py"
V3 = ROOT / "tests/fixtures/actual_v3_engine/tools/pipeline.py"


def call(tool, *args, env=None):
    return subprocess.run(
        [sys.executable, str(tool), *map(str, args)],
        capture_output=True,
        text=True,
        timeout=60,
        env={**os.environ, **(env or {})},
    )


def git(path, *args):
    return subprocess.run(
        ["git", "-C", str(path), *args],
        check=True,
        capture_output=True,
        text=True,
        timeout=20,
    )


def read(path):
    return json.loads(path.read_text())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


class RecoverySafetyV51(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        base = Path(td.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        self.ws = base / "repo.engineering"
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Fixture")
        git(self.repo, "config", "user.email", "fixture@example.invalid")
        (self.repo / "main.py").write_text("answer = 42\n")
        git(self.repo, "add", "main.py")
        git(self.repo, "commit", "-qm", "initial")

    def ok(self, tool, *args, env=None):
        p = call(tool, *args, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + "\n" + p.stderr)
        return p

    def bad(self, tool, *args, env=None):
        p = call(tool, *args, env=env)
        self.assertNotEqual(p.returncode, 0, p.stdout + "\n" + p.stderr)
        return p

    def seed_v3(self):
        self.ok(
            V3,
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "Real V3 Project",
        )
        state = read(self.ws / "state/project-state.json")
        manifest = {
            "manifest_version": "3.0",
            "project_id": state["project_id"],
            "source_id": state["source_id"],
            "code_fingerprint": state["code_baseline"]["fingerprint"],
            "code_commit": state["code_baseline"]["commit"],
            "intent_version": "UNCONFIRMED",
            "investigations": [
                {
                    "id": "INV-1",
                    "type": "DOMAIN",
                    "title": "Flow study",
                    "scope": "Core",
                    "primary_owner": "fixture",
                    "status": "NOT_STARTED",
                    "node_ids": [],
                    "flow_ids": [],
                    "related_requirement_ids": [],
                    "path_globs": ["main.py"],
                    "depends_on": [],
                    "wave": 1,
                    "questions": ["What does it do?"],
                    "deliverable_dir": "02-domain-audits/investigations/INV-1",
                }
            ],
        }
        write(self.ws / "01-system-xray/phase2/investigation-manifest.json", manifest)
        (self.ws / "00-product-truth/product.md").write_text(
            "Original product intent.\n"
        )
        self.ok(
            V3,
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1",
            "--owner-approval-ref",
            "approved-in-v3",
            "--approval-state",
            "APPROVED",
        )
        self.ok(V3, "check", "--workspace", self.ws)
        # The older engine did not note the record on this machine; the owner agrees once.
        self.ok(
            CLI,
            "trust-record",
            "--workspace",
            self.ws,
            "--relayed",
            "--statement",
            "fixture: my own audit from the older version",
        )

    def crash_after_full_write(self):
        self.seed_v3()
        p = self.bad(
            CLI,
            "migrate-v3",
            "--workspace",
            self.ws,
            env={"PIPELINE_TEST_FAILPOINT": "crash_migrate_after_verify"},
        )
        self.assertIn("SIMULATED CRASH", p.stderr)
        j = self.ws / "state/transactions/migrate-v3.json"
        self.assertTrue(j.exists())
        self.assertEqual(read(j)["version"], "2")
        self.assertEqual(
            read(self.ws / "state/project-state.json")["schema_version"], "4.0"
        )
        self.assertEqual(read(self.ws / "state/project-policy.json")["version"], "4.0")
        return j

    def targets(self):
        return {
            n: (self.ws / n).read_bytes()
            for n in [
                "state/project-state.json",
                "project-ledger.json",
                "state/project-policy.json",
                "01-system-xray/phase2/investigation-manifest.json",
            ]
        }

    def test_last_write_then_crash_blocks_check_and_prepare_without_launch(self):
        self.crash_after_full_write()
        c = self.bad(CLI, "check", "--workspace", self.ws)
        self.assertIn("PENDING_MIGRATION", c.stdout)
        self.assertIn("TRANSACTIONS", c.stdout)
        a = self.bad(CLI, "prepare", "--workspace", self.ws, "--stage", "00A")
        self.assertIn("PENDING_MIGRATION", a.stderr)
        self.assertFalse((self.ws / "launch/START_00A.md").exists())
        f = self.bad(
            CLI,
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v2",
            "--owner-approval-ref",
            "owner-new",
        )
        self.assertIn("PENDING_MIGRATION", f.stderr)
        self.assertIn(
            "PENDING_MIGRATION", self.ok(CLI, "status", "--workspace", self.ws).stdout
        )

    def test_recovery_after_full_write_no_user_edit_is_safe_and_audited(self):
        journal = self.crash_after_full_write()
        self.ok(CLI, "migrate-v3", "--workspace", self.ws)
        self.assertFalse(journal.exists())
        self.ok(CLI, "check", "--workspace", self.ws)
        self.ok(CLI, "prepare", "--workspace", self.ws, "--stage", "01")
        receipts = list((self.ws / "sessions/launch-receipts").glob("*.json"))
        self.assertEqual(len(receipts), 1)
        self.assertEqual(read(receipts[0])["instruction_package_version"], "5.4")
        self.assertTrue(
            list((self.ws / "state/transactions/recovery-history").glob("*.json"))
        )
        self.assertTrue(
            list(
                (self.ws / "state/transactions/recovery-history").glob(
                    "*legacy-v3-backup"
                )
            )
        )
        self.assertTrue((self.ws / "state/legacy-v3-backup").exists())

    def test_crash_after_ledger_still_visible_under_invalid_mixed_schema(self):
        self.seed_v3()
        self.bad(
            CLI,
            "migrate-v3",
            "--workspace",
            self.ws,
            env={"PIPELINE_TEST_FAILPOINT": "crash_migrate_after_ledger"},
        )
        out = self.bad(CLI, "check", "--workspace", self.ws)
        self.assertIn("PENDING_MIGRATION", out.stdout)
        self.bad(CLI, "prepare", "--workspace", self.ws, "--stage", "01")
        self.ok(CLI, "migrate-v3", "--workspace", self.ws)
        self.ok(CLI, "check", "--workspace", self.ws)

    def test_policy_ledger_manifest_user_change_refuses_all_rollback(self):
        for target in (
            "state/project-policy.json",
            "project-ledger.json",
            "01-system-xray/phase2/investigation-manifest.json",
        ):
            with self.subTest(target=target):
                if self.ws.exists():
                    import shutil

                    shutil.rmtree(self.ws)
                journal = self.crash_after_full_write()
                target_path = self.ws / target
                current = read(target_path)
                if "project-policy" in target:
                    current["max_helper_agents"] = 1
                    current["policy_source"] = "updated by user after crash"
                elif "project-ledger" in target:
                    current["generated_at"] = "user-change-after-crash"
                else:
                    current["investigations"][0]["questions"].append(
                        "Owner new requirement?"
                    )
                write(target_path, current)
                original = self.targets()
                journal_bytes = journal.read_bytes()
                failure = self.bad(CLI, "migrate-v3", "--workspace", self.ws)
                self.assertIn("MIGRATION_RECOVERY_CONFLICT", failure.stderr)
                self.assertIn(target, failure.stderr)
                self.assertEqual(
                    self.targets(),
                    original,
                    "Recovery must validate ALL targets before any overwrite",
                )
                self.assertEqual(journal.read_bytes(), journal_bytes)
                self.assertFalse(
                    (self.ws / "state/transactions/recovery-history").exists()
                )
                self.assertIn(
                    "PENDING_MIGRATION",
                    self.bad(CLI, "check", "--workspace", self.ws).stdout,
                )

    def test_legacy_journal_without_after_blocks_ambiguous_recovery(self):
        journal = self.crash_after_full_write()
        old = read(journal)
        old["version"] = "1"
        old.pop("after")
        write(journal, old)
        saved = self.targets()
        journal_before = journal.read_bytes()
        p = self.bad(CLI, "migrate-v3", "--workspace", self.ws)
        self.assertIn("MIGRATION_RECOVERY_CONFLICT", p.stderr)
        self.assertEqual(saved, self.targets())
        self.assertEqual(journal.read_bytes(), journal_before)

    def test_clean_v51_init_and_session_receipt_track_three_versions(self):
        self.ok(
            CLI,
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "New V5.1 Project",
        )
        state = read(self.ws / "state/project-state.json")
        self.assertEqual(state["schema_version"], "4.0")
        self.assertEqual(state["framework_version"], "5.4")
        self.assertEqual(state["instruction_package_version"], "5.4")
        self.ok(CLI, "prepare", "--workspace", self.ws, "--stage", "00A")
        path = self.ws / "launch/START_00A.md"
        contents = path.read_text()
        self.assertIn("instruction package in use: `5.4`", contents)
        self.assertIn("CLI engine version in use: `5.4`", contents)
        import hashlib

        receipts = list((self.ws / "sessions/launch-receipts").glob("*.json"))
        self.assertEqual(len(receipts), 1)
        receipt = read(receipts[0])
        self.assertEqual(receipt["schema_version"], "4.0")
        self.assertEqual(
            receipt["launch_sha256"], hashlib.sha256(path.read_bytes()).hexdigest()
        )
        self.assertEqual(
            receipt["consolidated_instruction_sha256"],
            hashlib.sha256((ROOT / "docs/ALL_PROMPTS_ONE_FILE.md").read_bytes()).hexdigest(),
        )
        self.ok(CLI, "prepare", "--workspace", self.ws, "--stage", "00A")
        self.assertEqual(
            len(list((self.ws / "sessions/launch-receipts").glob("*.json"))), 2
        )
        self.ok(CLI, "check", "--workspace", self.ws)


if __name__ == "__main__":
    unittest.main()
