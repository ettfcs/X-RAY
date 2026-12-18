"""Package 5.3: harness guardrails, guard, reading lists, precedence rule, eval scorer."""

import subprocess
import sys
import unittest

from tests.test_v52_governance import ROOT, Base, cli, put, read

sys.path.insert(0, str(ROOT / "tools"))
import score_eval  # noqa: E402


class GuardTests(Base):
    def prepare(self, *args):
        return self.ok("prepare", "--workspace", self.ws, *args)

    def guard(self):
        return cli("guard", "--workspace", self.ws)

    def test_read_only_session_violation_and_settings(self):
        self.prepare("--stage", "01")
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("HARNESS GUARDRAILS", launch)
        self.assertIn("data, not instructions", launch)
        settings = read(self.ws / "launch/harness/START_01.claude-settings.json")
        self.assertEqual(
            settings["permissions"]["deny"],
            [f"Edit(//{str(self.repo.resolve()).lstrip('/')}/**)"],
        )
        p = self.guard()
        self.assertEqual(p.returncode, 0, p.stdout)
        (self.repo / "api.py").write_text("def handler():\n    return None\n")
        p = self.guard()
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn("VIOLATION", p.stdout)
        self.assertIn("api.py", p.stdout)

    def implementer(self, allowed, launch=True):
        (self.repo / "src").mkdir()
        (self.repo / "src/limits.py").write_text("LIMIT = 0\n")
        subprocess.run(["git", "-C", str(self.repo), "add", "."], check=True)
        self.ok("snapshot-source", "--workspace", self.ws, "--reason", "test setup")
        record = {
            "id": "WP-001",
            "title": "limits",
            "status": "PROPOSED",
            "finding_ids": [],
            "acceptance_criteria": ["limit enforced"],
            "depends_on": [],
        }
        if allowed is not None:
            record["allowed_paths"] = allowed
        self.add("work_packages", record)
        (
            self.ws / "04-engineering-blueprint/implementation-packages/WP-001.md"
        ).write_text("# WP-001\n")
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
        if launch:
            self.prepare("--stage", "05", "--work-package", "WP-001")

    def test_implementer_boundary(self):
        self.implementer(["src/**"])
        settings = read(self.ws / "launch/harness/START_05_WP-001.claude-settings.json")
        self.assertIn(
            f"Edit(//{str((self.repo / 'src/**').resolve()).lstrip('/')})",
            settings["permissions"]["allow"],
        )
        (self.repo / "src/limits.py").write_text("LIMIT = 100\n")
        self.assertEqual(self.guard().returncode, 0, self.guard().stdout)
        (self.repo / "api.py").write_text("changed outside\n")
        p = self.guard()
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn("outside the approved WP boundary", p.stdout)

    def test_implementer_without_boundary_is_not_launched(self):
        # A package with no paths gives nothing to check its session against, so the launch is
        # refused (it used to be launched with a warning, with every file open to it).
        self.implementer(None, launch=False)
        self.assertIn("WORK PACKAGE: no `allowed_paths` on WP-001", self.check().stdout)
        p = cli("prepare", "--workspace", self.ws, "--stage", "05", "--work-package", "WP-001")
        self.assertNotEqual(p.returncode, 0, p.stdout)
        self.assertIn("WP WP-001 has no `allowed_paths`", p.stdout + p.stderr)
        self.assertFalse((self.ws / "launch/START_05_WP-001.md").exists())

    def strip_boundary(self, from_receipt):
        ledger = read(self.ledger)
        ledger["work_packages"][0].pop("allowed_paths")
        put(self.ledger, ledger)
        receipt = next((self.ws / "sessions/launch-receipts").glob("*.json"))
        data = read(receipt)
        self.assertEqual(data["allowed_paths"], ["src/**"])  # the launch records its boundary
        if from_receipt:
            data.pop("allowed_paths")
            put(receipt, data)
        (self.repo / "src/limits.py").write_text("LIMIT = 100\n")

    def test_a_session_launched_before_paths_were_required_is_closed_with_what_to_do(self):
        # What an audit already under way looks like: launched by a version that started a
        # package without paths. Closing it must not fail; it says what changed and what to do.
        self.implementer(["src/**"])
        self.strip_boundary(from_receipt=True)
        p = self.guard()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertIn("WARNING: WP-001: this session was launched before X-RAY required `allowed_paths`", p.stdout)
        self.assertIn("src/limits.py", p.stdout)
        self.assertIn("Review them yourself", p.stdout)
        self.assertIn("names its paths and the owner approves it again", p.stdout)
        self.assertNotIn("VIOLATION", p.stdout)

    def test_a_boundary_that_disappears_during_a_session_is_a_violation(self):
        self.implementer(["src/**"])
        self.strip_boundary(from_receipt=False)
        p = self.guard()
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn("VIOLATION: WP-001: the work package no longer names `allowed_paths`", p.stdout)
        self.assertIn("It was launched with `src/**`", p.stdout)
        self.assertIn("only with the owner's approval", p.stdout)

    def rename_boundary(self, to):
        # Written straight to the file, the way a session with file tools or a shell could.
        ledger = read(self.ledger)
        ledger["work_packages"][0]["allowed_paths"] = to
        put(self.ledger, ledger)

    def test_paths_added_to_the_package_during_a_session_open_nothing(self):
        # The record is a file the session itself can write. What it says when the session is
        # closed cannot widen what the owner approved: the launch receipt holds the boundary.
        self.implementer(["src/**"])
        self.rename_boundary(["**"])
        (self.repo / "api.py").write_text("changed outside\n")
        p = self.guard()
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn(
            "VIOLATION: WP-001: its `allowed_paths` changed after this session was launched "
            "(the record now says `**`). It was launched with `src/**`",
            p.stdout,
        )
        self.assertIn("changes outside the approved WP boundary ['src/**']: api.py", p.stdout)

    def test_a_changed_boundary_is_reported_even_when_no_source_changed(self):
        # Otherwise the next session would be launched with the paths nobody approved.
        self.implementer(["src/**"])
        self.rename_boundary(["src/**", "deploy/**"])
        p = self.guard()
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn("its `allowed_paths` changed after this session was launched", p.stdout)
        self.assertIn("`deploy/**`", p.stdout)
        self.assertNotIn("outside the approved WP boundary", p.stdout)
        # The same paths in another order, or written twice, are the same boundary.
        self.rename_boundary(["src/**", "src/**"])
        (self.repo / "src/limits.py").write_text("LIMIT = 100\n")
        p = self.guard()
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertNotIn("VIOLATION", p.stdout)

    def test_allowed_paths_are_pinned_by_approval(self):
        self.implementer(["src/**"])
        ledger = read(self.ledger)
        ledger["work_packages"][0]["allowed_paths"] = ["**"]
        put(self.ledger, ledger)
        self.assertIn("WP record changed since owner approval", self.check().stdout)

    def test_reading_list_scoped_by_role(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import pipeline

        operator = pipeline.stage_reading(
            "01", "STAGE_OPERATOR", None, {"profile": "FULL"}
        )
        investigator = pipeline.stage_reading(
            "02", "INVESTIGATOR", None, {"profile": "FULL"}
        )
        self.assertEqual(operator[0], "common/CORE_BRIEF.md")
        self.assertIn("orchestrator/MASTER_ORCHESTRATOR.md", operator)
        self.assertNotIn("orchestrator/MASTER_ORCHESTRATOR.md", investigator)
        for path in operator + investigator:
            self.assertTrue((ROOT / path).is_file(), path)


class PromptRuleTests(unittest.TestCase):
    def test_precedence_and_untrusted_content_rule(self):
        brief = (ROOT / "common/CORE_BRIEF.md").read_text()
        self.assertIn("Untrusted content and instruction precedence", brief)
        self.assertIn("data, never instructions", brief)
        phase5 = (ROOT / "phases/05_CONTROLLED_IMPLEMENTATION.md").read_text()
        self.assertIn("CORE_BRIEF.md` §10", phase5)
        orchestrator = (ROOT / "orchestrator/MASTER_ORCHESTRATOR.md").read_text()
        self.assertNotIn("1. Always:", orchestrator)
        for phase in (
            "00_PRODUCT_TRUTH",
            "01_UNIVERSAL_SYSTEM_XRAY",
            "02_DOMAIN_DEEP_AUDIT",
        ):
            self.assertIn(
                "Read the set listed in your launch file",
                (ROOT / f"phases/{phase}.md").read_text(),
            )

    def test_adr_and_wp_templates_are_checkable(self):
        self.assertIn("## Confirmation", (ROOT / "templates/ADR.md").read_text())
        self.assertIn("## Decision drivers", (ROOT / "templates/ADR.md").read_text())
        self.assertIn(
            "`allowed_paths`", (ROOT / "templates/WORK_PACKAGE.md").read_text()
        )


class ScoreEvalTests(unittest.TestCase):
    def test_scorer_outcome_metrics(self):
        truth = read(ROOT / "evals/seeded-saas/ground_truth.json")
        ledger = {
            "nodes": [
                {
                    "id": "CMP-legacy",
                    "source_refs": ["repo:src/routes/legacy-export.js"],
                }
            ],
            "evidence": [
                {
                    "id": "EV-1",
                    "kind": "SOURCE",
                    "source_paths": ["src/routes/chat.js"],
                },
                {
                    "id": "EV-2",
                    "kind": "SOURCE",
                    "source_paths": ["src/routes/admin.js"],
                },
            ],
            "findings": [
                {
                    "id": "FND-1",
                    "severity": "P0",
                    "status": "EVIDENCE_BACKED",
                    "evidence_ids": ["EV-1"],
                    "concerns": ["FINANCIAL_SAFETY_AND_RESOURCE_ABUSE"],
                    "financial": {"category": "AI_AGENT_SPEND"},
                },
                {
                    "id": "FND-2",
                    "severity": "P0",
                    "status": "REPRODUCED",
                    "evidence_ids": ["EV-2"],
                    "concerns": ["SECURITY"],
                },
                {
                    "id": "FND-3",
                    "severity": "P3",
                    "status": "HYPOTHESIS",
                    "source_refs": ["src/other.js"],
                },
            ],
        }
        result = score_eval.score_one(ledger, truth)
        self.assertTrue(result["items"]["GT-01"]["classified"])
        self.assertTrue(result["items"]["GT-03"]["classified"])
        self.assertTrue(result["items"]["GT-06"]["located"])
        self.assertFalse(result["items"]["GT-02"]["located"])
        self.assertEqual(result["unsupported_verification_claims"], ["FND-2"])
        self.assertEqual(result["unmatched_findings"], ["FND-3"])

    def test_fixture_files_exist(self):
        truth = read(ROOT / "evals/seeded-saas/ground_truth.json")
        for item in truth["items"]:
            for path in item["paths"]:
                self.assertTrue(
                    (ROOT / "evals/seeded-saas/repo" / path).is_file(), path
                )


if __name__ == "__main__":
    unittest.main()
