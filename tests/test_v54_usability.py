"""Package 5.4: the `xray` front end, in-repo sidecar, QUICK profile, scan, report, exports."""

import json
import os
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_v52_governance import FIN, ROOT, clean_env, read

XRAY = ROOT / "bin/xray"
sys.path.insert(0, str(ROOT / "tools"))
import scan as scanner  # noqa: E402
import score_eval  # noqa: E402


class Front(unittest.TestCase):
    profile = "LITE"
    in_repo = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "app"
        shutil.copytree(ROOT / "evals/seeded-saas/repo", self.repo)
        self.git("init", "-q")
        self.commit("seed")
        self.env = clean_env(XRAY_CONFIG=str(self.root / "config.json"))
        args = ["init", "--profile", self.profile] + (
            ["--in-repo"] if self.in_repo else ["--outside"]
        )
        self.ok(*args)
        self.ws = self.repo / ".xray" if self.in_repo else self.root / "app.engineering"

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True)

    def commit(self, message):
        self.git("add", "-A")
        self.git(
            "-c", "user.email=t@example.invalid", "-c", "user.name=T", "commit", "-qm", message
        )

    def x(self, *args, cwd=None, stdin=subprocess.DEVNULL):
        return subprocess.run(
            [sys.executable, str(XRAY), *map(str, args)],
            cwd=cwd or self.repo,
            text=True,
            capture_output=True,
            stdin=stdin,
            env=self.env,
            timeout=120,
        )

    def ok(self, *args, **kw):
        p = self.x(*args, **kw)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout

    def trust_elsewhere(self, moved):
        """A record that turns up at a new path is refused until the owner agrees to it."""
        refused = self.x("check", cwd=moved)
        self.assertEqual(refused.returncode, 1, refused.stdout + refused.stderr)
        self.assertIn("RECORD_NOT_RECOGNISED", refused.stderr)
        shown = self.ok("trust-record", "--show", cwd=moved)
        self.assertIn("its own claims", shown)
        self.assertEqual(self.x("check", cwd=moved).returncode, 1)  # --show agrees to nothing
        self.assertEqual(self.x("trust-record", "--relayed", cwd=moved).returncode, 1)
        out = self.ok(
            "trust-record", "--relayed", "--statement", "it is my own record, use it", cwd=moved
        )
        self.assertIn("TRUSTED", out)

    def add(self, collection, record):
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", collection, "--file", "-"],
            cwd=self.repo,
            input=json.dumps(record),
            text=True,
            capture_output=True,
            env=self.env,
            timeout=120,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def tty(self, *args, typed):
        master, slave = pty.openpty()
        try:
            proc = subprocess.Popen(
                [sys.executable, str(XRAY), *map(str, args)],
                cwd=self.repo,
                stdin=slave,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=self.env,
            )
            os.close(slave)
            os.write(master, "".join(line + "\n" for line in typed).encode())
            out, err = proc.communicate(timeout=120)
        finally:
            os.close(master)
        return proc.returncode, out + err


class DiscoveryAndFlowTests(Front):
    profile = "FULL"

    def test_defaults_and_discovery_from_any_directory(self):
        self.assertTrue((self.ws / "state/project-state.json").is_file())
        self.assertEqual(read(self.ws / "state/project-state.json")["project_name"], "app")
        self.assertIn("ERRORS=0", self.ok("check", cwd=self.repo / "src/routes"))
        self.assertIn("ERRORS=0", self.ok("check", cwd=self.ws / "state"))
        p = self.x("check", cwd=self.root)
        self.assertEqual(p.returncode, 1)
        self.assertIn("No X-RAY project found", p.stderr)
        # An explicit path still wins, and the old entry point keeps working.
        p = subprocess.run(
            [sys.executable, str(ROOT / "tools/pipeline.py"), "status", "--workspace", str(self.ws)],
            capture_output=True,
            text=True,
            env=self.env,
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("SOURCE MATCH", p.stdout)

    def test_external_sidecar_has_its_own_git_history(self):
        log = subprocess.run(
            ["git", "-C", str(self.ws), "log", "--oneline"], capture_output=True, text=True
        ).stdout
        self.assertIn("xray: init", log)

    def test_next_run_stage_done_and_pending_approval(self):
        self.assertIn("xray run 00A", self.ok("next"))
        out = self.ok("run", "00A")
        self.assertIn("follow it exactly", out)
        self.assertTrue((self.ws / "01-system-xray/scan/scan.md").is_file())
        state = read(self.ws / "state/project-state.json")
        self.assertEqual(state["stages"]["00A"]["status"], "IN_PROGRESS")
        self.assertIn("launched and not closed", self.ok("next"))
        launch = (self.ws / "launch/START_00A.md").read_text()
        # Role and scope lead; hashes close the file.
        self.assertLess(launch.index("## THIS SESSION"), launch.index("## MANDATORY BEFORE WORK"))
        self.assertLess(launch.index("## RELEVANT SCOPE"), launch.index("## SESSION IDENTITY"))
        self.assertIn("recorded source fingerprint", launch.split("## SESSION IDENTITY")[1])
        out = self.ok("done", "--harness", "claude", "--model", "m-1", "--tokens", "1234")
        self.assertIn("result: PASS", out)
        row = json.loads((self.ws / "sessions/session-log.jsonl").read_text().splitlines()[-1])
        self.assertEqual((row["stage"], row["harness"], row["tokens"], row["guard"]), ("00A", "claude", "1234", "PASS"))
        self.assertNotIn("not closed", self.ok("next"))
        # Stage status goes through the validated command; the gate stays owner-only.
        (self.ws / "00-product-truth/vision.md").write_text("# Vision\n")
        out = self.ok("stage", "--stage", "00A", "--status", "COMPLETE", "--artifact", "00-product-truth/vision.md")
        self.assertIn("gate UNASSESSED", out)
        self.assertEqual(self.x("stage", "--stage", "00A", "--artifact", "nope.md").returncode, 1)
        # FULL asks the owner twice (plan, result): a finished stage moves on by itself.
        out = self.ok("next")
        self.assertIn("xray run 01", out)
        self.assertNotIn("decide", out)
        self.assertIn("Nothing is waiting", self.ok("approve"))
        # The first decision point is the plan; it carries every gate up to it.
        for stage in ("01", "00B", "02", "03", "04"):
            self.ok("stage", "--stage", stage, "--status", "COMPLETE")
        out = self.ok("next")
        self.assertIn("Decision point after stage 04", out)
        self.assertIn("6 gate(s)", out)
        self.assertIn("xray decide", out)
        # Not a terminal: the pending decisions are listed with their exact commands, nothing is recorded.
        p = self.x("approve")
        self.assertEqual(p.returncode, 1)
        self.assertIn("Gate 00A → 01", p.stdout)
        self.assertIn("Gate 04 → 05", p.stdout)
        self.assertFalse((self.ws / "state/approvals.jsonl").exists())

    def test_interactive_approve_uses_owner_default(self):
        self.ok("config", "owner", "Ada Owner")
        for stage in ("00A", "01", "00B", "02", "03", "04"):
            self.ok("stage", "--stage", stage, "--status", "COMPLETE")
        code, out = self.tty("approve", typed=["1", "", "Foundation reviewed", "GATE-00A-01-1"])
        self.assertEqual(code, 0, out)
        record = json.loads((self.ws / "state/approvals.jsonl").read_text().splitlines()[-1])
        self.assertEqual(record["approver"], "Ada Owner")
        self.assertEqual(record["statement"], "Foundation reviewed")
        self.assertEqual(read(self.ws / "state/project-state.json")["stages"]["00A"]["gate"], "PASS")
        self.assertIn("5 gate(s)", self.ok("next"))
        # Agent environments are still refused, also on the interactive path.
        self.env["CLAUDECODE"] = "1"
        p = self.x("approve", "--kind", "gate", "--from", "01", "--to", "00B", "--outcome", "PASS", "--statement", "x")
        self.assertIn("APPROVAL_REFUSED", p.stderr)

    def test_source_change_in_read_only_session_fails_done(self):
        self.ok("run", "00A")
        (self.repo / "src/server.js").write_text("// changed\n")
        p = self.x("done")
        self.assertEqual(p.returncode, 4, p.stdout)
        self.assertIn("VIOLATION", p.stdout)
        out = self.x("refresh")
        self.assertEqual(out.returncode, 3)
        self.assertIn("src/server.js", out.stdout)
        self.ok("snapshot-source", "--reason", "reviewed")
        self.assertIn("nothing to refresh", self.ok("refresh"))

    def test_drift_becomes_refresh_scope_in_launch_file(self):
        (self.repo / "src/routes/new.js").write_text("module.exports = {};\n")
        self.ok("run", "01")
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("## REFRESH SCOPE", launch)
        self.assertIn("`src/routes/new.js`", launch)

    def test_user_config_validation(self):
        self.assertEqual(self.x("config", "profile", "HUGE").returncode, 1)
        self.assertEqual(self.x("config", "nope", "1").returncode, 1)
        self.ok("config", "max_helper_agents", "1")
        other = self.root / "other"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        (other / "a.py").write_text("x = 1\n")
        self.ok("config", "profile", "quick")
        self.ok("init", cwd=other)
        policy = read(other / ".xray/state/project-policy.json")
        self.assertEqual((policy["profile"], policy["max_helper_agents"]), ("QUICK", 1))


class HandoffTests(Front):
    def test_done_warns_when_the_session_left_nothing_to_resume_from(self):
        self.ok("run", "00A")
        out = self.ok("done")
        self.assertIn("HANDOFF NOT UPDATED", out)
        self.assertIn("STAGE STATUS NOT REPORTED", out)
        self.ok("run", "00A")
        (self.ws / "SESSION_HANDOFF.md").write_text("# Handoff\n\nDid things.\n")
        out = self.ok("done")
        self.assertIn("HANDOFF INCOMPLETE", out)
        self.assertIn("next", out)

    def test_complete_handoff_is_archived_and_named_in_the_next_launch(self):
        self.ok("run", "00A")
        text = "# Handoff 00A\n\n## Completed scope and evidence\nx\n\n## Open decisions\nnone\n\n## Exact manual next steps\nrun 01\n"
        (self.ws / "SESSION_HANDOFF.md").write_text(text)
        self.ok("stage", "--stage", "00A", "--status", "PARTIAL")
        out = self.ok("done")
        self.assertNotIn("HANDOFF", out)
        self.assertNotIn("STAGE STATUS NOT REPORTED", out)
        kept = list((self.ws / "sessions/handoffs").glob("*-00A.md"))
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0].read_text(), text)
        self.ok("run", "01")
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("read it first, rewrite it at the end", launch)
        self.assertIn("sessions/handoffs", launch)


class OwnerAnswerTests(Front):
    def test_answers_are_owner_only_and_reach_the_next_session(self):
        self.add("unknowns", {"id": "UNK-001", "title": "Cap", "question": "Hard cap or target?", "blocks_phase": 4})
        self.assertIn("UNK-001 (blocks stage 4): Hard cap or target?", self.ok("answer"))
        self.assertIn("xray answer", self.ok("next", "--all"))
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", "unknowns", "--replace", "--file", "-"],
            cwd=self.repo, text=True, capture_output=True, env=self.env,
            input=json.dumps({"id": "UNK-001", "title": "Cap", "question": "q", "blocks_phase": 4, "answer": {"text": "forged", "answered_at": "x"}}),
        )
        self.assertEqual(p.returncode, 1)
        self.assertIn("set only by the owner", p.stderr)
        agent = dict(self.env, CLAUDECODE="1")
        p = subprocess.run([sys.executable, str(XRAY), "answer", "UNK-001", "x"], cwd=self.repo, text=True, capture_output=True, env=agent)
        self.assertIn("ANSWER_REFUSED", p.stderr)
        self.ok("config", "owner", "Ada Owner")
        # Without a terminal of the owner's the answer is refused, whatever the environment says.
        p = self.x("answer", "UNK-001", "x")
        self.assertEqual(p.returncode, 1)
        self.assertIn("ANSWER_REFUSED", p.stderr)
        self.assertIn("not a TTY", p.stderr)
        self.assertNotIn("answer", read(self.ws / "project-ledger.json")["unknowns"][0])
        code, out = self.tty("answer", "UNK-001", "Hard cap, 200 USD", typed=[])
        self.assertEqual(code, 0, out)
        self.assertIn("0 question(s) still open", out)
        ledger = read(self.ws / "project-ledger.json")
        self.assertEqual(ledger["unknowns"][0]["answer"]["answered_by"], "Ada Owner")
        self.assertIn("Hard cap, 200 USD", (self.ws / "00-product-truth/owner-answers.md").read_text())
        self.assertNotIn("xray answer", self.ok("next", "--all"))
        self.assertIn("0 open, 1 answered", self.ok("report", "--no-write"))
        self.ok("run", "00A")
        self.assertIn("owner-answers.md", (self.ws / "launch/START_00A.md").read_text())
        self.assertIn("ERRORS=0", self.ok("check"))

    def test_describe_prints_shapes_without_a_project(self):
        out = self.ok("describe", "work_packages", cwd=self.root)
        for needle in ("blocked_by", "decision_ids", "allowed_paths", "status*: PROPOSED"):
            self.assertIn(needle, out)
        self.assertIn("answer", self.ok("describe", "unknowns", cwd=self.root))


class LiteDecisionTests(Front):
    """LITE asks the owner twice; gates in between are recorded together by `decide`."""

    def setUp(self):
        super().setUp()
        self.ok("config", "owner", "Ada Owner")

    def plan(self):
        for stage in ("00A", "01"):
            self.ok("stage", "--stage", stage, "--status", "COMPLETE")
        self.add("requirements", [
            {"id": "REQ-001", "title": "Own notes only", "statement": "s", "status": "PROPOSED", "acceptance_criteria": ["a"]},
            {"id": "REQ-002", "title": "Budget", "statement": "s", "status": "PROPOSED", "acceptance_criteria": ["a"]},
        ])
        self.add("unknowns", [
            {"id": "UNK-001", "title": "Cap", "question": "Hard cap?", "blocks_phase": 4, "proposed_answer": "Yes, hard cap (owner said 'not more than')"},
            {"id": "UNK-002", "title": "Admins", "question": "Who is admin?", "blocks_phase": 4},
        ])
        self.add("work_packages", {"id": "WP-001", "title": "Role check", "status": "PROPOSED", "finding_ids": [], "acceptance_criteria": ["a"], "depends_on": [], "allowed_paths": ["src/routes/admin.js"]})
        (self.ws / "04-engineering-blueprint/implementation-packages/WP-001.md").write_text("# WP-001\n")
        self.ok("stage", "--stage", "04", "--status", "COMPLETE")

    def test_no_gate_is_asked_between_the_two_decision_points(self):
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")
        out = self.ok("next")
        self.assertIn("xray run 01", out)
        self.assertNotIn("decide", out)
        self.assertNotIn("approve", out)
        launch_out = self.ok("run", "01")
        self.assertIn("follow it exactly", launch_out)
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("phases/LITE_01.md", launch)
        self.assertIn("phases/QUICK_XRAY.md", launch)
        self.assertNotIn("01_UNIVERSAL_SYSTEM_XRAY.md", launch)

    def test_one_decide_records_answers_records_and_bundled_gates(self):
        self.plan()
        out = self.ok("next")
        self.assertIn("Decision point after stage 04", out)
        self.assertEqual(out.count("\n"), 3)  # project line, NEXT, "+N more"
        sheet = self.ok("decide", "--show")
        for needle in ("UNK-001", "suggested: Yes, hard cap", "REQ-001", "WP-001", "00A → 01", "01 → 04", "04 → 05", "UNK-002"):
            self.assertIn(needle, sheet)
        self.assertFalse((self.ws / "state/approvals.jsonl").exists())
        # Not a terminal and no chat channel: nothing is recorded.
        p = self.x("decide", "--statement", "ok")
        self.assertEqual(p.returncode, 1)
        self.assertIn("APPROVAL_REFUSED", p.stderr)
        code, out = self.tty("decide", "--except", "REQ-002", "--statement", "Plan accepted", typed=["ACCEPT-6"])
        self.assertEqual(code, 0, out)
        ledger = read(self.ws / "project-ledger.json")
        status = {r["id"]: r["status"] for g in ("requirements", "work_packages") for r in ledger[g]}
        self.assertEqual(status, {"REQ-001": "ACCEPTED", "REQ-002": "PROPOSED", "WP-001": "APPROVED"})
        self.assertEqual(ledger["unknowns"][0]["answer"]["text"], "Yes, hard cap (owner said 'not more than')")
        self.assertNotIn("answer", ledger["unknowns"][1])
        state = read(self.ws / "state/project-state.json")
        self.assertEqual([state["stages"][s]["gate"] for s in ("00A", "01", "04")], ["PASS"] * 3)
        records = [json.loads(line) for line in (self.ws / "state/approvals.jsonl").read_text().splitlines()]
        self.assertEqual({r["assurance"] for r in records}, {"ATTESTED_TTY"})
        self.assertIn("ERRORS=0", self.ok("check"))
        self.assertIn("xray run 05 --wp WP-001", self.ok("next", "--all"))

    def test_relayed_decisions_need_the_chat_channel_and_are_labelled(self):
        self.plan()
        agent = dict(self.env, CLAUDECODE="1")

        def run(*args):
            return subprocess.run([sys.executable, str(XRAY), *args], cwd=self.repo, text=True, capture_output=True, env=agent)

        p = run("decide", "--relayed", "--statement", "ok")
        self.assertEqual(p.returncode, 1)
        self.assertIn("owner_channel CHAT", p.stderr)
        # An agent cannot switch the channel itself.
        self.assertEqual(run("channel", "chat").returncode, 1)
        code, out = self.tty("channel", "chat", typed=["CHAT"])
        self.assertEqual(code, 0, out)
        p = run("decide", "--relayed", "--statement", "Owner: 'accept all of it'")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        records = [json.loads(line) for line in (self.ws / "state/approvals.jsonl").read_text().splitlines()]
        self.assertEqual({r["assurance"] for r in records}, {"RELAYED_CHAT"})
        self.assertEqual(read(self.ws / "project-ledger.json")["unknowns"][0]["answer"]["channel"], "RELAYED_CHAT")
        p = run("answer", "UNK-002", "Only the two founders", "--relayed")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("ERRORS=0", self.ok("check"))

    def test_autopilot_names_the_guide_and_the_channel(self):
        out = self.ok("autopilot")
        self.assertIn("orchestrator/AUTOPILOT.md", out)
        self.assertIn("owner_channel is TERMINAL", out)
        other = self.root / "chatty"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        (other / "a.py").write_text("x = 1\n")
        self.ok("init", "--profile", "LITE", "--owner-channel", "chat", cwd=other)
        self.assertIn("owner_channel is CHAT", self.ok("autopilot", cwd=other))


class FullDecisionTests(Front):
    """FULL asks the owner twice as well: the plan before any code changes, then the result."""

    profile = "FULL"

    def setUp(self):
        super().setUp()
        self.ok("config", "owner", "Ada Owner")

    def gates(self):
        state = read(self.ws / "state/project-state.json")
        return {s: state["stages"][s]["gate"] for s in state["stages"]}

    def plan(self):
        for stage in ("00A", "01", "00B", "02", "03"):
            self.ok("stage", "--stage", stage, "--status", "COMPLETE")
        self.add("requirements", {"id": "REQ-001", "title": "Own notes only", "statement": "s", "status": "PROPOSED", "acceptance_criteria": ["a"]})
        self.add("work_packages", {"id": "WP-001", "title": "Role check", "status": "PROPOSED", "finding_ids": [], "acceptance_criteria": ["a"], "depends_on": [], "allowed_paths": ["src/routes/admin.js"]})
        (self.ws / "04-engineering-blueprint/implementation-packages/WP-001.md").write_text("# WP-001\n")
        self.ok("stage", "--stage", "04", "--status", "COMPLETE")

    def test_every_stage_before_the_plan_moves_on_without_a_decision(self):
        launch = self.ws / "launch/START_01.md"
        self.ok("run", "01")
        # An unfinished interview is still said plainly to the session that follows it.
        self.assertIn("00A foundation is NOT_STARTED, not COMPLETE", launch.read_text())
        self.ok("done")
        path = ["00A", "01", "00B", "02", "03", "04"]
        for stage, following in zip(path, path[1:]):
            self.ok("stage", "--stage", stage, "--status", "COMPLETE")
            out = self.ok("next", "--all")
            self.assertIn(f"xray run {following}", out)
            self.assertNotIn("Decision point", out)
            self.assertNotIn("approve", out)
        self.assertFalse((self.ws / "state/approvals.jsonl").exists())
        # A finished stage that waits for the plan decision is not reported as a blocker.
        self.ok("run", "00B")
        text = (self.ws / "launch/START_00B.md").read_text()
        self.assertNotIn("continue only partial documentation", text)
        self.assertIn("finished work the owner has not been asked to accept yet", text)

    def test_the_plan_decision_carries_six_gates_and_code_waits_for_it(self):
        self.plan()
        self.assertIn("Decision point after stage 04", self.ok("next"))
        sheet = self.ok("decide", "--show")
        for arrow in ("00A → 01", "01 → 00B", "00B → 02", "02 → 03", "03 → 04", "04 → 05"):
            self.assertIn(arrow, sheet)
        # No code session before the owner has accepted the plan.
        p = self.x("run", "05", "--wp", "WP-001")
        self.assertEqual(p.returncode, 1)
        self.assertIn("not individually owner-approved", p.stderr)
        self.assertEqual(set(self.gates().values()), {"UNASSESSED"})
        code, out = self.tty("decide", "--statement", "Plan accepted", typed=["ACCEPT-8"])
        self.assertEqual(code, 0, out)
        gates = self.gates()
        self.assertEqual([gates[s] for s in ("00A", "01", "00B", "02", "03", "04")], ["PASS"] * 6)
        self.assertEqual([gates[s] for s in ("05", "06")], ["UNASSESSED"] * 2)
        self.assertIn("xray run 05 --wp WP-001", self.ok("next", "--all"))
        self.assertIn("ERRORS=0", self.ok("check"))

    def test_the_result_decision_carries_the_last_two_gates(self):
        self.plan()
        code, out = self.tty("decide", "--statement", "Plan accepted", typed=["ACCEPT-8"])
        self.assertEqual(code, 0, out)
        done = dict(read(self.ws / "project-ledger.json")["work_packages"][0], status="DONE")
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", "work_packages", "--replace", "--file", "-"],
            cwd=self.repo, input=json.dumps(done), text=True, capture_output=True, env=self.env, timeout=120,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        out = self.ok("next", "--all")
        self.assertIn("xray run 06", out)
        self.assertNotIn("Decision point", out)
        self.ok("stage", "--stage", "06", "--status", "COMPLETE")
        self.assertIn("Decision point after stage 06", self.ok("next"))
        sheet = self.ok("decide", "--show")
        self.assertIn("05 → 06", sheet)
        self.assertIn("06 → RELEASE", sheet)
        self.assertNotIn("04 → 05", sheet)

    def test_a_single_gate_can_still_be_passed_early_by_naming_it(self):
        self.ok("stage", "--stage", "00A", "--status", "PARTIAL")
        self.assertNotIn("xray run 01`", self.ok("next"))
        code, out = self.tty(
            "approve", "--kind", "gate", "--from", "00A", "--to", "01", "--outcome", "PASS",
            typed=["Enough for now", "GATE-00A-01-1"],
        )
        self.assertEqual(code, 0, out)
        self.assertEqual(self.gates()["00A"], "PASS")
        self.assertIn("xray run 01", self.ok("next"))

    def test_a_gate_the_owner_did_not_pass_holds_the_process(self):
        self.ok("stage", "--stage", "00A", "--status", "COMPLETE")
        code, out = self.tty(
            "approve", "--kind", "gate", "--from", "00A", "--to", "01", "--outcome", "CONDITIONAL",
            typed=["Scope is not agreed", "GATE-00A-01-1"],
        )
        self.assertEqual(code, 0, out)
        out = self.ok("next", "--all")
        self.assertIn("Gate after 00A is CONDITIONAL", out)
        self.assertNotIn("xray run 01", out)
        self.ok("run", "01")
        self.assertIn("00A foundation has a CONDITIONAL gate", (self.ws / "launch/START_01.md").read_text())

    def test_a_project_that_passed_its_first_gates_one_by_one_continues(self):
        for frm, to in (("00A", "01"), ("01", "00B")):
            self.ok("stage", "--stage", frm, "--status", "COMPLETE")
            code, out = self.tty(
                "approve", "--kind", "gate", "--from", frm, "--to", to, "--outcome", "PASS",
                typed=["Reviewed", f"GATE-{frm}-{to}-1"],
            )
            self.assertEqual(code, 0, out)
        self.assertIn("xray run 00B", self.ok("next"))
        self.ok("stage", "--stage", "00B", "--status", "COMPLETE")
        out = self.ok("next", "--all")
        self.assertIn("xray run 02", out)
        self.assertNotIn("Decision point", out)
        for stage in ("02", "03", "04"):
            self.ok("stage", "--stage", stage, "--status", "COMPLETE")
        sheet = self.ok("decide", "--show")
        self.assertNotIn("00A → 01", sheet)
        self.assertNotIn("01 → 00B", sheet)
        for arrow in ("00B → 02", "02 → 03", "03 → 04", "04 → 05"):
            self.assertIn(arrow, sheet)


class MoveTests(Front):
    def test_external_sidecar_moves_into_the_repo_and_stays_valid(self):
        self.add("unknowns", {"id": "UNK-001", "title": "t", "question": "q?", "blocks_phase": 4})
        self.ok("stage", "--stage", "00A", "--status", "PARTIAL")
        out = self.ok("move", "--in-repo")
        self.assertIn("MOVED", out)
        inside = self.repo / ".xray"
        state = read(inside / "state/project-state.json")
        self.assertEqual(state["sidecar_layout"], "IN_REPO")
        self.assertNotIn(str(self.root), json.dumps(state))
        self.assertTrue(self.ws.is_dir())  # old copy untouched
        shutil.rmtree(self.ws)
        moved = self.root / "other-machine"
        self.repo.rename(moved)
        self.trust_elsewhere(moved)
        p = self.x("check", cwd=moved)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("ERRORS=0", p.stdout)
        self.assertIn("UNK-001", self.x("answer", cwd=moved).stdout)
        self.assertEqual(self.x("move", "--in-repo", cwd=moved).returncode, 1)


class InRepoTests(Front):
    in_repo = True

    def test_in_repo_sidecar_is_portable_and_outside_the_fingerprint(self):
        state = read(self.ws / "state/project-state.json")
        self.assertEqual(state["sidecar_layout"], "IN_REPO")
        self.assertNotIn(str(self.root), json.dumps(state))
        self.assertNotIn(str(self.root), (self.ws / "project-ledger.json").read_text())
        manifest = read(self.ws / state["code_baseline"]["manifest_path"])
        self.assertFalse([f for f in manifest["files"] if f["path"].startswith(".xray")])
        self.assertIn("ERRORS=0 WARNINGS=0", self.ok("check"))
        # The record is local until the owner chooses to share it; then committing it
        # moves HEAD but is not source drift.
        status = subprocess.run(
            ["git", "-C", str(self.repo), "status", "--porcelain"], text=True, capture_output=True
        ).stdout
        self.assertEqual(status, "")
        self.assertIn("publishes them", self.ok("share"))
        self.commit("add engineering record")
        self.assertIn("ERRORS=0 WARNINGS=0", self.ok("check"))
        # Same record on another machine / path (fresh cloud container).
        moved = self.root / "elsewhere"
        self.repo.rename(moved)
        self.trust_elsewhere(moved)
        p = self.x("check", cwd=moved)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("ERRORS=0 WARNINGS=0", p.stdout)
        (moved / "src/server.js").write_text("// edit\n")
        self.assertEqual(self.x("check", cwd=moved).returncode, 3)

    def test_guardrails_leave_the_sidecar_writable(self):
        self.ok("run", "00A")
        deny = read(self.ws / "launch/harness/START_00A.claude-settings.json")["permissions"]["deny"]
        self.assertTrue(any(rule.endswith("/src/**)") for rule in deny))
        self.assertFalse([rule for rule in deny if ".xray" in rule])
        self.assertFalse([rule for rule in deny if rule.endswith("/app/**)")])
        (self.ws / "01-system-xray/overview.md").write_text("notes\n")
        self.assertIn("result: PASS", self.ok("done"))
        self.assertEqual((self.ws / ".gitignore").read_text(), "state/writer.lock\nlaunch/\n")


class QuickProfileTests(Front):
    profile = "QUICK"

    def records(self):
        self.add("evidence", {"id": "EV-001", "title": "chat", "kind": "SOURCE", "assertion": "a", "collected_at": "2026-01-01T00:00:00Z", "source_refs": ["src/routes/chat.js:7-13"]})
        self.add("nodes", [
            {"id": "APP-api", "title": "API", "kind": "APPLICATION", "reality": "AS_IS", "entity_id": "APP-api", "snapshot_id": "s", "source_refs": ["src/server.js"]},
            {"id": "CMP-chat", "title": "Chat API", "kind": "COMPONENT", "reality": "AS_IS", "entity_id": "CMP-chat", "snapshot_id": "s", "parent_id": "APP-api", "source_refs": ["src/routes/chat.js"], "evidence_ids": ["EV-001"], "cost_profile": {"cost_bearing": True, "public_trigger": True}},
        ])

    def test_quick_is_one_session_with_its_own_prompt(self):
        self.assertIn("xray run 01", self.ok("next"))
        self.ok("run", "01")
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("phases/QUICK_XRAY.md", launch)
        self.assertNotIn("01_UNIVERSAL_SYSTEM_XRAY.md", launch)
        self.assertNotIn("MASTER_ORCHESTRATOR.md", launch)
        self.assertNotIn("00A foundation is not PASS", launch)
        receipt = read(sorted((self.ws / "sessions/launch-receipts").glob("*.json"))[0])
        self.assertEqual(receipt["canonical_stage_prompt"], "QUICK_XRAY.md")
        self.ok("stage", "--stage", "01", "--status", "COMPLETE")
        self.ok("done")
        out = self.ok("next")
        self.assertIn("xray report", out)
        self.assertNotIn("approve", out)
        self.ok("profile", "LITE")
        self.assertIn("xray run 00A", self.ok("next"))

    def test_quick_prompt_examples_are_valid_records(self):
        text = (ROOT / "phases/QUICK_XRAY.md").read_text()
        block = text.split("```json\n", 1)[1].split("```", 1)[0]
        seen = []
        for line in block.strip().splitlines():
            collection, payload = line.split(None, 1)
            record = json.loads(payload)
            if "collected_at" in record:
                record["collected_at"] = "2026-01-01T00:00:00Z"
            if collection == "nodes":
                self.add("nodes", [
                    {"id": "APP-api", "title": "API", "kind": "APPLICATION", "reality": "AS_IS", "entity_id": "APP-api", "snapshot_id": "s"},
                    {"id": "SYS-llm", "title": "LLM", "kind": "EXTERNAL", "reality": "AS_IS", "entity_id": "SYS-llm", "snapshot_id": "s"},
                ])
            self.add(collection, record)
            seen.append(collection)
        self.assertEqual(sorted(set(seen)), ["coverage", "evidence", "findings", "flows", "nodes", "relationships", "unknowns"])
        self.assertIn("ERRORS=0", self.ok("check"))

    def test_report_and_agents_md(self):
        self.records()
        self.add("findings", {"id": "FND-001", "title": "Open chat proxy", "severity": "P1", "status": "HYPOTHESIS", "observed": "o", "expected": "e", "evidence_ids": ["EV-001"], "related_node_ids": ["CMP-chat"], "concerns": ["SECURITY"]})
        self.add("requirements", {"id": "REQ-001", "title": "Draft", "statement": "Only admins delete users", "status": "PROPOSED", "acceptance_criteria": ["x"]})
        report = self.ok("report")
        self.assertIn("P0 0 · P1 1", report)
        self.assertIn("`src/routes/chat.js:7-13`", report)
        self.assertIn("xray approve --kind requirement --target REQ-001", report)
        self.assertIn(f"{FIN}: NOT ASSESSED", report)
        self.assertTrue((self.ws / "REPORT.md").is_file())
        self.ok("agents-md")
        block = (self.ws / "exports/AGENTS.xray.md").read_text()
        self.assertIn("Chat API", block)
        self.assertIn("publicly triggerable", block)
        self.assertIn("FND-001", block)
        # A proposed requirement is not an owner rule and must not be exported as one.
        self.assertNotIn("REQ-001", block)
        self.assertFalse((self.repo / "AGENTS.md").exists())
        (self.repo / "AGENTS.md").write_text("# Project rules\n\nUse pnpm.\n")
        self.ok("agents-md", "--write-repo")
        self.add("nodes", {"id": "CMP-otp", "title": "OTP sender", "kind": "COMPONENT", "reality": "AS_IS", "entity_id": "CMP-otp", "snapshot_id": "s", "parent_id": "APP-api"})
        self.ok("agents-md", "--write-repo")
        merged = (self.repo / "AGENTS.md").read_text()
        self.assertTrue(merged.startswith("# Project rules\n\nUse pnpm.\n"))
        self.assertEqual(merged.count("xray:begin"), 1)
        self.assertIn("OTP sender", merged)


class RequiredConcernTests(Front):
    profile = "FULL"

    def test_policy_selected_concerns_are_schema_valid_and_checked(self):
        from concerns import release_rules

        policy_path = self.ws / "state/project-policy.json"
        policy = read(policy_path)
        policy["required_concerns"] = ["SECURITY"]
        policy_path.write_text(json.dumps(policy))
        self.assertIn("ERRORS=0", self.ok("check"))
        done = {"stage": "06", "rationale": "reviewed", "discovery_status": "COMPLETE", "review_status": "COMPLETE", "verification_status": "COMPLETE", "acceptance_status": "COMPLETE"}
        ledger = {"coverage": [{"scope_id": "CONCERN:" + FIN, **done}]}
        self.assertEqual(release_rules(ledger), [])
        issues = release_rules(ledger, ["SECURITY", FIN])
        self.assertEqual(len(issues), 1)
        self.assertIn("CONCERN:SECURITY", issues[0])
        ledger["coverage"].append({"scope_id": "CONCERN:SECURITY", **done})
        self.assertEqual(release_rules(ledger, ["SECURITY"]), [])
        self.assertIn("SECURITY: NOT ASSESSED", self.ok("report", "--no-write"))


class ScanTests(unittest.TestCase):
    def scan(self, fixture):
        repo = ROOT / "evals" / fixture / "repo"
        paths = [p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file()]
        return scanner.scan(repo, paths)

    def test_express_fixture(self):
        result = self.scan("seeded-saas")
        providers = {p["provider"]: p for p in result["billable_providers"]}
        self.assertEqual(providers["OpenAI"]["category"], "AI_AGENT_SPEND")
        self.assertIn("src/routes/chat.js", providers["OpenAI"]["used_in"])
        self.assertIn("Twilio", providers)
        routes = {(r["method"], r["route"], r["path"]) for r in result["http_routes"]}
        self.assertIn(("DELETE", "/users/:id", "src/routes/admin.js"), routes)
        self.assertTrue([s for s in result["schedules"] if s["match"] == "* * * * *"])
        self.assertIn("OPENAI_API_KEY", {e["name"] for e in result["environment_variables"]})
        self.assertIn("Express", result["frameworks"])
        text = scanner.render(result)
        self.assertIn("candidates, not evidence", text)
        self.assertNotIn("sk-", text)

    def test_fastapi_fixture(self):
        result = self.scan("seeded-fastapi")
        self.assertEqual(result["languages"][0]["language"], "Python")
        routes = {(r["method"], r["route"]) for r in result["http_routes"]}
        self.assertIn(("POST", "/password-reset"), routes)
        self.assertIn(("GET", "/{invoice_id}"), routes)
        providers = {p["provider"] for p in result["billable_providers"]}
        self.assertTrue({"AWS", "SendGrid", "Stripe"} <= providers)
        self.assertIn("app/workers/geocode_backlog.py", {m["path"] for m in result["process_entry_points"]})
        self.assertIn("JWT_SECRET", {e["name"] for e in result["environment_variables"]})


class EvalTests(unittest.TestCase):
    def test_fixture_paths_exist(self):
        for fixture in ("seeded-saas", "seeded-fastapi"):
            truth = read(ROOT / "evals" / fixture / "ground_truth.json")
            for item in truth["items"] + truth["decoys"]:
                for path in item["paths"]:
                    self.assertTrue((ROOT / "evals" / fixture / "repo" / path).is_file(), path)

    def test_decoys_count_false_positives(self):
        truth = read(ROOT / "evals/seeded-fastapi/ground_truth.json")
        ledger = {
            "nodes": [],
            "evidence": [],
            "findings": [
                {"id": "FND-1", "severity": "P0", "source_refs": ["app/routers/webhooks.py:9-18"]},
                {"id": "FND-2", "severity": "P3", "source_refs": ["app/routers/quotes.py:13"]},
                {"id": "FND-3", "severity": "P1", "concerns": ["SECURITY"], "source_refs": ["app/routers/invoices.py:15-20", "app/routers/quotes.py:1"]},
            ],
        }
        result = score_eval.score_one(ledger, truth)
        self.assertEqual(result["false_positives"], [{"finding": "FND-1", "decoy": "DC-01"}])
        self.assertTrue(result["items"]["GT-02"]["classified"])
        self.assertEqual(result["unmatched_findings"], ["FND-2"])


class PackagingTests(unittest.TestCase):
    def test_root_is_an_entry_point_not_an_archive(self):
        names = {p.name for p in ROOT.iterdir() if p.is_file() and not p.name.startswith(".")}
        self.assertEqual(
            names,
            {
                "README.md", "START_HERE.md", "KNOWN_LIMITS.md", "CHANGELOG.md", "PACKAGE_MANIFEST.json",
                "requirements.txt", "install.sh", "LICENSE", "SECURITY.md",
            },
        )

    def test_entry_documents_name_the_current_version_and_existing_commands(self):
        import pipeline

        for name in ("README.md", "START_HERE.md", "KNOWN_LIMITS.md"):
            text = (ROOT / name).read_text()
            self.assertIn(pipeline.PACKAGE_RELEASE, text.splitlines()[0], name)
        help_text = subprocess.run([sys.executable, str(XRAY), "--help"], capture_output=True, text=True).stdout
        # The command reference is docs/COMMANDS.md; the README is the entry point and links to it.
        self.assertIn("(docs/COMMANDS.md)", (ROOT / "README.md").read_text())
        reference = (ROOT / "docs/COMMANDS.md").read_text()
        for command in ("init", "next", "run", "done", "approve", "report", "scan", "agents-md", "refresh", "profile", "config", "stage"):
            self.assertIn(command, help_text)
            self.assertIn(f"`xray {command}", reference, command)

    def test_session_template_points_at_the_launch_file(self):
        text = (ROOT / "sessions/SESSION_START_TEMPLATE.md").read_text()
        self.assertIn("xray run", text)
        self.assertNotIn("common/00_CANONICAL_CONTRACT.md", text)


if __name__ == "__main__":
    unittest.main()
