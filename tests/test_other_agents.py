#!/usr/bin/env python3
"""Coding agents other than Claude Code: the skill they find X-RAY through, how a stage
starts when the agent itself ran `xray run`, and what an agent session may not record."""

import os
import pty
import select
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_v52_governance import ROOT, clean_env, read
from tests.test_v54_usability import XRAY, Front, LiteDecisionTests

sys.path.insert(0, str(ROOT / "tools"))
import agentskill  # noqa: E402
import governance  # noqa: E402

SOURCE = ROOT / "skills/audit/SKILL.md"
NEW_MARKERS = ("CODEX_THREAD_ID", "AI_AGENT", "PI_CODING_AGENT", "OPENCODE")


def in_terminal(args, cwd, env, typed=()):
    """Run with stdin, stdout and stderr on a terminal, as the owner's own shell would."""
    master, slave = pty.openpty()
    proc = subprocess.Popen(
        [sys.executable, str(XRAY), *map(str, args)], cwd=cwd, env=env, stdin=slave, stdout=slave, stderr=slave
    )
    os.close(slave)
    os.write(master, "".join(line + "\n" for line in typed).encode())
    chunks = []
    try:
        while True:
            ready, _, _ = select.select([master], [], [], 120)
            if not ready:
                proc.kill()
                break
            try:
                data = os.read(master, 65536)
            except OSError:  # the other end closed
                break
            if not data:
                break
            chunks.append(data)
    finally:
        os.close(master)
    return proc.wait(timeout=120), b"".join(chunks).decode(errors="replace").replace("\r\n", "\n")


class AgentSkillTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.env = clean_env(HOME=str(self.home), XRAY_CONFIG=str(self.home / "config.json"))
        self.shared = self.home / ".agents/skills/xray/SKILL.md"
        self.antigravity = self.home / ".gemini/config/skills/xray/SKILL.md"

    def x(self, *args):
        return subprocess.run(
            [sys.executable, str(XRAY), *args], cwd=self.home, env=self.env, text=True, capture_output=True, timeout=120
        )

    def test_writes_one_pointer_skill_and_only_where_the_agent_exists(self):
        p = self.x("agents")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("WROTE", p.stdout)
        self.assertIn("SKIPPED", p.stdout)  # no Antigravity on this computer
        self.assertFalse(self.antigravity.exists())
        self.assertFalse((self.home / ".gemini").exists())
        text = self.shared.read_text()
        self.assertIn(agentskill.MARKER, text)
        self.assertIn(str(SOURCE), text)
        self.assertIn(str(ROOT / "bin" / "xray"), text)
        # The same description as the real skill, so an agent picks it for the same asks.
        source_description = next(
            line for line in SOURCE.read_text().splitlines() if line.startswith("description:")
        )
        self.assertIn(source_description, text.splitlines())
        self.assertEqual(text.splitlines()[1], "name: xray")
        # It carries no copy of the instructions: one source, in the checkout.
        self.assertNotIn("xray autopilot", text)
        self.assertLess(len(text.splitlines()), 25)

        again = self.x("agents")
        self.assertEqual(again.returncode, 0)
        self.assertIn("CURRENT", again.stdout)
        self.assertNotIn("WROTE", again.stdout)

        (self.home / ".gemini").mkdir()
        p = self.x("agents")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn(agentskill.MARKER, self.antigravity.read_text())
        shown = self.x("agents", "--show")
        self.assertEqual(shown.stdout.count("CURRENT"), 2)

    def test_a_skill_somebody_else_put_there_is_left_alone(self):
        self.shared.parent.mkdir(parents=True)
        self.shared.write_text("---\nname: xray\ndescription: mine\n---\nmy own skill\n")
        p = self.x("agents")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("LEFT", p.stdout)
        self.assertEqual(self.shared.read_text().splitlines()[-1], "my own skill")
        removed = self.x("agents", "--remove")
        self.assertIn("LEFT", removed.stdout)
        self.assertTrue(self.shared.is_file())

    def test_remove_takes_out_only_what_was_written(self):
        self.x("agents")
        note = self.shared.parent / "notes.txt"
        note.write_text("kept")
        p = self.x("agents", "--remove")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("REMOVED", p.stdout)
        self.assertFalse(self.shared.exists())
        self.assertTrue(note.is_file())  # a folder with something else in it stays
        self.assertIn("ABSENT", self.x("agents", "--show").stdout)

    def test_a_copy_a_plugin_manager_installed_is_never_pointed_at(self):
        real = agentskill.ROOT
        try:
            agentskill.ROOT = Path("/home/u/.claude/plugins/cache/x-ray/xray/5.4")
            self.assertTrue(agentskill.in_plugin_cache())
            agentskill.ROOT = Path("/home/u/tools/X-RAY")
            self.assertFalse(agentskill.in_plugin_cache())
        finally:
            agentskill.ROOT = real

    def test_install_script_runs_it_and_the_skill_names_every_way_to_start_a_stage(self):
        install = (ROOT / "install.sh").read_text()
        self.assertIn('bin/xray" agents', install)
        skill = SOURCE.read_text()
        for needle in ("has sub-agents", "has no sub-agents", 'pi -p "<the line>"', "Neither is possible", "xray-stage"):
            self.assertIn(needle, skill)
        # Nothing in the skill is written for one tool only.
        self.assertNotIn("In this harness", skill)


class StageStartTests(Front):
    profile = "FULL"

    def test_an_agent_that_ran_the_command_is_told_exactly_what_to_do(self):
        out = self.ok("run", "00A", "--harness", "none")  # output not on a terminal
        self.assertIn("Stage 00A is prepared. Nothing has started yet", out)
        self.assertIn("A coding agent ran this command", out)
        self.assertIn("do not ask for another session", out)
        self.assertIn("never do the stage", out)
        launch = self.ws / "launch/START_00A.md"
        self.assertIn(f"Read {launch} and follow it exactly.", out)
        self.assertNotIn("Open a new agent session", out)
        self.assertNotIn("Manual copy-paste required", out)
        self.assertIn("xray done", out)

    def test_the_owner_in_a_terminal_gets_the_line_and_a_command_per_agent(self):
        code, out = in_terminal(["run", "00A"], self.repo, self.env)
        self.assertEqual(code, 0, out)
        self.assertIn("Open a new agent session and give it this one instruction", out)
        self.assertIn("follow it exactly.", out)
        for needle in ("claude ", "codex ", "opencode --prompt ", "pi ", "[no live guard]", "[sandbox]", "Antigravity"):
            self.assertIn(needle, out)
        self.assertNotIn("A coding agent ran this command", out)
        # The same terminal with an agent's marker in the environment is an agent.
        code, out = in_terminal(["run", "00A"], self.repo, dict(self.env, CODEX_THREAD_ID="t-1"))
        self.assertEqual(code, 0, out)
        self.assertIn("A coding agent ran this command", out)

    def test_every_supported_agent_is_a_harness_choice(self):
        for name in ("claude", "codex", "opencode", "pi", "none"):
            self.ok("config", "harness", name)
        p = self.x("config", "harness", "emacs")
        self.assertEqual(p.returncode, 1)
        p = self.x("run", "00A", "--harness", "opencode")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        launch = (self.ws / "launch/START_00A.md").read_text()
        self.assertIn("OpenCode, Pi, Antigravity", launch)
        self.assertIn("nothing stops an edit while the session runs", launch)


class AgentSessionLimitsTests(LiteDecisionTests):
    def test_the_markers_other_agents_set_are_recognised(self):
        for marker in NEW_MARKERS:
            self.assertIn(marker, governance.AGENT_ENV_MARKERS)
        self.plan()
        for marker in NEW_MARKERS:
            env = dict(self.env, **{marker: "1"})
            with self.subTest(marker=marker):
                # In a real terminal, with nothing but the marker saying an agent is there.
                code, out = in_terminal(["answer", "UNK-002", "x"], self.repo, env)
                self.assertEqual(code, 1, out)
                self.assertIn("ANSWER_REFUSED", out)
                code, out = in_terminal(["decide", "--statement", "ok"], self.repo, env, typed=["ACCEPT-7"])
                self.assertEqual(code, 1, out)
                self.assertIn("APPROVAL_REFUSED", out)
                code, out = in_terminal(["channel", "chat"], self.repo, env, typed=["CHAT"])
                self.assertEqual(code, 1, out)
        ledger = read(self.ws / "project-ledger.json")
        self.assertFalse(any(u.get("answer") for u in ledger["unknowns"]))
        self.assertFalse((self.ws / "state/approvals.jsonl").exists())
        self.assertEqual(read(self.ws / "state/project-policy.json").get("owner_channel", "TERMINAL"), "TERMINAL")

    def test_leaving_decide_records_nothing(self):
        self.plan()
        before = (self.ws / "project-ledger.json").read_text()
        code, out = in_terminal(["decide"], self.repo, self.env, typed=[""])
        self.assertEqual(code, 1, out)
        self.assertIn("Nothing was recorded", out)
        self.assertIn("xray decide --except", out)
        self.assertNotIn("Traceback", out)
        code, out = in_terminal(["decide"], self.repo, self.env, typed=["Plan accepted", "no"])
        self.assertEqual(code, 1, out)
        self.assertIn("APPROVAL_CANCELLED", out)
        self.assertEqual((self.ws / "project-ledger.json").read_text(), before)
        self.assertFalse((self.ws / "state/approvals.jsonl").exists())
        state = read(self.ws / "state/project-state.json")
        self.assertEqual({state["stages"][s]["gate"] for s in ("00A", "01", "04")}, {"UNASSESSED"})


if __name__ == "__main__":
    unittest.main()
