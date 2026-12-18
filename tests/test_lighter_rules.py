#!/usr/bin/env python3
"""Ask by what is at stake, read the source once: what a source answers goes to the owner
as one confirm list, an interview stage cannot close on a line they have not replied to,
and a project small enough for one session gets one sweep instead of one investigation
per audit area."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_v52_governance import ROOT
from tests.test_v54_usability import Front

sys.path.insert(0, str(ROOT / "tools"))
import pipeline  # noqa: E402
import scan as scanner  # noqa: E402

LINE = {
    "id": "CL-001",
    "statement": "Anyone can call the chat endpoint without signing in.",
    "basis": "IMPLEMENTATION_DERIVED: server/routes/chat.js:5",
    "touches": "MONEY",
    "owner_reply": "",
}


class ConfirmListGateTests(Front):
    profile = "FULL"

    def write(self, payload):
        path = self.ws / pipeline.CONFIRM_LIST
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")

    def test_an_interview_stage_cannot_close_on_a_line_the_owner_has_not_answered(self):
        self.write({"lines": [LINE, dict(LINE, id="CL-002", owner_reply="CONFIRMED")]})
        refused = self.x("stage", "--stage", "00A", "--status", "COMPLETE")
        self.assertEqual(refused.returncode, 1, refused.stdout + refused.stderr)
        for needle in ("CL-001", "confirm-list line(s) have no reply from the owner", "owner_reply", "--status PARTIAL"):
            self.assertIn(needle, refused.stderr)
        self.assertNotIn("CL-002", refused.stderr)
        self.ok("stage", "--stage", "00A", "--status", "PARTIAL")
        self.write({"lines": [dict(LINE, owner_reply="CORRECTED: only signed-in users may call it")]})
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")

    def test_a_blank_reply_or_a_broken_list_does_not_count(self):
        self.write({"lines": [dict(LINE, owner_reply="   ")]})
        self.assertEqual(self.x("stage", "--stage", "00B", "--status", "COMPLETE").returncode, 1)
        self.write("{not json")
        broken = self.x("stage", "--stage", "00A", "--status", "COMPLETE")
        self.assertEqual(broken.returncode, 1, broken.stdout + broken.stderr)
        self.assertIn("not valid JSON", broken.stderr)

    def test_no_list_and_other_stages_are_not_held(self):
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")
        self.write({"lines": [LINE]})
        self.ok("stage", "--stage", "01", "--status", "COMPLETE")  # only interviews are held

    def test_a_reply_in_none_of_the_four_forms_holds_the_stage(self):
        # "OK", a verdict without the owner's words, and a yes with words tucked behind CONFIRMED.
        for n, reply in enumerate(("OK", "CORRECTED:", "REJECTED:   ", "CONFIRMED: yes, and the same holds for the mobile app"), 1):
            self.write({"lines": [dict(LINE, id=f"CL-00{n}", owner_reply=reply), dict(LINE, id="CL-009", owner_reply="CONFIRMED")]})
            refused = self.x("stage", "--stage", "00A", "--status", "COMPLETE")
            self.assertEqual(refused.returncode, 1, reply + refused.stdout + refused.stderr)
            for needle in (f"CL-00{n}", "in none of the four forms", "`ADDED: <their words>`"):
                self.assertIn(needle, refused.stderr)
            self.assertNotIn("CL-009", refused.stderr)

    def test_a_yes_that_says_more_keeps_the_owners_words(self):
        self.write(
            {
                "lines": [
                    dict(LINE, owner_reply="ADDED: Yes, and the same holds for the mobile app."),
                    dict(LINE, id="CL-002", owner_reply="REJECTED: I do not know, ask me again.\nSecond line."),
                    dict(LINE, id="CL-003", owner_reply="CONFIRMED"),
                ]
            }
        )
        self.assertEqual(pipeline.confirm_list_unreadable(self.ws), [])
        self.ok("stage", "--stage", "00B", "--status", "COMPLETE")


STATEMENTS = """# Derived statements

- **DS-001.** DERIVED from Q-00A-02: Free and paying users have the same daily limit.
- **DS-002.** DERIVED from CL-004, DS-001: Exports are not part of the first release.
"""


class DerivedStatementTests(Front):
    """What follows from the owner's answers is written down without asking. The owner still
    reads it, and can correct it after the stage that wrote it has closed."""

    profile = "FULL"

    def statements(self):
        path = self.ws / pipeline.DERIVED_STATEMENTS
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(STATEMENTS, encoding="utf-8")

    def test_the_owner_corrects_a_statement_after_its_stage_has_closed(self):
        self.statements()
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")
        self.assertEqual(pipeline.derived_statement_ids(self.ws), ["DS-001", "DS-002"])
        self.assertIn('2 derived statement(s)', self.ok("answer"))
        self.ok("config", "owner", "Ada Owner")
        words = "Not right: exports belong to the first release."
        code, out = self.tty("answer", "DS-002", words, typed=[])
        self.assertEqual(code, 0, out)
        self.assertIn("RECORDED the owner's correction to DS-002", out)
        log = (self.ws / "00-product-truth/owner-answers.md").read_text(encoding="utf-8")
        for needle in ("## DS-002", "Correction to derived statement DS-002", words, "Ada Owner"):
            self.assertIn(needle, log)
        # No ledger record is made of it, and the stage stays closed: no further interview session.
        ledger = json.loads((self.ws / "project-ledger.json").read_text(encoding="utf-8"))
        self.assertEqual(ledger["unknowns"], [])
        # The next session is pointed at the correction by its launch file.
        self.ok("run", "01")
        launch = " ".join((self.ws / "launch/START_01.md").read_text(encoding="utf-8").split())
        self.assertIn("owner-answers.md", launch)
        self.assertIn("where one corrects a derived statement the owner's words hold", launch)

    def test_only_the_owner_and_only_a_statement_on_file(self):
        self.statements()
        unknown = self.tty("answer", "DS-009", "x", typed=[])
        self.assertEqual(unknown[0], 1, unknown[1])
        self.assertIn("DS-009 is not a derived statement", unknown[1])
        # A session without the owner's terminal cannot write the owner's words (channel is TERMINAL).
        agent = self.x("answer", "DS-001", "x")
        self.assertEqual(agent.returncode, 1, agent.stdout + agent.stderr)
        self.assertIn("ANSWER_REFUSED", agent.stderr)
        self.assertFalse((self.ws / "00-product-truth/owner-answers.md").exists())

    def test_closing_an_interview_session_says_the_owner_reads_them(self):
        self.ok("run", "00A")
        self.assertNotIn("READ-BACK", self.ok("done"))
        self.ok("run", "00A")
        self.statements()
        out = self.ok("done")
        self.assertIn("READ-BACK", out)
        self.assertIn("2 derived statement(s)", out)
        self.assertIn("xray answer <DS-ID>", out)


class SizeTests(unittest.TestCase):
    def scan(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for rel, text in files.items():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(text, encoding="utf-8")
            return scanner.scan(repo, sorted(files))

    def test_a_small_project_fits_one_session(self):
        result = self.scan({"app/main.py": "print('hi')\n", "README.md": "# app\n"})
        self.assertEqual(result["size"]["source_files"], 1)
        self.assertTrue(result["size"]["fits_one_session"])
        text = scanner.render(result)
        self.assertIn("## Size", text)
        self.assertIn("fits one session's reading", text)

    def test_a_large_project_does_not(self):
        result = self.scan({"app/big.py": "x = 1\n" * (scanner.ONE_SESSION_LINES + 1)})
        self.assertFalse(result["size"]["fits_one_session"])
        self.assertIn("planned per area", scanner.size_line(result["size"]))

    def test_a_file_the_scan_cannot_count_switches_the_rule_off(self):
        result = self.scan({"app/main.py": "print('hi')\n", "app/engine.xyzlang": "do things\n"})
        self.assertEqual(result["size"]["files_not_counted"], 1)
        self.assertFalse(result["size"]["fits_one_session"])
        self.assertIn("size not established", scanner.size_line(result["size"]))


class SweepReadingTests(unittest.TestCase):
    def test_a_sweep_that_lists_several_areas_is_given_the_areas_file(self):
        files = pipeline.stage_reading(
            "02", "INVESTIGATOR", {"concerns": ["SECURITY", "DEAD_CODE"]}, {"profile": "FULL"}
        )
        self.assertIn(pipeline.AREAS_FILE, files)
        self.assertNotIn("common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md", files)
        money = pipeline.stage_reading(
            "02", "INVESTIGATOR", {"concerns": [pipeline.FINANCIAL]}, {"profile": "FULL"}
        )
        self.assertIn("common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md", money)
        derived = pipeline.stage_reading("02", "INVESTIGATOR", {"project_areas": ["GAME_SAVES"]}, {"profile": "FULL"})
        self.assertIn(pipeline.AREAS_FILE, derived)
        plain = pipeline.stage_reading("02", "INVESTIGATOR", {"type": "DOMAIN"}, {"profile": "FULL"})
        self.assertNotIn(pipeline.AREAS_FILE, plain)

    def test_the_manifest_schema_takes_the_plural_fields(self):
        schema = json.loads((ROOT / "schemas/investigation-manifest.schema.json").read_text(encoding="utf-8"))
        props = schema["properties"]["investigations"]["items"]["properties"]
        self.assertEqual(props["concerns"]["items"]["enum"], props["concern"]["enum"])
        self.assertIn("project_areas", props)


class LighterRuleTextTests(unittest.TestCase):
    """Anchors only: how a model acts on these texts is not run here."""

    def text(self, rel):
        return " ".join((ROOT / rel).read_text(encoding="utf-8").split())

    def test_the_engine_says_which_questions_exist(self):
        engine = self.text("common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md")
        for needle in (
            "## D2. Which questions exist",
            "A source answers it",
            "It follows from what the owner said",
            "One decision is one question",
            "The answer changes nothing in this audit",
            "A round that adds none ends the interview",
            "**The confirm list.**",
            "confirm-list.json",
            "high-stake",
        ):
            self.assertIn(needle, engine)
        # A yes that says more has its own form, and a derived statement can be corrected late.
        for needle in (
            "`ADDED: <their words>`",
            "never shorten such a reply to `CONFIRMED`",
            "`DS-001. DERIVED from <refs>: <statement>`",
            "The owner reads every derived statement",
            "no further session of the interview is started for it",
        ):
            self.assertIn(needle, engine)
        # Still no cap by number, and what is asked is still never dropped.
        self.assertIn("there is no limit on the number of questions or rounds", engine)
        self.assertIn("what is asked is never dropped, merged or left behind a finished stage", engine)

    def test_the_stage_texts_carry_the_list_to_the_owner(self):
        full = self.text("phases/00_PRODUCT_TRUTH.md")
        self.assertIn("confirm-list.json", full)
        self.assertIn("a confirm-list line has no `owner_reply`", full)
        self.assertIn("confirm list", self.text("agents/xray-stage.md"))
        guide = self.text("orchestrator/AUTOPILOT.md")
        self.assertIn("as one item, whole and in its order", guide)
        self.assertIn("never answer a list line for the owner", guide)
        self.assertIn("the owner decides, and you never switch for them", guide)
        self.assertIn("the lines they add to, correct or reject", guide)
        self.assertIn("before the next stage starts", guide)
        self.assertIn('`xray answer <DS-ID> "<the owner\'s words>" --relayed`', guide)
        self.assertIn("end your reply with the derived statements you wrote since the owner's last reply", full)
        self.assertIn("derived statements the owner has not read yet", self.text("agents/xray-stage.md"))

    def test_a_small_project_is_planned_as_one_sweep(self):
        xray = self.text("phases/01_UNIVERSAL_SYSTEM_XRAY.md")
        self.assertIn("When the source fits one session", xray)
        self.assertIn("No question the per-area plan would have asked is dropped", xray)
        self.assertIn("is a **sweep**", self.text("phases/02_DOMAIN_DEEP_AUDIT.md"))
        self.assertIn("every area still gets its own coverage record", self.text("common/12_AUDIT_AREAS.md"))

    def test_the_plan_shows_assumptions_and_fix_choices_once(self):
        plan = self.text("phases/04_ENGINEERING_BLUEPRINT.md")
        self.assertIn("Assumptions for you to check", plan)
        self.assertIn("propose one in its work package and name the alternative", plan)


if __name__ == "__main__":
    unittest.main()
