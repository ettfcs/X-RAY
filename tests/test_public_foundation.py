#!/usr/bin/env python3
"""Behaviour added for public use: where the record lives, starting over, records that
need a new look after the code changed, first-time setup and the plugin packaging."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_v52_governance import ROOT, clean_env, read
from tests.test_v54_usability import XRAY, Front

GUARD = ROOT / "hooks/source_guard.py"


def history(repo, name="xray-record"):
    """Subjects in the private history an in-project record keeps inside the project's .git."""
    return subprocess.run(
        ["git", f"--git-dir={repo / '.git' / name}", "log", "--format=%s"], text=True, capture_output=True
    ).stdout.splitlines()


def porcelain(repo):
    return subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"], text=True, capture_output=True
    ).stdout


class DefaultRecordTests(Front):
    profile = "QUICK"

    def setUp(self):
        super().setUp()  # an outside record for self.repo; the tests below use fresh projects
        self.other = self.root / "fresh"
        self.other.mkdir()
        subprocess.run(["git", "init", "-q", str(self.other)], check=True)
        (self.other / "a.py").write_text("x = 1\n")

    def test_default_record_is_inside_the_project_and_hidden_from_git(self):
        out = self.ok("init", "--profile", "QUICK", cwd=self.other)
        self.assertIn("kept out of Git", out)
        state = read(self.other / ".xray/state/project-state.json")
        self.assertEqual(state["sidecar_layout"], "IN_REPO")
        self.assertRegex(state["run"]["id"], r"^run-\d{14}-[0-9a-f]{6}$")
        self.assertEqual(state["run"]["xray_version"], state["framework_version"])
        self.assertFalse((self.root / "fresh.engineering").exists())
        self.assertEqual(porcelain(self.other), "?? a.py\n")
        self.assertIn("LOCAL", self.ok("share", "--status", cwd=self.other))
        self.assertIn("ERRORS=0", self.ok("check", cwd=self.other))

    def test_a_local_record_keeps_its_own_history_outside_the_project_s(self):
        self.ok("init", "--profile", "QUICK", cwd=self.other)
        self.assertEqual(history(self.other), ["xray: init"])
        self.ok("run", "01", "--harness", "none", cwd=self.other)
        self.assertIn("committed to its own Git history", self.x("done", cwd=self.other).stdout)
        self.assertEqual(len(history(self.other)), 2)
        tracked = subprocess.run(
            ["git", f"--git-dir={self.other / '.git/xray-record'}", "ls-files"], text=True, capture_output=True
        ).stdout
        self.assertIn("project-ledger.json", tracked)
        self.assertNotIn("launch/", tracked)
        # The project's own Git sees none of it, and a shared record is the project's to version.
        self.assertEqual(porcelain(self.other), "?? a.py\n")
        self.ok("share", cwd=self.other)
        self.ok("run", "01", "--harness", "none", cwd=self.other)
        self.assertNotIn("committed to its own Git history", self.x("done", cwd=self.other).stdout)
        self.assertEqual(len(history(self.other)), 2)
        self.ok("share", "--stop", cwd=self.other)
        self.assertEqual(history(self.other)[0], "xray: kept local again")
        # A project in a subdirectory of a larger repository gets its own history.
        sub = self.other / "services/api"
        sub.mkdir(parents=True)
        (sub / "main.py").write_text("y = 2\n")
        self.ok("init", "--profile", "QUICK", "--repo", str(sub), "--name", "api", cwd=sub)
        names = sorted(p.name for p in (self.other / ".git").glob("xray-record*"))
        self.assertEqual(len(names), 2)
        self.assertEqual(history(self.other, names[1]), ["xray: init"])

    def test_share_is_the_owner_s_choice_and_can_be_undone(self):
        self.ok("init", "--profile", "QUICK", cwd=self.other)
        out = self.ok("share", cwd=self.other)
        self.assertIn("publishes them", out)
        self.assertIn("?? .xray/", porcelain(self.other))
        self.assertIn("SHARED", self.ok("share", "--status", cwd=self.other))
        self.ok("share", "--stop", cwd=self.other)
        self.assertNotIn(".xray", porcelain(self.other))
        exclude = (self.other / ".git/info/exclude").read_text()
        self.assertEqual(exclude.count("/.xray/"), 1)

    def test_share_says_so_when_another_rule_still_hides_the_record(self):
        (self.other / ".gitignore").write_text("node_modules/\n.xray/\n")
        self.ok("init", "--profile", "QUICK", cwd=self.other)
        p = self.x("share", cwd=self.other)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertNotIn("Git can now see", p.stdout + p.stderr)
        self.assertIn(".gitignore:2:.xray/", p.stderr)
        # Nothing changed: the record stays local and keeps its own history.
        self.assertIn("LOCAL", self.ok("share", "--status", cwd=self.other))
        self.assertEqual((self.other / ".git/info/exclude").read_text().count("/.xray/"), 1)
        self.ok("run", "01", "--harness", "none", cwd=self.other)
        self.assertIn("committed to its own Git history", self.x("done", cwd=self.other).stdout)
        # Once the owner removes the rule, sharing works as before.
        (self.other / ".gitignore").write_text("node_modules/\n")
        self.assertIn("Git can now see", self.ok("share", cwd=self.other))
        self.assertIn("SHARED", self.ok("share", "--status", cwd=self.other))
        # A rule added afterwards is named by the status instead of calling the record shared.
        (self.other / ".gitignore").write_text(".xray/\n")
        status = self.ok("share", "--status", cwd=self.other)
        self.assertNotIn("SHARED", status)
        self.assertIn(".gitignore:1:.xray/", status)

    def test_owner_default_can_keep_records_outside(self):
        self.ok("config", "in_repo", "false")
        self.ok("init", "--profile", "QUICK", cwd=self.other)
        self.assertTrue((self.root / "fresh.engineering/state/project-state.json").is_file())
        self.assertFalse((self.other / ".xray").exists())

    def test_a_second_record_is_refused_with_the_way_forward(self):
        # self.repo already has an outside record: an inside one would hide it.
        p = self.x("init")
        self.assertEqual(p.returncode, 1)
        self.assertIn("a second one would hide it", p.stderr)
        self.assertIn("xray move --in-repo", p.stderr)
        self.assertFalse((self.repo / ".xray").exists())
        # Same place twice: told how to continue or start over, nothing overwritten.
        p = self.x("init", "--outside")
        self.assertEqual(p.returncode, 1)
        self.assertIn("xray next", p.stderr)
        self.assertIn("xray reset", p.stderr)
        # And the other way round.
        self.ok("init", "--profile", "QUICK", cwd=self.other)
        p = self.x("init", "--outside", cwd=self.other)
        self.assertEqual(p.returncode, 1)
        self.assertIn("a second one would hide it", p.stderr)
        self.assertFalse((self.root / "fresh.engineering").exists())


class ResetTests(Front):
    profile = "LITE"
    in_repo = True

    def agent(self, *args):
        env = dict(self.env, CLAUDECODE="1")
        return subprocess.run(
            [sys.executable, str(XRAY), *args], cwd=self.repo, text=True, capture_output=True, env=env
        )

    def test_reset_is_the_owner_s_and_archives_everything(self):
        self.add("unknowns", {"id": "UNK-001", "title": "t", "question": "q?", "blocks_phase": 4})
        first = read(self.ws / "state/project-state.json")["run"]["id"]
        # An agent session cannot reset on its own, and the terminal channel takes no relayed words.
        self.assertEqual(self.agent("reset").returncode, 1)
        p = self.agent("reset", "--relayed", "--statement", "start over")
        self.assertEqual(p.returncode, 1)
        self.assertIn("owner_channel CHAT", p.stderr)
        self.assertTrue((self.ws / "project-ledger.json").is_file())
        # The owner, in their own terminal, types the confirmation.
        code, out = self.tty("reset", "--profile", "QUICK", typed=["RESET app"])
        self.assertEqual(code, 0, out)
        self.assertIn("nothing was deleted", out)
        state = read(self.ws / "state/project-state.json")
        self.assertNotEqual(state["run"]["id"], first)
        self.assertEqual(state["run"]["previous"], f"archive/{first}")
        self.assertEqual(state["sidecar_layout"], "IN_REPO")
        self.assertEqual(read(self.ws / "state/project-policy.json")["profile"], "QUICK")
        self.assertEqual(read(self.ws / "project-ledger.json")["unknowns"], [])
        old = self.ws / "archive" / first
        self.assertEqual(read(old / "project-ledger.json")["unknowns"][0]["id"], "UNK-001")
        self.assertEqual(read(old / "RESET.json")["channel"], "TERMINAL")
        self.assertFalse((old / "state/writer.lock").exists())
        self.assertIn("ERRORS=0 WARNINGS=0", self.ok("check"))
        self.assertEqual(porcelain(self.repo), "")
        self.assertEqual(history(self.repo)[:2], ["xray: reset", "xray: init"])
        # A wrong confirmation changes nothing.
        code, out = self.tty("reset", typed=["yes"])
        self.assertEqual(code, 1)
        self.assertEqual(read(self.ws / "state/project-state.json")["run"]["id"], state["run"]["id"])

    def test_relayed_reset_needs_the_chat_channel_and_the_owner_s_words(self):
        other = self.root / "chatty"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        (other / "a.py").write_text("x = 1\n")
        self.ok("init", "--profile", "LITE", "--owner-channel", "chat", "--outside", cwd=other)
        ws = self.root / "chatty.engineering"
        first = read(ws / "state/project-state.json")["run"]["id"]
        env = dict(self.env, CLAUDECODE="1")

        def agent(*args):
            return subprocess.run(
                [sys.executable, str(XRAY), *args], cwd=other, text=True, capture_output=True, env=env
            )

        self.assertEqual(agent("reset", "--relayed").returncode, 1)
        p = agent("reset", "--relayed", "--statement", "Baştan başlayalım")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        policy = read(ws / "state/project-policy.json")
        self.assertEqual((policy["profile"], policy["owner_channel"]), ("LITE", "CHAT"))
        note = read(ws / "archive" / first / "RESET.json")
        self.assertEqual((note["channel"], note["statement"]), ("RELAYED_CHAT", "Baştan başlayalım"))
        # The outside record keeps its own history across the reset.
        log = subprocess.run(["git", "-C", str(ws), "log", "--format=%s"], text=True, capture_output=True).stdout
        self.assertEqual(log.splitlines()[:2], ["xray: reset", "xray: init"])
        self.assertIn("ERRORS=0", self.ok("check", cwd=other))


EVIDENCE = {
    "id": "EV-001",
    "title": "Chat route",
    "kind": "SOURCE",
    "assertion": "the route forwards to the provider",
    "collected_at": "2026-01-01T00:00:00Z",
    "source_refs": ["src/server.js:1-9"],
}
FINDING = {
    "id": "FND-001",
    "title": "Chat route is open",
    "severity": "P2",
    "status": "EVIDENCE_BACKED",
    "observed": "o",
    "expected": "e",
    "evidence_ids": ["EV-001"],
    "concerns": ["SECURITY"],
}
ELSEWHERE = {
    "id": "FND-002",
    "title": "Readme is thin",
    "severity": "P3",
    "status": "EVIDENCE_BACKED",
    "observed": "o",
    "expected": "e",
    "source_refs": ["README.md"],
    "concerns": ["DOCUMENTATION"],
}


class RecheckTests(Front):
    profile = "QUICK"
    in_repo = True

    def test_a_code_change_marks_what_rests_on_it_until_evidence_is_collected_again(self):
        self.add("evidence", EVIDENCE)
        self.add("findings", FINDING)
        self.add("findings", ELSEWHERE)
        (self.repo / "src/server.js").write_text("// rewritten\n")
        out = self.x("refresh").stdout
        self.assertIn("EV-001", out)
        self.assertIn("FND-001", out)
        self.assertNotIn("FND-002", out)
        out = self.ok("snapshot-source", "--reason", "rewrote the server")
        self.assertIn("MARKED FOR RE-CHECK", out)
        mark = read(self.ws / "state/project-state.json")["recheck"]
        self.assertEqual((mark["finding_ids"], mark["evidence_ids"]), (["FND-001"], ["EV-001"]))
        # The snapshot no longer makes the change invisible.
        self.assertIn("RE-CHECK", self.ok("check"))
        self.assertIn("marked for a new look", self.ok("next"))
        report = self.ok("report", "--no-write")
        self.assertIn("## Needs a new look", report)
        self.assertIn("FND-001: Chat route is open", report)
        self.ok("run", "01", "--harness", "none")
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("RE-CHECK FIRST", launch)
        self.assertIn("FND-001", launch)
        # Re-recording without looking again does not clear anything.
        self.add("evidence", EVIDENCE)
        self.add("findings", FINDING)
        self.assertIn("recheck", read(self.ws / "state/project-state.json"))
        # Evidence collected after the change clears the evidence, then the finding.
        self.add("evidence", dict(EVIDENCE, collected_at="2999-01-01T00:00:00Z"))
        self.assertEqual(read(self.ws / "state/project-state.json")["recheck"]["finding_ids"], ["FND-001"])
        self.add("findings", FINDING)
        state = read(self.ws / "state/project-state.json")
        self.assertNotIn("recheck", state)
        self.assertEqual(len(state["recheck_history"]), 1)
        self.assertNotIn("RE-CHECK", self.x("check").stdout)

    def test_a_finding_is_current_only_with_evidence_collected_after_the_change(self):
        direct = dict(ELSEWHERE, id="FND-003", source_refs=["src/server.js:1-9"])  # marked by its own citation
        self.add("findings", direct)
        (self.repo / "src/server.js").write_text("// rewritten\n")
        self.ok("snapshot-source", "--reason", "rewrote the server")
        self.assertEqual(read(self.ws / "state/project-state.json")["recheck"]["finding_ids"], ["FND-003"])
        # Writing the same finding again proves nothing: no evidence was collected after the change.
        out = self.add("findings", direct)
        self.assertIn("STILL MARKED: FND-003", out)
        self.assertEqual(read(self.ws / "state/project-state.json")["recheck"]["finding_ids"], ["FND-003"])
        # Evidence from before the change does not count either.
        self.add("evidence", EVIDENCE)
        self.add("findings", dict(direct, evidence_ids=["EV-001"]))
        self.assertIn("recheck", read(self.ws / "state/project-state.json"))
        # Evidence collected after it does.
        self.add("evidence", dict(EVIDENCE, id="EV-002", collected_at="2999-01-01T00:00:00Z"))
        self.assertIn("RE-CHECKED: FND-003", self.add("findings", dict(direct, evidence_ids=["EV-002"])))
        self.assertNotIn("recheck", read(self.ws / "state/project-state.json"))

    def test_a_closed_finding_needs_no_new_evidence(self):
        direct = dict(ELSEWHERE, id="FND-003", source_refs=["src/server.js:1-9"])
        self.add("findings", direct)
        (self.repo / "src/server.js").write_text("// rewritten\n")
        self.ok("snapshot-source", "--reason", "rewrote the server")
        self.add("findings", dict(direct, status="REFUTED", refutation="the rewrite removed the route"))
        self.assertNotIn("recheck", read(self.ws / "state/project-state.json"))

    def add(self, collection, record):
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", collection, "--file", "-", "--replace"],
            cwd=self.repo,
            input=json.dumps(record),
            text=True,
            capture_output=True,
            env=self.env,
            timeout=120,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout


def investigation(iid, status, globs):
    return {
        "id": iid, "type": "DOMAIN", "title": f"Study {iid}", "scope": "server", "primary_owner": "fixture",
        "status": status, "node_ids": [], "flow_ids": [], "related_requirement_ids": [], "path_globs": globs,
        "depends_on": [], "wave": 1, "questions": ["What does it do?"],
        "deliverable_dir": f"02-domain-audits/investigations/{iid}",
    }


class InvestigationRecheckTests(Front):
    profile = "FULL"
    in_repo = True

    def test_an_investigation_whose_code_changed_is_asked_for_and_cleared_by_its_own_session(self):
        state = read(self.ws / "state/project-state.json")
        manifest = {
            "manifest_version": "4.0", "project_id": state["project_id"], "source_id": state["source_id"],
            "code_fingerprint": state["code_baseline"]["fingerprint"], "code_commit": state["code_baseline"]["commit"],
            "intent_version": "UNCONFIRMED",
            "investigations": [
                investigation("INV-001", "COMPLETED", ["src/*.js"]),
                investigation("INV-002", "NOT_STARTED", ["src/*.js"]),  # nothing written yet, nothing to redo
                investigation("INV-003", "COMPLETED", ["docs/*"]),
            ],
        }
        path = self.ws / "01-system-xray/phase2/investigation-manifest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(manifest))
        # No evidence and no finding cites the file: only the investigation's scope covers it.
        (self.repo / "src/server.js").write_text("// rewritten\n")
        out = self.ok("snapshot-source", "--reason", "rewrote the server")
        self.assertIn("MARKED FOR RE-CHECK", out)
        self.assertIn("INV-001", out.split("MARKED FOR RE-CHECK", 1)[1])
        mark = read(self.ws / "state/project-state.json")["recheck"]
        self.assertEqual((mark["finding_ids"], mark["evidence_ids"], mark["investigation_ids"]), ([], [], ["INV-001"]))
        check = self.ok("check")
        self.assertIn("RE-CHECK", check)
        self.assertIn("1 investigation(s)", check)
        step = self.ok("next")
        self.assertIn("INV-001", step)
        self.assertIn("xray run 02 --inv INV-001", step)
        report = self.ok("report", "--no-write")
        self.assertIn("## Needs a new look", report)
        self.assertIn("- Investigations whose scope changed: INV-001", report)
        # Another investigation's session leaves the mark alone.
        self.ok("run", "02", "--inv", "INV-003", "--harness", "none")
        self.x("done")
        self.assertEqual(read(self.ws / "state/project-state.json")["recheck"]["investigation_ids"], ["INV-001"])
        # Its own session is told to redo it first, and closing that session clears it.
        self.ok("run", "02", "--inv", "INV-001", "--harness", "none")
        launch = (self.ws / "launch/START_02_INV-001.md").read_text()
        self.assertIn("RE-CHECK FIRST", launch)
        self.assertIn("Investigations: INV-001", launch)
        closed = self.x("done").stdout
        self.assertIn("RE-CHECKED: investigation(s) no longer marked: INV-001", closed)
        state = read(self.ws / "state/project-state.json")
        self.assertNotIn("recheck", state)
        self.assertEqual(len(state["recheck_history"]), 1)
        self.assertNotIn("RE-CHECK", self.x("check").stdout)


class SetupTests(unittest.TestCase):
    def test_setup_is_a_no_op_when_the_dependency_is_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = clean_env(XRAY_HOME=str(Path(tmp) / "home"))
            p = subprocess.run(
                [sys.executable, str(XRAY), "setup"], cwd=tmp, text=True, capture_output=True, env=env
            )
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("READY", p.stdout)
            self.assertFalse((Path(tmp) / "home").exists())

    def old_library(self, tmp):
        """A jsonschema that imports but is older than X-RAY supports, first on the path."""
        old = Path(tmp) / "old"
        (old / "jsonschema").mkdir(parents=True)
        (old / "jsonschema/__init__.py").write_text('__version__ = "3.2.0"\n')
        (old / "jsonschema-3.2.0.dist-info").mkdir()
        (old / "jsonschema-3.2.0.dist-info/METADATA").write_text(
            "Metadata-Version: 2.1\nName: jsonschema\nVersion: 3.2.0\n"
        )
        return str(old)

    def test_setup_does_not_call_an_unsupported_version_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            # XRAY_HOME under a plain file: creating the environment fails at once, without the network.
            blocker = Path(tmp) / "blocker"
            blocker.write_text("")
            env = clean_env(XRAY_HOME=str(blocker / "home"), PYTHONPATH=self.old_library(tmp))
            p = subprocess.run(
                [sys.executable, str(XRAY), "setup"], cwd=tmp, text=True, capture_output=True, env=env, timeout=300
            )
            self.assertNotIn("READY", p.stdout)
            self.assertIn("3.2.0", p.stdout)
            self.assertIn("Creating a private environment", p.stdout)
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)

    @unittest.skipIf(os.name == "nt", "the stand-in interpreter is a shell script")
    def test_an_unsupported_version_sends_every_entry_point_to_the_private_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            stand_in = Path(tmp) / "home/venv/bin/python"
            stand_in.parent.mkdir(parents=True)
            stand_in.write_text("#!/bin/sh\necho SWITCHED\n")
            stand_in.chmod(0o755)
            env = clean_env(
                XRAY_HOME=str(Path(tmp) / "home"), XRAY_CONFIG=str(Path(tmp) / "c.json"),
                PYTHONPATH=self.old_library(tmp),
            )
            p = subprocess.run(
                [sys.executable, str(XRAY), "config"], cwd=tmp, text=True, capture_output=True, env=env, timeout=120
            )
            self.assertIn("SWITCHED", p.stdout, p.stdout + p.stderr)
            # With a supported version the private environment is not needed and not used.
            p = subprocess.run(
                [sys.executable, str(XRAY), "config"], cwd=tmp, text=True, capture_output=True,
                env=clean_env(XRAY_HOME=str(Path(tmp) / "home"), XRAY_CONFIG=str(Path(tmp) / "c.json")), timeout=120,
            )
            self.assertNotIn("SWITCHED", p.stdout)

    def test_the_accepted_versions_are_the_ones_requirements_txt_states(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import _bootstrap

        low, high = _bootstrap.REQUIRED_FROM, _bootstrap.REQUIRED_BELOW
        stated = (ROOT / "requirements.txt").read_text().split()[0]
        self.assertEqual(stated, f"jsonschema>={low[0]}.{low[1]},<{high}")
        self.assertTrue(_bootstrap.usable(_bootstrap.jsonschema_version()))

        def supported(text):
            return _bootstrap.usable(_bootstrap.parse_version(text))

        self.assertTrue(supported("4.21.0"))
        self.assertTrue(supported("4.26.0rc1"))
        for version in ("3.2.0", "4.20.0", "5.0.0", "not a version"):
            self.assertFalse(supported(version), version)

    def test_the_private_environment_is_looked_up_outside_the_framework(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import _bootstrap

        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("XRAY_HOME")
            os.environ["XRAY_HOME"] = tmp
            try:
                self.assertEqual(_bootstrap.user_env(), Path(tmp) / "venv")
            finally:
                if old is None:
                    del os.environ["XRAY_HOME"]
                else:
                    os.environ["XRAY_HOME"] = old
        self.assertFalse(_bootstrap.user_env().resolve().is_relative_to(ROOT))


class StageGuardTests(Front):
    profile = "LITE"
    in_repo = True

    def hook(self, path, agent="xray:xray-stage", tool="Edit"):
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": tool,
            "tool_input": {"file_path": str(path)},
            "cwd": str(self.repo),
            "agent_type": agent,
        }
        if agent is None:
            del event["agent_type"]
        p = subprocess.run(
            [sys.executable, str(GUARD)], input=json.dumps(event), text=True, capture_output=True
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        if not p.stdout.strip():
            return None
        out = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        return out["permissionDecisionReason"]

    def test_stage_sub_agents_cannot_edit_source_in_read_only_stages(self):
        self.ok("run", "00A", "--harness", "none")
        source = self.repo / "src/server.js"
        reason = self.hook(source)
        self.assertIn("read-only for project source", reason)
        self.assertIn("src/server.js", reason)
        self.assertIsNotNone(self.hook(self.repo / "brand-new.txt", tool="Write"))
        self.assertIsNotNone(self.hook("src/server.js"))  # relative to cwd
        # The record itself, other agents, the main session and other folders are untouched.
        self.assertIsNone(self.hook(self.ws / "01-system-xray/overview.md"))
        self.assertIsNone(self.hook(source, agent="general-purpose"))
        self.assertIsNone(self.hook(source, agent=None))
        self.assertIsNone(self.hook(self.root / "elsewhere.txt"))

    def test_an_approved_package_opens_only_its_own_paths(self):
        receipts = self.ws / "sessions/launch-receipts"
        receipts.mkdir(parents=True, exist_ok=True)
        (receipts / "r.json").write_text(
            json.dumps({"stage": "05", "role": "IMPLEMENTER", "work_package_id": "WP-001", "recorded_at": "2999"})
        )
        ledger = read(self.ws / "project-ledger.json")
        ledger["work_packages"] = [{"id": "WP-001", "status": "APPROVED", "allowed_paths": ["src/*.js"]}]
        (self.ws / "project-ledger.json").write_text(json.dumps(ledger))
        self.assertIsNone(self.hook(self.repo / "src/server.js"))
        self.assertIn("outside the approved boundary", self.hook(self.repo / "README.md"))

    def implementer_launch(self, *packages):
        receipts = self.ws / "sessions/launch-receipts"
        receipts.mkdir(parents=True, exist_ok=True)
        (receipts / "r.json").write_text(
            json.dumps({"stage": "05", "role": "IMPLEMENTER", "work_package_id": "WP-001", "recorded_at": "2999"})
        )
        ledger = read(self.ws / "project-ledger.json")
        ledger["work_packages"] = list(packages)
        (self.ws / "project-ledger.json").write_text(json.dumps(ledger))

    def test_without_an_approved_boundary_nothing_is_editable(self):
        # Each of these used to let every edit through.
        source = self.repo / "src/server.js"
        self.implementer_launch()
        self.assertIn("not in the record", self.hook(source))
        self.implementer_launch({"id": "WP-001", "status": "PROPOSED", "allowed_paths": ["src/*.js"]})
        self.assertIn("not approved by the owner", self.hook(source))
        self.implementer_launch({"id": "WP-001", "status": "APPROVED"})
        self.assertIn("no `allowed_paths`", self.hook(source))
        self.implementer_launch({"id": "WP-001", "status": "IN_PROGRESS", "allowed_paths": []})
        self.assertIn("no `allowed_paths`", self.hook(source))
        (self.ws / "project-ledger.json").write_text("{ not json")
        self.assertIn("could not be read", self.hook(source))

    def test_the_boundary_is_the_one_the_session_was_launched_with(self):
        # The ledger is a file a session can write, and it stays writable. Naming more paths in
        # it during a session opens nothing: the launch receipt, which the session cannot edit
        # with the file tools, holds the boundary.
        receipts = self.ws / "sessions/launch-receipts"
        receipts.mkdir(parents=True, exist_ok=True)
        (receipts / "r.json").write_text(
            json.dumps(
                {
                    "stage": "05",
                    "role": "IMPLEMENTER",
                    "work_package_id": "WP-001",
                    "recorded_at": "2999",
                    "allowed_paths": ["src/*.js"],
                }
            )
        )
        ledger = read(self.ws / "project-ledger.json")

        def package_names(paths):
            ledger["work_packages"] = [{"id": "WP-001", "status": "APPROVED", **paths}]
            (self.ws / "project-ledger.json").write_text(json.dumps(ledger))

        package_names({"allowed_paths": ["src/*.js"]})
        self.assertIsNone(self.hook(self.repo / "src/server.js"))
        self.assertIn("outside the approved boundary", self.hook(self.repo / "README.md"))
        for changed in ({"allowed_paths": ["**"]}, {"allowed_paths": ["src/*.js", "README.md"]}, {}):
            package_names(changed)
            for target in ("README.md", "src/server.js"):
                reason = self.hook(self.repo / target)
                self.assertIsNotNone(reason, (changed, target))
                self.assertIn("not the ones this session was launched with (src/*.js)", reason)
                self.assertIn(target, reason)
            self.assertIsNone(self.hook(self.ws / "05-implementation/WP-001/report.md"))
        self.assertIn("changed only by `xray` commands", self.hook(receipts / "r.json", tool="Write"))

    def test_files_that_carry_authority_and_the_project_s_git_are_not_edited(self):
        self.ok("run", "00A", "--harness", "none")
        for inner in (
            "state/project-state.json",
            "state/project-policy.json",
            "state/approvals.jsonl",
            "sessions/launch-receipts/another.json",
            "baselines/sources/capture.json",
        ):
            self.assertIn("changed only by `xray` commands", self.hook(self.ws / inner, tool="Write"), inner)
        self.assertIn("`.git` directory", self.hook(self.repo / ".git/config"))
        # The rest of the record stays the session's to write.
        self.assertIsNone(self.hook(self.ws / "project-ledger.json"))
        self.assertIsNone(self.hook(self.ws / "sessions/handoffs/01.md", tool="Write"))

    def test_an_approved_package_that_names_no_paths_opens_none(self):
        receipts = self.ws / "sessions/launch-receipts"
        receipts.mkdir(parents=True, exist_ok=True)
        (receipts / "r.json").write_text(
            json.dumps({"stage": "05", "role": "IMPLEMENTER", "work_package_id": "WP-001", "recorded_at": "2999"})
        )
        ledger = read(self.ws / "project-ledger.json")
        for package, says in (
            ({"id": "WP-001", "status": "APPROVED"}, "has no `allowed_paths`"),
            ({"id": "WP-001", "status": "APPROVED", "allowed_paths": []}, "has no `allowed_paths`"),
            ({"id": "WP-001"}, "not approved by the owner"),
            ({"id": "WP-other", "status": "APPROVED", "allowed_paths": ["src/*.js"]}, "not in the record"),
        ):
            ledger["work_packages"] = [package]
            (self.ws / "project-ledger.json").write_text(json.dumps(ledger))
            reason = self.hook(self.repo / "src/server.js")
            self.assertIsNotNone(reason, package)
            self.assertIn("WP-001", reason)
            self.assertIn(says, reason)
            self.assertNotIn("None", reason)
            self.assertIn("src/server.js", reason)
            # The record stays writable, so the session can report it.
            self.assertIsNone(self.hook(self.ws / "05-implementation/WP-001/report.md"))

    def test_the_guard_fails_open_on_anything_unexpected(self):
        p = subprocess.run([sys.executable, str(GUARD)], input="not json", text=True, capture_output=True)
        self.assertEqual((p.returncode, p.stdout), (0, ""))


class PluginPackagingTests(unittest.TestCase):
    def test_manifests_name_one_plugin_served_from_this_repository(self):
        plugin = read(ROOT / ".claude-plugin/plugin.json")
        market = read(ROOT / ".claude-plugin/marketplace.json")
        self.assertEqual(plugin["name"], "xray")
        self.assertNotIn("version", plugin)  # the commit is the version
        self.assertEqual(plugin["license"], "MIT")
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))
        self.assertEqual([(p["name"], p["source"]) for p in market["plugins"]], [("xray", "./")])
        hooks = read(ROOT / "hooks/hooks.json")["hooks"]["PreToolUse"]
        self.assertIn("source_guard.py", hooks[0]["hooks"][0]["command"])
        self.assertTrue(os.access(ROOT / "bin/xray", os.X_OK))

    def test_skill_and_stage_agent_are_well_formed(self):
        for path, name in (("skills/audit/SKILL.md", "audit"), ("agents/xray-stage.md", "xray-stage")):
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), path)
            front = text.split("---\n")[1]
            self.assertIn(f"name: {name}\n", front)
            self.assertIn("description: ", front)
        skill = (ROOT / "skills/audit/SKILL.md").read_text(encoding="utf-8")
        for command in ("xray setup", "xray next", "xray init", "xray autopilot", "xray reset", "xray share"):
            self.assertIn(command, skill)
        self.assertIn("xray-stage", skill)

    def test_fallback_launcher_runs_the_same_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = subprocess.run(
                [sys.executable, str(ROOT / "skills/audit/scripts/xray"), "config"],
                cwd=tmp,
                text=True,
                capture_output=True,
                env=clean_env(XRAY_CONFIG=str(Path(tmp) / "c.json")),
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("in_repo", p.stdout)
            lost = subprocess.run(
                [sys.executable, str(ROOT / "skills/audit/scripts/xray"), "config"],
                cwd=tmp,
                text=True,
                capture_output=True,
                env=clean_env(XRAY_FRAMEWORK=tmp),
            )
            self.assertNotEqual(lost.returncode, 0)
            self.assertIn("X-RAY framework not found", lost.stderr)


if __name__ == "__main__":
    unittest.main()
