"""Monthly amounts on the audited project's own bill, each with its price source,
and the audit areas a session derives from the project instead of picking from a list."""

import json
import subprocess
import sys

from tests.test_v52_governance import FIN, ROOT, read
from tests.test_v54_usability import XRAY, Front

sys.path.insert(0, str(ROOT / "tools"))
import concerns  # noqa: E402
import pipeline  # noqa: E402

NOW = "2026-01-01T00:00:00Z"
EV = {"id": "EV-001", "title": "read", "kind": "CONFIG", "assertion": "a", "collected_at": NOW, "source_refs": ["src/server.js:1-5"]}
PRICE = {"id": "EV-010", "title": "Price list", "kind": "DOCUMENT", "assertion": "Provider price page read in this session: 0.50 an hour for this size in this region", "collected_at": NOW, "source_refs": ["docs/PRICES.md:1"]}
BUDGET = {"id": "EV-011", "title": "Stated budget", "kind": "OWNER", "assertion": "The owner states 300 USD a month for everything", "collected_at": NOW, "source_refs": ["README.md:1"]}
COVERED = {"stage": "01", "rationale": "looked", "discovery_status": "PARTIAL", "review_status": "PARTIAL", "verification_status": "NOT_INSPECTED", "acceptance_status": "NOT_INSPECTED"}


def recalled(scenario, low, high, **extra):
    return {"scenario": scenario, "currency": "USD", "monthly_low": low, "monthly_high": high, "price_basis": "RECALLED_UNVERIFIED", "assumptions": ["1 instance, 730 h at a recalled hourly price"], "confirm_with": "the provider's price page", **extra}


def read_price(scenario, amount, **extra):
    return {"scenario": scenario, "currency": "USD", "monthly_low": amount, "monthly_high": amount, "price_basis": "PRICE_EVIDENCE", "pricing_evidence_ids": ["EV-010"], "assumptions": ["1 instance, 730 h at 0.50 an hour"], **extra}


def node(nid, title, **cost_profile):
    return {"id": nid, "title": title, "kind": "INFRASTRUCTURE", "reality": "AS_IS", "entity_id": nid, "snapshot_id": "s", "source_refs": ["src/server.js"], "evidence_ids": ["EV-001"], "cost_profile": {"cost_bearing": True, "billing_model": "FIXED", **cost_profile}}


def finding(fid, **extra):
    return {"id": fid, "title": f"Issue {fid}", "severity": "P2", "status": "EVIDENCE_BACKED", "observed": "o", "expected": "e", "source_refs": ["src/server.js:1"], "evidence_ids": ["EV-001"], "concerns": ["COST_EFFICIENCY"], **extra}


class Base(Front):
    profile = "QUICK"

    def setUp(self):
        super().setUp()
        self.add("evidence", [EV, PRICE, BUDGET])

    def rejected(self, collection, record):
        p = subprocess.run(
            [sys.executable, str(XRAY), "add-record", "--collection", collection, "--file", "-"],
            cwd=self.repo, input=json.dumps(record), text=True, capture_output=True, env=self.env, timeout=120,
        )
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def sweep_done(self):
        self.ok("run", "01")
        self.ok("stage", "--stage", "01", "--status", "COMPLETE")


class AmountRuleTests(Base):
    def test_an_amount_says_where_its_price_comes_from_or_is_rejected(self):
        # A recalled price is allowed when it says so and names where to confirm it.
        self.add("nodes", node("SYS-db", "Database", estimates=[recalled("AS_CONFIGURED", 520, 640)]))
        # A price read in this session cites the evidence record.
        self.add("nodes", node("SYS-vm", "Server", estimates=[read_price("AS_CONFIGURED", 365)]))
        self.assertIn("ERRORS=0", self.ok("check"))
        # Claiming a read price without the evidence is the one thing that never passes.
        claimed = read_price("AS_CONFIGURED", 365)
        del claimed["pricing_evidence_ids"]
        out = self.rejected("nodes", node("SYS-cache", "Cache", estimates=[claimed]))
        self.assertIn("price_basis PRICE_EVIDENCE needs pricing_evidence_ids", out)
        self.assertIn("never invent prices", out)
        out = self.rejected("nodes", node("SYS-cache", "Cache", estimates=[read_price("AS_CONFIGURED", 365, pricing_evidence_ids=["EV-404"])]))
        self.assertIn("pricing evidence missing: EV-404", out)
        silent = recalled("AS_CONFIGURED", 10, 20)
        del silent["confirm_with"]
        self.assertIn("a recalled price needs confirm_with", self.rejected("nodes", node("SYS-cache", "Cache", estimates=[silent])))

    def test_amount_shape_rules(self):
        self.assertIn("monthly_low > monthly_high", self.rejected("nodes", node("SYS-a", "A", estimates=[recalled("AS_CONFIGURED", 50, 20)])))
        self.assertIn(
            "second estimate for the same scenario and currency",
            self.rejected("nodes", node("SYS-a", "A", estimates=[recalled("AS_CONFIGURED", 1, 2), recalled("AS_CONFIGURED", 3, 4)])),
        )
        unnamed = recalled("AS_CONFIGURED", 1, 2)
        del unnamed["scenario"]
        self.assertIn("needs scenario", self.rejected("nodes", node("SYS-a", "A", estimates=[unnamed])))
        free = node("SYS-a", "A", estimates=[recalled("AS_CONFIGURED", 1, 2)])
        free["cost_profile"]["cost_bearing"] = False
        self.assertIn("not cost_bearing", self.rejected("nodes", free))
        # The schema refuses a made-up basis and a missing sum.
        self.rejected("nodes", node("SYS-a", "A", estimates=[recalled("AS_CONFIGURED", 1, 2, price_basis="GUESS")]))
        self.rejected("nodes", node("SYS-a", "A", estimates=[recalled("AS_CONFIGURED", 1, 2, assumptions=[])]))

    def test_a_budget_is_stated_never_inferred(self):
        budget = {"monthly_amount": 300, "currency": "USD", "covers": "PROJECT", "evidence_ids": []}
        self.assertIn("never infer a budget", self.rejected("nodes", node("APP-all", "Everything", budget=budget)))
        self.assertIn("budget evidence missing: EV-404", self.rejected("nodes", node("APP-all", "Everything", budget={**budget, "evidence_ids": ["EV-404"]})))
        self.add("nodes", node("APP-all", "Everything", budget={**budget, "evidence_ids": ["EV-011"]}))

    def test_money_on_a_finding_follows_the_same_rules(self):
        impact = {"effect": "SAVED_IF_FIXED", "currency": "USD", "monthly_low": 400, "monthly_high": 560, "price_basis": "RECALLED_UNVERIFIED", "assumptions": ["today's size against the smallest that fits"], "confirm_with": "the provider's price page"}
        self.add("findings", finding("FND-001", cost_impact=impact))
        self.assertIn("cost_impact needs effect", self.rejected("findings", finding("FND-002", cost_impact={k: v for k, v in impact.items() if k != "effect"})))
        self.assertIn("a recalled price needs confirm_with", self.rejected("findings", finding("FND-002", cost_impact={k: v for k, v in impact.items() if k != "confirm_with"})))
        fin = {"category": "DATA_INFRASTRUCTURE", "usage_mode": "LEGITIMATE_UNEXPECTED", "exposure": {"assessment": "ESTIMATE", "bound": "BOUNDED", "level": "HIGH"}}
        out = self.rejected("findings", finding("FND-003", concerns=[FIN], financial=fin))
        self.assertIn("estimated exposure needs period, currency, low, high, assumptions, confirm_with", out)
        fin["exposure"].update({"period": "month", "currency": "USD", "low": 900, "high": 1200, "assumptions": ["10 nodes at the configured maximum"], "confirm_with": "the provider's price page"})
        self.add("findings", finding("FND-003", concerns=[FIN], financial=fin))
        self.assertIn("ERRORS=0", self.ok("check"))


class AfterTheSweepTests(Base):
    def test_check_names_components_without_an_amount_and_missing_project_areas(self):
        self.add("nodes", [node("SYS-db", "Database", estimates=[recalled("AS_CONFIGURED", 520, 640)]), node("SYS-vm", "Server"), node("SYS-llm", "LLM", billing_model="USAGE_BASED")])
        # Nothing is expected before the audit stage is complete.
        self.assertIn("ERRORS=0 WARNINGS=0", self.ok("check"))
        self.sweep_done()
        out = self.ok("check")
        self.assertIn("ERRORS=0", out)
        self.assertIn("COST AMOUNTS MISSING (2 of 3 cost-bearing components): SYS-vm, SYS-llm", out)
        self.assertIn("PROJECT AREAS NOT DERIVED", out)
        # Asking the owner is a valid record for a quantity the repository does not state.
        self.add("unknowns", {"id": "UNK-001", "title": "LLM volume", "question": "How many requests a month?", "blocks_phase": 4, "related_node_ids": ["SYS-llm"]})
        out = self.ok("check")
        self.assertIn("COST AMOUNTS MISSING (1 of 3 cost-bearing components): SYS-vm", out)
        # Saying what kind of project this is settles the first warning.
        self.add("coverage", {"scope_id": "PROJECT_PROFILE", **COVERED, "rationale": "A hosted web service with paying users."})
        self.assertNotIn("PROJECT AREAS NOT DERIVED", self.ok("check"))
        # A finding that names an area nobody recorded is called out, then settled by the record.
        self.add("findings", finding("FND-001", concerns=["DATA_INTEGRITY"], project_areas=["TENANT_ISOLATION"]))
        self.assertIn("PROJECT AREAS WITHOUT A RECORD: findings name TENANT_ISOLATION", self.ok("check"))
        self.add("coverage", {"scope_id": "PROJECT:TENANT_ISOLATION", **COVERED, "rationale": "Applies because every table is shared by all customers."})
        out = self.ok("check")
        self.assertNotIn("PROJECT AREAS", out)
        self.assertIn("ERRORS=0", out)

    def test_project_area_names_are_free_but_well_formed(self):
        self.add("findings", finding("FND-001", project_areas=["SAVE_DATA_INTEGRITY", "UPDATE_ROLLBACK"]))
        self.rejected("findings", finding("FND-002", project_areas=["save data"]))

    def test_a_missing_project_profile_is_named_even_when_areas_are_recorded(self):
        self.add("coverage", {"scope_id": "PROJECT:TENANT_ISOLATION", **COVERED, "rationale": "Applies because every table is shared by all customers."})
        self.sweep_done()
        out = self.ok("check")
        self.assertIn("PROJECT PROFILE MISSING", out)
        self.assertNotIn("PROJECT AREAS NOT DERIVED", out)
        self.assertIn("- Kind of project: not recorded", self.ok("report", "--no-write"))
        # The profile settles it; a profile with no derived area stays a valid record.
        self.add("coverage", {"scope_id": "PROJECT_PROFILE", **COVERED, "rationale": "A hosted web service with paying users."})
        self.assertNotIn("PROJECT PROFILE", self.ok("check"))
        self.assertEqual(concerns.project_area_warnings({"coverage": [{"scope_id": "PROJECT_PROFILE"}]}), [])

    def test_an_answered_question_no_longer_stands_in_for_the_amount(self):
        self.add("nodes", node("SYS-llm", "LLM", billing_model="USAGE_BASED"))
        self.add("unknowns", {"id": "UNK-001", "title": "LLM volume", "question": "How many requests a month?", "blocks_phase": 4, "related_node_ids": ["SYS-llm"]})
        self.sweep_done()
        self.assertNotIn("COST AMOUNTS MISSING", self.ok("check"))
        # Once the owner has answered, the quantity is known and the amount is owed.
        code, out = self.tty("answer", "UNK-001", "About 40,000 requests a month", typed=[])
        self.assertEqual(code, 0, out)
        out = self.ok("check")
        self.assertIn("COST AMOUNTS MISSING (1 of 1 cost-bearing components): SYS-llm", out)
        self.assertIn("no open question to the owner", out)
        amount = self.root / "amount.json"
        amount.write_text(json.dumps(node("SYS-llm", "LLM", billing_model="USAGE_BASED", estimates=[recalled("AT_STATED_LOAD", 80, 120)])))
        self.ok("add-record", "--collection", "nodes", "--file", amount, "--replace")
        self.assertNotIn("COST AMOUNTS MISSING", self.ok("check"))


class ReportTests(Base):
    def picture(self):
        self.add("nodes", [
            {"id": "APP-all", "title": "Everything", "kind": "PRODUCT", "reality": "AS_IS", "entity_id": "APP-all", "snapshot_id": "s", "cost_profile": {"cost_bearing": False, "budget": {"monthly_amount": 300, "currency": "USD", "covers": "PROJECT", "evidence_ids": ["EV-011"]}}},
            node("SYS-db", "Database", estimates=[recalled("AS_CONFIGURED", 520, 640)]),
            node("SYS-vm", "Servers", estimates=[read_price("AS_CONFIGURED", 365), read_price("AT_CONFIGURED_MAXIMUM", 3650, assumptions=["10 instances at the autoscaling maximum"])]),
            node("SYS-llm", "LLM", billing_model="USAGE_BASED"),
        ])
        self.add("findings", [
            finding("FND-001", cost_impact={"effect": "SAVED_IF_FIXED", "currency": "USD", "monthly_low": 400, "monthly_high": 560, "price_basis": "RECALLED_UNVERIFIED", "assumptions": ["smaller size"], "confirm_with": "the provider's price page"}),
            finding("FND-002", cost_impact={"effect": "AT_RISK_WHILE_OPEN", "currency": "USD", "monthly_low": 3285, "monthly_high": 3285, "price_basis": "PRICE_EVIDENCE", "pricing_evidence_ids": ["EV-010"], "assumptions": ["9 more instances"]}),
        ])

    def test_report_shows_the_bill_its_sources_and_the_budget(self):
        self.picture()
        report = self.ok("report", "--no-write")
        self.assertIn("## What this project costs to run", report)
        section = report.split("## What this project costs to run", 1)[1].split("\n## ", 1)[0]
        self.assertIn("| SYS-db (Database) | 520 to 640 USD | — | — | ESTIMATE, price recalled and not verified |", section)
        self.assertIn("| SYS-vm (Servers) | 365 USD | 3,650 USD | — | price read from a recorded source (EV-010) |", section)
        # Totals: the floor adds what is paid before any traffic; the maximum falls back to the floor
        # for a component with no configured ceiling. One recalled price makes the total an estimate.
        self.assertIn("**As configured:** 885 to 1,005 USD a month across 2 components (ESTIMATE: at least one price is recalled)", section)
        self.assertIn("**At the configured maximum:** 4,170 to 4,290 USD a month", section)
        self.assertIn("**Stated budget for the project:** 300 USD a month (EV-011). The as-configured amount is 3.0 to 3.4 times that.", section)
        # A component without an amount is named, never counted as zero.
        self.assertIn("**No amount yet:** 1 of 3 cost-bearing components: SYS-llm (LLM). They are not counted as zero.", section)
        self.assertIn("- SYS-db, as configured: 1 instance, 730 h at a recalled hourly price. Confirm with: the provider's price page.", section)
        self.assertIn("- SYS-vm, at the configured maximum: 10 instances at the autoscaling maximum. Price source: EV-010.", section)
        # Money on findings is listed largest first and not added up.
        money = section.split("Money on open findings", 1)[1]
        self.assertLess(money.index("FND-002"), money.index("FND-001"))
        self.assertIn("at risk while open: 3,285 USD a month · price read from a recorded source (EV-010)", money)
        self.assertIn("saved if fixed: 400 to 560 USD a month · ESTIMATE, price recalled and not verified", money)

    def test_report_has_no_cost_section_without_cost_records_and_says_when_no_area_was_derived(self):
        report = self.ok("report", "--no-write")
        self.assertNotIn("## What this project costs to run", report)
        self.assertIn("- None recorded: this audit asked only the questions every project gets", report)

    def test_report_lists_the_areas_derived_from_the_project(self):
        self.add("coverage", [
            {"scope_id": "PROJECT_PROFILE", **COVERED, "rationale": "A hosted web service with paying users."},
            {"scope_id": "PROJECT:TENANT_ISOLATION", **COVERED, "rationale": "Applies because every table is shared by all customers."},
            {"scope_id": "PROJECT:PLAN_LIMITS", **COVERED, "review_status": "COMPLETE", "rationale": "Applies because plans are enforced in the client only."},
        ])
        self.add("findings", finding("FND-001", concerns=["DATA_INTEGRITY"], project_areas=["TENANT_ISOLATION"]))
        report = self.ok("report", "--no-write")
        self.assertIn("- Kind of project: A hosted web service with paying users.", report)
        self.assertIn("- TENANT_ISOLATION: review PARTIAL · 1 open finding — Applies because every table is shared by all customers.", report)
        self.assertIn("- PLAN_LIMITS: review COMPLETE · 0 open findings — Applies because plans are enforced in the client only.", report)

    def test_totals_keep_currencies_apart(self):
        ledger = {"nodes": [
            node("SYS-a", "A", estimates=[read_price("AS_CONFIGURED", 100)]),
            node("SYS-b", "B", estimates=[{**read_price("AS_CONFIGURED", 50), "currency": "EUR"}]),
        ]}
        totals = concerns.cost_picture(ledger)["totals"]
        self.assertEqual(totals["USD"]["floor"][:2], [100.0, 100.0])
        self.assertEqual(totals["EUR"]["floor"][:2], [50.0, 50.0])
        self.assertFalse(totals["USD"]["recalled"])
        lines = "\n".join(concerns.cost_lines(ledger, []))
        self.assertIn("**As configured:** 100 USD a month across 1 component.", lines)
        self.assertNotIn("ESTIMATE", lines.split("confirm it before acting on it.", 1)[1])

    def test_views_of_one_component_are_one_line_on_the_bill(self):
        def view(nid, reality, entity, **profile):
            return {**node(nid, "Database", **profile), "reality": reality, "entity_id": entity}

        budget = {"monthly_amount": 300, "currency": "USD", "covers": "PROJECT", "evidence_ids": ["EV-011"]}
        ledger = {"nodes": [
            view("SYS-db-as-is", "AS_IS", "SYS-db", estimates=[read_price("AS_CONFIGURED", 600)], budget=budget),
            view("SYS-db-to-be", "TO_BE", "SYS-db", estimates=[read_price("AS_CONFIGURED", 200)], budget=budget),
            view("SYS-db-as-built", "AS_BUILT", "SYS-db", estimates=[read_price("AS_CONFIGURED", 250)], budget=budget),
            view("SYS-cache-to-be", "TO_BE", "SYS-cache", estimates=[read_price("AS_CONFIGURED", 90)]),
            view("SYS-queue-as-is", "AS_IS", "SYS-queue"),
            view("SYS-queue-as-built", "AS_BUILT", "SYS-queue"),
        ]}
        picture = concerns.cost_picture(ledger)
        # The bill counts the newest view of what exists: not the old view and not the plan beside it.
        self.assertEqual([n["id"] for n in picture["nodes"]], ["SYS-db-as-built", "SYS-queue-as-built"])
        self.assertEqual(picture["totals"]["USD"]["floor"], [250.0, 250.0, 1])
        self.assertEqual([b["node"]["id"] for b in picture["budgets"]], ["SYS-db-as-built"])
        self.assertEqual([n["id"] for n in picture["planned"]], ["SYS-cache-to-be"])
        lines = "\n".join(concerns.cost_lines(ledger, []))
        self.assertIn("**As configured:** 250 USD a month across 1 component.", lines)
        self.assertEqual(lines.count("**Stated budget for the project:**"), 1)
        self.assertIn("**No amount yet:** 1 of 2 cost-bearing components: SYS-queue-as-built (Database).", lines)
        self.assertIn("**Planned, not in these numbers:** SYS-cache-to-be (Database)", lines)
        self.assertNotIn("SYS-db-as-is", lines)
        # One component without an amount is one warning entry, whatever the number of views.
        self.assertIn("(1 of 2 cost-bearing components): SYS-queue-as-built have", concerns.cost_amount_warnings(ledger)[0])
        # A newer view that says nothing about cost does not hide the one that does.
        silent = {k: v for k, v in view("SYS-db-as-built", "AS_BUILT", "SYS-db").items() if k != "cost_profile"}
        kept = concerns.cost_picture({"nodes": [ledger["nodes"][0], silent]})
        self.assertEqual([n["id"] for n in kept["nodes"]], ["SYS-db-as-is"])

    def test_an_open_question_covers_every_view_of_its_component(self):
        def view(nid, reality):
            return {**node(nid, "LLM", billing_model="USAGE_BASED"), "reality": reality, "entity_id": "SYS-llm"}

        question = {"id": "UNK-001", "question": "How many requests a month?", "related_node_ids": ["SYS-llm-as-is"]}
        ledger = {"nodes": [view("SYS-llm-as-is", "AS_IS"), view("SYS-llm-as-built", "AS_BUILT")], "unknowns": [question]}
        # The question names the older view; the newer view stands for the same component on the bill.
        self.assertEqual(concerns.cost_amount_warnings(ledger), [])
        # A question that names the component itself counts the same way.
        ledger["unknowns"] = [{**question, "related_node_ids": ["SYS-llm"]}]
        self.assertEqual(concerns.cost_amount_warnings(ledger), [])
        # Once answered the amount is owed, and a question about another component never covered it.
        for unknowns in ([{**question, "answer": {"text": "About 40,000"}}], [{**question, "related_node_ids": ["SYS-db"]}]):
            ledger["unknowns"] = unknowns
            self.assertIn("(1 of 1 cost-bearing components): SYS-llm-as-built have", concerns.cost_amount_warnings(ledger)[0])

    def test_a_stated_budget_survives_a_newer_view_that_does_not_repeat_it(self):
        def view(nid, reality, **profile):
            return {**node(nid, "Database", **profile), "reality": reality, "entity_id": "SYS-db"}

        def budgets(ledger):
            return [(b["node"]["id"], b["monthly_amount"]) for b in concerns.cost_picture(ledger)["budgets"]]

        limit = {"monthly_amount": 300, "currency": "USD", "covers": "COMPONENT", "evidence_ids": ["EV-011"]}
        as_is = view("SYS-db-as-is", "AS_IS", estimates=[read_price("AS_CONFIGURED", 600)], budget=limit)
        as_built = view("SYS-db-as-built", "AS_BUILT", estimates=[read_price("AS_CONFIGURED", 250)])
        ledger = {"nodes": [as_is, as_built]}
        # The older view keeps the owner's limit on record; it is held against the view on the bill.
        self.assertEqual(budgets(ledger), [("SYS-db-as-built", 300)])
        lines = "\n".join(concerns.cost_lines(ledger, []))
        self.assertIn("**Stated budget for SYS-db-as-built:** 300 USD a month (EV-011). The as-configured amount is within it.", lines)
        self.assertEqual(lines.count("**Stated budget"), 1)
        # A limit restated on the newer view replaces the older one.
        restated = view("SYS-db-as-built", "AS_BUILT", estimates=[read_price("AS_CONFIGURED", 250)], budget={**limit, "monthly_amount": 200})
        self.assertEqual(budgets({"nodes": [as_is, restated]}), [("SYS-db-as-built", 200)])
        # A limit recorded only on the plan is still the owner's statement, but one stated for
        # what exists comes first.
        plan = view("SYS-db-to-be", "TO_BE", budget={**limit, "monthly_amount": 150})
        self.assertEqual(budgets({"nodes": [as_built, plan]}), [("SYS-db-as-built", 150)])
        self.assertEqual(budgets({"nodes": [as_is, plan, as_built]}), [("SYS-db-as-built", 300)])
        self.assertEqual(budgets({"nodes": [plan]}), [("SYS-db-to-be", 150)])

    def test_a_plan_for_a_component_that_exists_is_not_called_planned_only(self):
        def plan(nid, title, entity, amount):
            return {**node(nid, title, estimates=[read_price("AS_CONFIGURED", amount)]), "reality": "TO_BE", "entity_id": entity}

        # The search service exists today; its record says nothing about cost. Only the plan does.
        exists = {k: v for k, v in node("SYS-search-as-is", "Search").items() if k != "cost_profile"}
        exists["entity_id"] = "SYS-search"
        ledger = {"nodes": [exists, plan("SYS-search-to-be", "Search", "SYS-search", 90), plan("SYS-cache-to-be", "Cache", "SYS-cache", 40)]}
        picture = concerns.cost_picture(ledger)
        self.assertEqual([n["id"] for n in picture["planned"]], ["SYS-cache-to-be"])
        self.assertEqual([n["id"] for n in picture["plan_only_cost"]], ["SYS-search-to-be"])
        self.assertEqual(picture["totals"], {})
        lines = "\n".join(concerns.cost_lines(ledger, []))
        self.assertIn("**Planned, not in these numbers:** SYS-cache-to-be (Cache). No record says they exist yet.", lines)
        self.assertIn(
            "**Cost recorded on the plan only, not in these numbers:** SYS-search-to-be (Search). "
            "They exist today, and the record of what exists puts no cost on them.",
            lines,
        )
        # The section is still written when the plan of an existing component is all there is.
        alone = "\n".join(concerns.cost_lines({"nodes": ledger["nodes"][:2]}, []))
        self.assertIn("SYS-search-to-be (Search)", alone)
        self.assertNotIn("No record says they exist yet", alone)


class PromptTests(Base):
    def test_quick_prompt_examples_for_amounts_and_project_areas_are_valid_records(self):
        text = (ROOT / "phases/QUICK_XRAY.md").read_text()
        block = text.split("```json\n")[2].split("```", 1)[0]
        seen = []
        for line in block.strip().splitlines():
            collection, payload = line.split(None, 1)
            record = json.loads(payload.replace("<AREA_YOU_NAMED>", "SAVE_DATA_INTEGRITY"))
            if "collected_at" in record:
                record["collected_at"] = NOW
            self.add(collection, record)
            seen.append(collection)
        self.assertEqual(sorted(set(seen)), ["coverage", "evidence", "findings", "nodes"])
        self.assertIn("ERRORS=0", self.ok("check"))
        report = self.ok("report", "--no-write")
        self.assertIn("| SYS-db (Primary database) | 520 to 640 USD |", report)
        self.assertIn("**Stated budget for SYS-db:** 300 USD a month (EV-003). The as-configured amount is 1.7 to 2.1 times that.", report)
        self.assertIn("- SAVE_DATA_INTEGRITY: review PARTIAL", report)

    def test_areas_file_examples_for_project_areas_are_valid_records(self):
        text = (ROOT / "common/12_AUDIT_AREAS.md").read_text()
        block = text.split("```text\n", 1)[1].split("```", 1)[0]
        self.add("evidence", [{**EV, "id": "EV-002"}, {**EV, "id": "EV-040"}])
        records = [json.loads(line) for line in block.strip().splitlines()]
        self.assertEqual([r["scope_id"] for r in records], ["PROJECT_PROFILE", "PROJECT:SAVE_DATA_INTEGRITY"])
        self.add("coverage", records)
        self.assertIn("ERRORS=0", self.ok("check"))

    def test_every_profile_is_told_to_put_amounts_and_derive_project_areas(self):
        quick = (ROOT / "phases/QUICK_XRAY.md").read_text()
        self.assertIn("**Put a monthly amount on it.**", quick)
        self.assertIn("## 4c — The areas this project adds (always)", quick)
        self.assertIn("never pass a remembered one off as read", quick)
        # LITE runs the QUICK prompt with differences; FULL plans, runs and records the same two things.
        lite = (ROOT / "phases/LITE_01.md").read_text()
        self.assertIn("phases/QUICK_XRAY.md", lite)
        self.assertIn("cost_profile.budget", lite)
        for name in ("01_UNIVERSAL_SYSTEM_XRAY.md", "02_DOMAIN_DEEP_AUDIT.md", "03_CROSS_SYSTEM_AUDIT.md"):
            body = (ROOT / "phases" / name).read_text()
            self.assertIn("project_area", body, name)
            self.assertIn("§2a", body, name)
        areas = (ROOT / "common/12_AUDIT_AREAS.md").read_text()
        self.assertIn("## 5 — Areas this project adds", areas)
        self.assertIn("are not a list to pick from", areas)
        money = (ROOT / "common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md").read_text()
        self.assertIn("## 2a. Amounts", money)
        self.assertIn("RECALLED_UNVERIFIED", money)
        # The amounts are the audited project's bill, never the cost of running the audit.
        self.assertIn("never the cost of running the audit", (ROOT / "common/CORE_BRIEF.md").read_text())

    def test_a_project_area_investigation_is_given_the_areas_file(self):
        areas = "common/12_AUDIT_AREAS.md"
        full = {"profile": "FULL"}
        # phases/02 tells such a session to read §5 of this file first, so the reading list carries it.
        self.assertIn("read that section first", (ROOT / "phases/02_DOMAIN_DEEP_AUDIT.md").read_text())
        self.assertIn(areas, pipeline.stage_reading("02", "INVESTIGATOR", {"project_area": "SAVE_DATA_INTEGRITY"}, full))
        self.assertIn(areas, pipeline.stage_reading("02", "INVESTIGATOR", {"concern": "PRIVACY", "project_area": "PLAN_LIMITS"}, full))
        self.assertNotIn(areas, pipeline.stage_reading("02", "INVESTIGATOR", {"concern": "PRIVACY"}, full))

    def test_example_ledger_and_schema_still_agree(self):
        schema = read(ROOT / "schemas/project-ledger.schema.json")
        estimate = schema["$defs"]["costEstimate"]
        self.assertEqual(estimate["properties"]["price_basis"]["enum"], ["PRICE_EVIDENCE", "RECALLED_UNVERIFIED"])
        self.assertIn("ESTIMATE", schema["$defs"]["financialExposure"]["properties"]["assessment"]["enum"])
        self.assertEqual(set(concerns.BASIS_LABELS), set(estimate["properties"]["price_basis"]["enum"]))
        self.assertEqual(list(concerns.SCENARIOS), estimate["properties"]["scenario"]["enum"])
