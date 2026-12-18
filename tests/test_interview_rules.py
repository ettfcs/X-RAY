#!/usr/bin/env python3
"""The interview stages ask the owner: no cap on questions, the foundations are confirmed
even when a document states them, and a question nobody put to the owner cannot be left
open behind a finished stage."""

import json
import subprocess
import sys
import unittest

from tests.test_v52_governance import ROOT, read
from tests.test_v54_usability import XRAY, Front

QUESTION = {
    "id": "UNK-001",
    "title": "Monthly ceiling",
    "question": "What is the most this may cost per month?",
    "blocks_phase": 4,
    "proposed_answer": "50 USD, from the budget note in the README",
}
ASKED = dict(QUESTION, put_to_owner="round 1: the owner does not know yet and will check the contract")


class UnaskedQuestionTests(Front):
    profile = "FULL"

    def replace(self, record):
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", "unknowns", "--replace", "--file", "-"],
            cwd=self.repo, input=json.dumps(record), text=True, capture_output=True, env=self.env, timeout=120,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def status(self, stage):
        return read(self.ws / "state/project-state.json")["stages"][stage]["status"]

    def test_an_interview_stage_cannot_close_on_a_question_nobody_asked(self):
        self.add("unknowns", QUESTION)
        refused = self.x("stage", "--stage", "00A", "--status", "COMPLETE")
        self.assertEqual(refused.returncode, 1, refused.stdout + refused.stderr)
        for needle in ("UNK-001", "have not been put to the owner", "put_to_owner", "--status PARTIAL"):
            self.assertIn(needle, refused.stderr)
        self.assertNotEqual(self.status("00A"), "COMPLETE")
        # Waiting for the owner is a state the stage can be left in.
        self.ok("stage", "--stage", "00A", "--status", "PARTIAL")
        self.assertEqual(self.status("00A"), "PARTIAL")
        # Once the record says the owner saw it, the question may stay open behind a finished stage.
        self.replace(ASKED)
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")
        self.assertEqual(self.status("00A"), "COMPLETE")
        self.assertIn("UNK-001", self.ok("answer"))

    def test_an_empty_note_does_not_count_as_asked(self):
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", "unknowns", "--file", "-"],
            cwd=self.repo, input=json.dumps(dict(QUESTION, put_to_owner="")), text=True, capture_output=True,
            env=self.env, timeout=120,
        )
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.add("unknowns", dict(QUESTION, put_to_owner="   "))
        self.assertEqual(self.x("stage", "--stage", "00A", "--status", "COMPLETE").returncode, 1)

    def test_an_answered_question_does_not_hold_the_stage(self):
        self.add("unknowns", QUESTION)
        self.ok("config", "owner", "Ada Owner")
        code, out = self.tty("answer", "UNK-001", "Hard cap, 200 USD", typed=[])
        self.assertEqual(code, 0, out)
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")

    def test_the_second_interview_puts_earlier_questions_to_the_owner_too(self):
        # A question the system X-ray recorded is still a question for the owner: 00B asks it.
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")
        self.add("unknowns", QUESTION)
        self.ok("stage", "--stage", "01", "--status", "COMPLETE")  # only interviews are held
        refused = self.x("stage", "--stage", "00B", "--status", "COMPLETE")
        self.assertEqual(refused.returncode, 1, refused.stdout + refused.stderr)
        self.assertIn("Stage 00B is an interview", refused.stderr)
        self.replace(ASKED)
        self.ok("stage", "--stage", "00B", "--status", "COMPLETE")

    def test_describe_tells_a_session_about_the_rule(self):
        out = self.ok("describe", "unknowns", cwd=self.root)
        self.assertIn("put_to_owner: string", out)
        self.assertIn("counts as not asked", out)
        self.assertIn('"put_to_owner"', out)  # the example record shows it


class LiteUnaskedQuestionTests(Front):
    def test_the_short_interview_follows_the_same_rule(self):
        self.add("unknowns", QUESTION)
        self.assertEqual(self.x("stage", "--stage", "00A", "--status", "COMPLETE").returncode, 1)
        self.ok("stage", "--stage", "01", "--status", "COMPLETE")


class InterviewTextTests(unittest.TestCase):
    """What the stage texts tell an agent. Anchors only: how a model acts on them is not run here."""

    def text(self, rel):
        return " ".join((ROOT / rel).read_text(encoding="utf-8").split())

    def test_no_text_caps_the_number_of_questions(self):
        for rel in ("phases/00_PRODUCT_TRUTH.md", "common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md"):
            with self.subTest(rel=rel):
                self.assertIn("there is no limit on the number of questions or rounds", self.text(rel))
        self.assertIn("no limit on the number of questions", self.text("phases/LITE_00A.md"))
        full = self.text("phases/00_PRODUCT_TRUTH.md")
        # The wording that pushed towards a short interview is gone.
        self.assertNotIn("First 5–10 related critical questions per round", full)
        self.assertNotIn("only for new or uncertain decisions", full)
        self.assertNotIn("owner time is the scarce resource", self.text("common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md"))
        self.assertNotIn("Ask only about genuinely new", self.text("common/CORE_BRIEF.md"))

    def test_the_foundations_are_confirmed_even_when_documented(self):
        full = self.text("phases/00_PRODUCT_TRUTH.md")
        self.assertIn("Confirm the foundations with the owner (00A, always)", full)
        for topic in (
            "What the product is for, and for whom",
            "what each may and may not do",
            "deliberately out of scope",
            "red lines for security, money and data",
            "acceptable monthly ceiling",
        ):
            self.assertIn(topic, full)
        self.assertIn("A statement in a document or in the code is not an owner answer", full)
        engine = self.text("common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md")
        self.assertIn("Foundations are always confirmed", engine)
        self.assertIn("never whether it is asked", engine)
        self.assertIn("confirm them with the owner even when the README states them clearly", self.text("phases/LITE_00A.md"))

    def test_an_unasked_question_is_not_an_open_question(self):
        for rel in ("phases/00_PRODUCT_TRUTH.md", "phases/LITE_00A.md", "common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md"):
            with self.subTest(rel=rel):
                self.assertIn("put_to_owner", self.text(rel))
        full = self.text("phases/00_PRODUCT_TRUTH.md")
        self.assertIn("never put to the owner is not an open question", full)
        self.assertIn("return **every** question to whoever started you", full)
        self.assertIn("Do not invent answers", full)

    def test_a_stage_session_may_not_trim_its_questions(self):
        agent = self.text("agents/xray-stage.md")
        self.assertIn("never drop, merge or shorten one", agent)
        self.assertIn("the questions do not count toward the 20 lines", agent)
        guide = self.text("orchestrator/AUTOPILOT.md")
        self.assertIn("do not drop, merge or pre-answer any", guide)
        self.assertIn("`PARTIAL` by design", guide)


if __name__ == "__main__":
    unittest.main()
