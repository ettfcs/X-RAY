import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools" / "pipeline.py"


def run(*args, ok=True):
    p = subprocess.run(
        [sys.executable, str(TOOL), *map(str, args)], text=True, capture_output=True
    )
    if ok and p.returncode:
        raise AssertionError(p.stdout + "\n" + p.stderr)
    return p


class TestPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name)
        self.repo = self.p / "Project_A"
        self.repo.mkdir()
        self.repo.joinpath("main.txt").write_text("code untouched\n")
        self.ws = self.p / "Project_A.engineering"
        run(
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "Project A",
            # Hand-written approvals below; enforcement is tested in test_v52_governance.py.
            "--approval-enforcement",
            "LEGACY",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_and_no_repo_mutation(self):
        self.assertEqual(self.repo.joinpath("main.txt").read_text(), "code untouched\n")
        self.assertFalse(
            any(x.name.endswith(".engineering") for x in self.repo.iterdir())
        )
        state = json.loads((self.ws / "state/project-state.json").read_text())
        self.assertEqual(state["project_name"], "Project A")
        self.assertTrue(state["manual_stage_selection"])
        self.assertEqual(run("check", "--workspace", self.ws).returncode, 0)

    def test_prepare_per_stage_does_not_advance_state(self):
        state0 = (self.ws / "state/project-state.json").read_bytes()
        for s in ["00A", "01", "00B", "03", "04", "06"]:
            out = run("prepare", "--workspace", self.ws, "--stage", s)
            self.assertIn("No stage was started automatically", out.stdout)
            prompt = (self.ws / "launch" / f"START_{s}.md").read_text()
            self.assertIn(str(self.repo), prompt)
            self.assertIn("NEVER automatically start", prompt)
        self.assertEqual(state0, (self.ws / "state/project-state.json").read_bytes())

    def test_requires_scoped_stages(self):
        self.assertNotEqual(
            run(
                "prepare", "--workspace", self.ws, "--stage", "02", ok=False
            ).returncode,
            0,
        )
        self.assertNotEqual(
            run(
                "prepare", "--workspace", self.ws, "--stage", "05", ok=False
            ).returncode,
            0,
        )
        self.assertNotEqual(
            run(
                "prepare",
                "--workspace",
                self.ws,
                "--stage",
                "02",
                "--investigation",
                "INV-001",
                ok=False,
            ).returncode,
            0,
        )
        self.assertNotEqual(
            run(
                "prepare",
                "--workspace",
                self.ws,
                "--stage",
                "05",
                "--work-package",
                "WP-001",
                ok=False,
            ).returncode,
            0,
        )
        state = json.loads((self.ws / "state/project-state.json").read_text())
        ledger = json.loads((self.ws / "project-ledger.json").read_text())
        manifest = {
            "manifest_version": "4.0",
            "project_id": state["project_id"],
            "source_id": state["source_id"],
            "code_fingerprint": state["code_baseline"]["fingerprint"],
            "intent_version": "UNCONFIRMED",
            "investigations": [
                {
                    "id": "INV-001",
                    "type": "DOMAIN",
                    "title": "sample",
                    "scope": "sample",
                    "primary_owner": "one",
                    "status": "NOT_STARTED",
                    "node_ids": [],
                    "flow_ids": [],
                    "related_requirement_ids": [],
                    "path_globs": ["*.txt"],
                    "depends_on": [],
                    "wave": 1,
                    "questions": [],
                    "deliverable_dir": "02-domain-audits/investigations/INV-001",
                }
            ],
        }
        (self.ws / "01-system-xray/phase2/investigation-manifest.json").write_text(
            json.dumps(manifest)
        )
        ledger["work_packages"].append(
            {
                "id": "WP-001",
                "title": "approved sample",
                "status": "APPROVED",
                "approved_by": "explicit-owner",
                "finding_ids": [],
                "acceptance_criteria": [],
                "depends_on": [],
                "allowed_paths": ["*.txt"],
            }
        )
        (self.ws / "project-ledger.json").write_text(json.dumps(ledger))
        state["stages"]["04"]["gate"] = "PASS"
        state["stages"]["04"]["artifacts"] = [
            "04-engineering-blueprint/implementation-packages/WP-001.md"
        ]
        (self.ws / "state/project-state.json").write_text(json.dumps(state))
        (
            self.ws / "04-engineering-blueprint/implementation-packages/WP-001.md"
        ).write_text("# Approved WP-001\n")
        run(
            "prepare",
            "--workspace",
            self.ws,
            "--stage",
            "02",
            "--investigation",
            "INV-001",
        )
        run(
            "prepare",
            "--workspace",
            self.ws,
            "--stage",
            "05",
            "--work-package",
            "WP-001",
        )
        self.assertTrue((self.ws / "launch/START_02_INV-001.md").exists())
        self.assertTrue((self.ws / "launch/START_05_WP-001.md").exists())

    def test_does_not_overwrite_existing_project(self):
        p = run(
            "init",
            "--repo",
            self.repo,
            "--workspace",
            self.ws,
            "--name",
            "Project A",
            ok=False,
        )
        self.assertNotEqual(p.returncode, 0)

    def test_freeze_requires_approval_and_no_overwrite(self):
        p = self.ws / "00-product-truth/product-constitution.md"
        p.write_text("Owner accepted product constitution\n")
        p0 = run("freeze-intent", "--workspace", self.ws, "--version", "v1.0", ok=False)
        self.assertNotEqual(p0.returncode, 0)
        run(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v1.0",
            "--owner-approval-ref",
            "owner-confirmation-2026-11-06",
        )
        snap = self.ws / "00-product-truth/accepted-baselines/intent-v1.0"
        self.assertTrue((snap / "manifest.json").is_file())
        saved = (snap / "product-constitution.md").read_text()
        p.write_text("a changed draft\n")
        self.assertEqual((snap / "product-constitution.md").read_text(), saved)
        self.assertEqual(run("check", "--workspace", self.ws).returncode, 0)
        self.assertNotEqual(
            run(
                "freeze-intent",
                "--workspace",
                self.ws,
                "--version",
                "v1.0",
                "--owner-approval-ref",
                "same",
                ok=False,
            ).returncode,
            0,
        )

    def test_freeze_detects_tampered_document(self):
        p = self.ws / "00-product-truth/product-constitution.md"
        p.write_text("Approved draft\n")
        run(
            "freeze-intent",
            "--workspace",
            self.ws,
            "--version",
            "v2.0",
            "--owner-approval-ref",
            "explicit-owner-approval-record",
        )
        snap = self.ws / "00-product-truth/accepted-baselines/intent-v2.0"
        (snap / "product-constitution.md").write_text("TAMPERED")
        outcome = run("check", "--workspace", self.ws, ok=False)
        self.assertNotEqual(outcome.returncode, 0)
        self.assertIn("hash changed", outcome.stdout)

    def test_empty_ledger_has_no_fictitious_facts(self):
        ledger = json.loads((self.ws / "project-ledger.json").read_text())
        self.assertEqual(
            ledger["project_id"],
            json.loads((self.ws / "state/project-state.json").read_text())[
                "project_id"
            ],
        )
        for group in (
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
            "coverage",
        ):
            self.assertEqual(ledger[group], [])
        tool = Path(__file__).resolve().parents[1] / "tools" / "validate_ledger.py"
        p = subprocess.run(
            [sys.executable, str(tool), str(self.ws / "project-ledger.json")],
            capture_output=True,
            text=True,
        )
        # Validator requires optional `jsonschema`; test only when available
        try:
            import jsonschema  # noqa: F401 (availability probe)
        except ImportError:
            return
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_workspace_isolation(self):
        repo2 = self.p / "Project_B"
        repo2.mkdir()
        ws2 = self.p / "Project_B.engineering"
        run("init", "--repo", repo2, "--workspace", ws2, "--name", "Project B")
        self.assertNotEqual(
            json.loads((ws2 / "state/project-state.json").read_text())["project_id"],
            json.loads((self.ws / "state/project-state.json").read_text())[
                "project_id"
            ],
        )
        self.assertNotEqual(ws2, self.ws)
        run("prepare", "--workspace", ws2, "--stage", "00A")
        self.assertNotIn("Project_A", (ws2 / "launch/START_00A.md").read_text())


if __name__ == "__main__":
    unittest.main()
