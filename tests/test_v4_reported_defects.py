"""V4 focused regression cases for independent-review findings 1–9."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/pipeline.py"


def cli(*args):
    return subprocess.run(
        [sys.executable, str(TOOL), *map(str, args)],
        text=True,
        capture_output=True,
        timeout=30,
    )


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        timeout=20,
    )


def load(path):
    return json.loads(path.read_text())


def put(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


class V4ReportedDefects(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "Test")
        git(self.repo, "config", "user.email", "test@example.invalid")
        (self.repo / "app.py").write_text("VALUE=1\n")
        git(self.repo, "add", "app.py")
        git(self.repo, "commit", "-qm", "initial")
        self.ws = self.root / "project.engineering"
        x = cli(
            "init", "--repo", self.repo, "--workspace", self.ws, "--name", "Project"
        )
        self.assertEqual(x.returncode, 0, x.stdout + x.stderr)
        self.state = self.ws / "state/project-state.json"
        self.ledger = self.ws / "project-ledger.json"

    def ok(self, *args):
        x = cli(*args)
        self.assertEqual(x.returncode, 0, x.stdout + x.stderr)
        return x

    def fail(self, *args):
        x = cli(*args)
        self.assertNotEqual(x.returncode, 0, x.stdout + x.stderr)
        self.assertNotIn("Traceback", x.stdout + x.stderr)
        return x

    def test_01_same_content_different_commit_keeps_separate_captures(self):
        (self.repo / "app.py").write_text("VALUE=2\n")
        self.ok(
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "dirty source captured",
        )
        before = load(self.state)["code_baseline"]
        before_file = self.ws / before["manifest_path"]
        git(self.repo, "add", "app.py")
        git(self.repo, "commit", "-qm", "capture same content as commit")
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 3)
        self.ok(
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "same contents at committed HEAD",
        )
        after = load(self.state)["code_baseline"]
        self.assertEqual(before["fingerprint"], after["fingerprint"])
        self.assertNotEqual(before["commit"], after["commit"])
        self.assertNotEqual(before["capture_id"], after["capture_id"])
        self.assertNotEqual(before["manifest_path"], after["manifest_path"])
        self.assertTrue(before_file.exists())
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 0)
        self.assertIn("commit", load(before_file))

    def test_02_lost_gitless_source_never_becomes_empty_baseline(self):
        bare = self.root / "no-git"
        bare.mkdir()
        (bare / "main.swift").write_text("a")
        ws = self.root / "no-git.engineering"
        self.ok("init", "--repo", bare, "--workspace", ws, "--name", "No Git")
        before_s = (ws / "state/project-state.json").read_bytes()
        before_l = (ws / "project-ledger.json").read_bytes()
        before_c = set((ws / "baselines/sources").glob("*.json"))
        bare.rename(self.root / "moved-away")
        a = self.fail("check", "--workspace", ws)
        self.assertIn("SOURCE_MISSING", a.stdout + a.stderr)
        b = self.fail(
            "snapshot-source", "--workspace", ws, "--reason", "should not allow missing"
        )
        self.assertIn("SOURCE_MISSING", b.stdout + b.stderr)
        self.assertEqual(before_s, (ws / "state/project-state.json").read_bytes())
        self.assertEqual(before_l, (ws / "project-ledger.json").read_bytes())
        self.assertEqual(before_c, set((ws / "baselines/sources").glob("*.json")))

    def test_03_foreign_ledger_blocks_rebaseline_before_all_writes(self):
        x = load(self.ledger)
        x["project_id"] = "DIFFERENT"
        put(self.ledger, x)
        old_s = self.state.read_bytes()
        old_l = self.ledger.read_bytes()
        before = set((self.ws / "baselines/sources").iterdir())
        (self.repo / "app.py").write_text("VALUE=44\n")
        a = self.fail(
            "snapshot-source", "--workspace", self.ws, "--reason", "must fail preflight"
        )
        self.assertIn("project_id mismatch", a.stdout + a.stderr)
        self.assertEqual(self.state.read_bytes(), old_s)
        self.assertEqual(self.ledger.read_bytes(), old_l)
        self.assertEqual(before, set((self.ws / "baselines/sources").iterdir()))

    def test_04_submodule_dirty_worktree_is_source_drift(self):
        sub = self.root / "external"
        sub.mkdir()
        git(sub, "init", "-q")
        git(sub, "config", "user.name", "Test")
        git(sub, "config", "user.email", "test@example.invalid")
        (sub / "lib.py").write_text("LIB=1\n")
        git(sub, "add", "lib.py")
        git(sub, "commit", "-qm", "initial")
        git(
            self.repo,
            "-c",
            "protocol.file.allow=always",
            "submodule",
            "add",
            str(sub),
            "vendor/lib",
        )
        git(self.repo, "commit", "-qam", "submodule added")
        self.ok(
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "submodule added to repo",
        )
        before = load(self.state)["code_baseline"]
        stored = load(self.ws / before["manifest_path"])
        self.assertTrue(any(x["type"] == "submodule" for x in stored["files"]))
        self.assertTrue(any(x["path"] == "vendor/lib/lib.py" for x in stored["files"]))
        (self.repo / "vendor/lib/lib.py").write_text("LIB=2\n")
        a = self.fail("check", "--workspace", self.ws)
        self.assertIn("SOURCE DRIFT", a.stdout)
        self.ok(
            "snapshot-source",
            "--workspace",
            self.ws,
            "--reason",
            "submodule nested worktree changed",
        )
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 0)

    def test_05_added_symlink_breaks_approved_snapshot(self):
        doc = self.ws / "00-product-truth/product.md"
        doc.write_text("approved")
        self.ok(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1",
            "--owner-approval-ref",
            "owner-ref-1",
        )
        snap = self.ws / "00-product-truth/accepted-baselines/intent-v1"
        (snap / "added-link.md").symlink_to("product.md")
        a = self.fail("check", "--workspace", self.ws)
        self.assertIn("forbidden symlink", a.stdout)

    def test_06_malformed_manifest_root_type_is_clean_error(self):
        path = self.ws / "01-system-xray/phase2/investigation-manifest.json"
        path.write_text("[]")
        a = self.fail("check", "--workspace", self.ws)
        self.assertIn("MANIFEST:", a.stdout)
        (
            self.assertIn("array", a.stdout.lower())
            if "array" in a.stdout.lower()
            else self.assertIn("object", a.stdout.lower())
        )

    def test_06_wrong_snapshot_metadata_root_type_is_clean_error(self):
        doc = self.ws / "00-product-truth/product.md"
        doc.write_text("approved")
        self.ok(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1",
            "--owner-approval-ref",
            "owner-ref-1",
        )
        snap = self.ws / "00-product-truth/accepted-baselines/intent-v1/manifest.json"
        snap.write_text("[]")
        a = self.fail("check", "--workspace", self.ws)
        self.assertIn("snapshot manifest root", a.stdout)

    def test_07_bundle_body_mutation_detected(self):
        sys.path.insert(0, str(ROOT))
        from tools import build_release as release

        with tempfile.TemporaryDirectory() as td:
            isolated = Path(td)
            (isolated / "common").mkdir()
            (isolated / "common/one.md").write_text("original")
            with mock.patch.object(release, "ROOT", isolated), mock.patch.object(
                release, "FILES", ["common/one.md"]
            ):
                release.bundle()
                self.assertEqual(release.verify_bundle(), (True, None))
                bundle = isolated / "docs/ALL_PROMPTS_ONE_FILE.md"
                bundle.write_text(bundle.read_text().replace("original", "CHANGED"))
                self.assertFalse(release.verify_bundle()[0])
                release.bundle()
                bundle.write_text(
                    bundle.read_text() + "\n<!-- SOURCE-BEGIN duplicate -->\n"
                )
                self.assertFalse(release.verify_bundle()[0])

    def test_08_policy_is_unambiguous(self):
        interview = (ROOT / "common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md").read_text()
        session = (ROOT / "common/03_SESSION_AND_HANDOFF_PROTOCOL.md").read_text()
        phase5 = (ROOT / "phases/05_CONTROLLED_IMPLEMENTATION.md").read_text()
        self.assertNotIn("diye kısa bir onay adımı kullan", interview)
        self.assertIn("do not ask for re-approval of the same decision", interview)
        self.assertIn("only one authorized session writes files at a time", session)
        self.assertIn("Git or a clean worktree is **not required**", phase5)
        self.assertIn("independent", phase5)

    def test_09_wp_template_uses_canonical_lifecycle(self):
        from tools.contract import schema_errors

        tpl = (ROOT / "templates/WORK_PACKAGE.md").read_text()
        self.assertIn(
            "PROPOSED | APPROVED | IN_PROGRESS | DONE | BLOCKED | CANCELLED", tpl
        )
        self.assertNotIn("DRAFT | REVIEW | APPROVED | IN_PROGRESS | VERIFIED", tpl)
        ledger = load(self.ledger)
        ledger["work_packages"] = [
            {
                "id": "WP-A",
                "title": "Example",
                "status": "PROPOSED",
                "finding_ids": [],
                "acceptance_criteria": ["test passes"],
                "depends_on": [],
            }
        ]
        self.assertFalse(schema_errors(ledger, "project-ledger.schema.json"))
        ledger["work_packages"][0]["status"] = "REVIEW"
        self.assertTrue(schema_errors(ledger, "project-ledger.schema.json"))

    def test_v3_migration_restores_legacy_captures(self):
        state = load(self.state)
        ledger = load(self.ledger)
        old_manifest = self.ws / state["code_baseline"]["manifest_path"]
        v3_manifest = load(old_manifest)
        v3_manifest.pop("capture_id", None)
        v3_manifest["version"] = "3.0"
        legacy = (
            self.ws
            / "baselines/sources"
            / ("source-" + v3_manifest["fingerprint"] + ".json")
        )
        put(legacy, v3_manifest)
        state["schema_version"] = "3.0"
        state["framework_version"] = "3.0"
        state["code_baseline"]["manifest_path"] = legacy.relative_to(self.ws).as_posix()
        state["code_baseline"].pop("capture_id", None)
        ledger["schema_version"] = "3.0"
        ledger["code_baseline"]["manifest_path"] = state["code_baseline"][
            "manifest_path"
        ]
        ledger["code_baseline"].pop("capture_id", None)
        put(self.state, state)
        put(self.ledger, ledger)
        # A valid V3 sidecar also uses V3 project policy; the earlier synthetic
        # regression accidentally retained a V4 policy, masking the real defect.
        pp = self.ws / "state/project-policy.json"
        policy = load(pp)
        policy["version"] = "3.0"
        for field in ("profile", "approval_enforcement", "approval_signing"):
            policy.pop(field, None)  # 5.2 additions never existed in V3 policies
        put(pp, policy)
        self.ok("migrate-v3", "--workspace", self.ws)
        self.assertEqual(load(self.state)["schema_version"], "4.0")
        self.assertEqual(cli("check", "--workspace", self.ws).returncode, 0)
        self.assertTrue(legacy.exists())
        self.assertTrue(
            (self.ws / "state/legacy-v3-backup/project-state-v3.json").is_file()
        )


if __name__ == "__main__":
    unittest.main()
