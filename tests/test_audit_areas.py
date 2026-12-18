"""Audit areas beyond money: the sweep, its records, the report by area, and a scan that
works on any stack and says where it is blind."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.test_v52_governance import FIN, ROOT, read
from tests.test_v54_usability import Front

sys.path.insert(0, str(ROOT / "tools"))
import build_release  # noqa: E402
import concerns  # noqa: E402
import pipeline  # noqa: E402
import scan as scanner  # noqa: E402

EV = {"id": "EV-001", "title": "read", "kind": "SOURCE", "assertion": "a", "collected_at": "2026-01-01T00:00:00Z", "source_refs": ["src/server.js:1-5"]}
COVERED = {"stage": "01", "rationale": "looked", "discovery_status": "PARTIAL", "review_status": "PARTIAL", "verification_status": "NOT_INSPECTED", "acceptance_status": "NOT_INSPECTED"}


def finding(n, area, severity="P3"):
    return {"id": f"FND-{n:03d}", "title": f"Issue {n}", "severity": severity, "status": "EVIDENCE_BACKED", "observed": "o", "expected": "e", "source_refs": [f"src/file{n}.js:1"], "evidence_ids": ["EV-001"], "concerns": [area]}


class AreaSweepTests(Front):
    profile = "QUICK"

    def test_every_area_name_is_a_valid_concern(self):
        allowed = set(read(ROOT / "schemas/project-ledger.schema.json")["$defs"]["concerns"]["items"]["enum"])
        self.assertEqual(len(concerns.AUDIT_AREAS), 12)
        self.assertLessEqual(set(concerns.AUDIT_AREAS), allowed)
        self.assertEqual(set(concerns.AREA_TITLES), set(concerns.AUDIT_AREAS))
        text = (ROOT / "common/12_AUDIT_AREAS.md").read_text()
        for area in concerns.AUDIT_AREAS:
            self.assertIn(f"### `{area}`", text, area)
        investigation = json.dumps(read(ROOT / "schemas/investigation-manifest.schema.json"))
        for area in concerns.AUDIT_AREAS:
            self.assertIn(f'"{area}"', investigation, area)

    def test_check_names_unassessed_areas_once_the_sweep_stage_is_complete(self):
        # Before the stage is complete nothing is expected yet.
        self.assertIn("ERRORS=0 WARNINGS=0", self.ok("check"))
        self.ok("run", "01")
        self.ok("stage", "--stage", "01", "--status", "COMPLETE")
        out = self.ok("check")
        self.assertIn("ERRORS=0", out)
        self.assertIn("AUDIT AREAS NOT ASSESSED (11 of 12)", out)
        self.assertIn("DEAD_CODE", out)
        self.add("evidence", EV)
        self.add("coverage", [{"scope_id": "CONCERN:" + a, **COVERED} for a in concerns.AUDIT_AREAS if a not in (FIN, "DEVOPS")])
        out = self.ok("check")
        self.assertIn("AUDIT AREAS NOT ASSESSED (1 of 12): DEVOPS", out)
        # "Looked and found nothing" and "does not exist here" both count as assessed.
        self.add("coverage", {"scope_id": "CONCERN:DEVOPS", **COVERED, "review_status": "NOT_APPLICABLE", "rationale": "nothing is deployed from this repository"})
        self.assertNotIn("AUDIT AREAS NOT ASSESSED", self.ok("check"))

    def test_report_lists_every_finding_by_area_without_a_cap(self):
        self.add("evidence", EV)
        areas = [a for a in concerns.AUDIT_AREAS if a != FIN]
        self.add("findings", [finding(n, areas[n % len(areas)]) for n in range(1, 41)])
        self.add("coverage", {"scope_id": "CONCERN:DEAD_CODE", **COVERED})
        report = self.ok("report", "--no-write")
        self.assertIn("## Open findings by area (40 open", report)
        by_area = report.split("## Open findings by area", 1)[1]
        for n in range(1, 41):
            self.assertIn(f"FND-{n:03d} ·", by_area)
        self.assertIn("**GHOST_REFERENCE** (", by_area)
        self.assertIn("- DEAD_CODE: review PARTIAL ·", report)
        self.assertIn("- DOCUMENTATION: NOT ASSESSED ·", report)
        self.assertIn(f"- {FIN}: NOT ASSESSED", report)

    def test_examples_in_the_areas_file_are_valid_records(self):
        text = (ROOT / "common/12_AUDIT_AREAS.md").read_text()
        blocks = [b.split("```", 1)[0].strip() for b in text.split("```json\n")[1:]]
        self.assertEqual(len(blocks), 2)
        self.add("evidence", {**EV, "id": "EV-031"})
        self.add("findings", json.loads(blocks[0]))
        self.add("coverage", json.loads(blocks[1]))
        self.assertIn("ERRORS=0", self.ok("check"))

    def test_quick_and_lite_sessions_are_given_the_areas_file(self):
        self.ok("run", "01")
        launch = (self.ws / "launch/START_01.md").read_text()
        self.assertIn("common/12_AUDIT_AREAS.md", launch)
        areas = "common/12_AUDIT_AREAS.md"
        self.assertIn(areas, pipeline.stage_reading("01", "STAGE_OPERATOR", None, {"profile": "LITE"}))
        self.assertNotIn(areas, pipeline.stage_reading("04", "STAGE_OPERATOR", None, {"profile": "LITE"}))
        self.assertIn(areas, pipeline.stage_reading("01", "STAGE_OPERATOR", None, {"profile": "FULL"}))
        self.assertIn(areas, pipeline.stage_reading("03", "STAGE_OPERATOR", None, {"profile": "FULL"}))
        self.assertIn(areas, pipeline.stage_reading("02", "INVESTIGATOR", {"concern": "DEAD_CODE"}, {"profile": "FULL"}))
        self.assertNotIn(areas, pipeline.stage_reading("02", "INVESTIGATOR", {"concern": "PRIVACY"}, {"profile": "FULL"}))

    def test_quick_prompt_has_no_finding_cap_and_sweeps_every_area(self):
        text = (ROOT / "phases/QUICK_XRAY.md").read_text()
        self.assertNotIn("at most", text.lower())
        self.assertIn("There is no cap on the number of findings", text)
        self.assertIn("## 4b — Sweep every audit area (always)", text)
        for area in concerns.AUDIT_AREAS:
            self.assertIn(area, text, area)


def scan_tree(files: dict):
    """Scan an in-memory tree: {relative path: text}."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        for rel, text in files.items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text)
        return scanner.scan(repo, sorted(files))


def scan_fixture(name):
    repo = ROOT / "evals" / name / "repo"
    paths = [p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file()]
    return scanner.scan(repo, paths)


class ScanAnyStackTests(unittest.TestCase):
    def test_decorator_routes_get_the_controller_prefix_and_nearby_guards(self):
        result = scan_tree(
            {
                "package.json": json.dumps({"dependencies": {"@nestjs/core": "10", "@nestjs/common": "10"}}),
                "src/main.ts": "import { NestFactory } from '@nestjs/core';\nasync function bootstrap() { const app = await NestFactory.create(AppModule); await app.listen(3000); }\nbootstrap();\n",
                "src/chat/chat.controller.ts": "import { Controller, Post } from '@nestjs/common';\n\n@Controller('chat')\nexport class ChatController {\n  @Post()\n  send() {}\n}\n",
                "src/otp/otp.controller.ts": "import { Controller, Post, UseGuards } from '@nestjs/common';\n\n@Controller('otp')\n@UseGuards(AuthGuard)\nexport class OtpController {\n  @Post('send')\n  send() {}\n\n  @Get(':id')\n  one() {}\n}\n",
                "src/digest/digest.service.ts": "import { Interval } from '@nestjs/schedule';\nexport class Digest {\n  @Interval(60000)\n  run() {}\n}\n",
            }
        )
        routes = {(r["method"], r["route"]): r for r in result["http_routes"]}
        self.assertEqual(set(routes), {("POST", "/chat"), ("POST", "/otp/send"), ("GET", "/otp/:id")})
        self.assertFalse(routes[("POST", "/chat")]["guard_nearby"])
        self.assertTrue(routes[("POST", "/otp/send")]["guard_nearby"])
        self.assertTrue(routes[("GET", "/otp/:id")]["guard_nearby"])
        self.assertFalse(routes[("GET", "/otp/:id")]["opened_nearby"])
        self.assertTrue([s for s in result["schedules"] if s["path"] == "src/digest/digest.service.ts"])
        self.assertIn("NestJS", result["frameworks"])
        self.assertIn("none seen", scanner.render(result))

    def test_a_marker_that_removes_a_check_is_not_read_as_a_guard(self):
        result = scan_tree(
            {
                "src/otp.controller.ts": "@Controller('otp')\nexport class OtpController {\n  @SkipThrottle()\n  @Post('send')\n  send() {}\n}\n",
                "server/trpc.ts": "export const appRouter = router({\n  ping: publicProcedure.query(() => 1),\n});\n",
            }
        )
        route = {r["route"]: r for r in result["http_routes"]}
        self.assertFalse(route["/otp/send"]["guard_nearby"])
        self.assertTrue(route["/otp/send"]["opened_nearby"])
        self.assertFalse(route["ping"]["guard_on_line"])
        text = scanner.render(result)
        self.assertEqual(text.count("check removed here |"), 2)

    def test_entry_points_of_other_stacks(self):
        result = scan_tree(
            {
                "Program.cs": 'var app = WebApplication.CreateBuilder(args).Build();\napp.MapGet("/orders/{id}", (int id) => id);\napp.MapPost("/orders", () => 1).RequireAuthorization();\n',
                "Controllers/UsersController.cs": '[Route("api/users")]\npublic class UsersController {\n    [HttpGet("{id}")]\n    public int One(int id) => id;\n    [Authorize]\n    [HttpDelete("{id}")]\n    public void Drop(int id) {}\n}\n',
                "src/main.rs": 'fn main() { let app = Router::new().route("/health", get(health)).route("/pay", post(pay)); }\n',
                "cmd/api/main.go": 'package main\nfunc main() {\n\tr := chi.NewRouter()\n\tr.Get("/items", list)\n\tr.Post("/items", create)\n}\n',
                "config/routes.rb": "Rails.application.routes.draw do\n  get '/status', to: 'status#show'\n  resources :invoices\nend\n",
                "src/Controller/Pay.php": "<?php\nclass Pay {\n    #[Route('/pay/{id}', methods: ['POST'])]\n    public function pay() {}\n}\n",
                "server/trpc.ts": "export const appRouter = router({\n  listUsers: publicProcedure.query(() => []),\n  deleteUser: protectedProcedure.input(z.string()).mutation(() => 1),\n});\n",
                "schema.graphql": "type Query {\n  me: User\n  invoices(first: Int): [Invoice]\n}\n\ntype Mutation {\n  pay(id: ID!): Boolean\n}\n",
                "proto/billing.proto": 'syntax = "proto3";\nservice Billing {\n  rpc Charge (ChargeRequest) returns (ChargeReply);\n}\n',
                "src/routes/api/export/+server.ts": "export async function GET() { return new Response('x'); }\nexport const POST = async () => new Response('y');\n",
                "app/actions.ts": "'use server'\n\nexport async function deleteAccount(id: string) {}\n",
                "functions/index.js": "exports.cleanup = functions.pubsub.schedule('every 5 minutes').onRun(() => {});\nexports.api = onRequest((req, res) => res.send('ok'));\n",
                "lambda/handler.py": "def handler(event, context):\n    return {}\n",
                "worker/index.ts": "export default {\n  async fetch(request, env) { return new Response('ok'); },\n  async scheduled(event, env) {},\n};\n",
                "serverless.yml": "functions:\n  resize:\n    handler: src/resize.main\n    events:\n      - schedule: rate(5 minutes)\n",
                "wrangler.toml": 'name = "w"\n[triggers]\ncrons = ["*/5 * * * *"]\n',
                "firestore.rules": "service cloud.firestore {\n  match /databases/{db}/documents {\n    match /users/{id} {\n      allow read, write: if true;\n    }\n  }\n}\n",
            }
        )
        routes = {(r["method"], r["route"]) for r in result["http_routes"]}
        for expected in [
            ("GET", "/orders/{id}"),
            ("POST", "/orders"),
            ("GET", "/api/users/{id}"),
            ("DELETE", "/api/users/{id}"),
            ("GET", "/health"),
            ("POST", "/pay"),
            ("GET", "/items"),
            ("POST", "/items"),
            ("GET", "/status"),
            ("RESOURCES", "invoices"),
            ("ROUTE", "/pay/{id}"),
            ("PUBLICPROCEDURE", "listUsers"),
            ("PROTECTEDPROCEDURE", "deleteUser"),
            ("GRAPHQL_QUERY", "invoices"),
            ("GRAPHQL_MUTATION", "pay"),
            ("GRPC", "Billing/Charge"),
            ("GET,POST", "/api/export"),
            ("SERVER_ACTION", "deleteAccount"),
        ]:
            self.assertIn(expected, routes)
        guarded = {(r["method"], r["route"]): r for r in result["http_routes"]}
        self.assertTrue(guarded[("DELETE", "/api/users/{id}")]["guard_nearby"])
        self.assertFalse(guarded[("GET", "/api/users/{id}")]["guard_nearby"])
        kinds = {(h["kind"], h["path"]) for h in result["function_handlers"]}
        for expected in [
            ("FUNCTION_TRIGGER", "functions/index.js"),
            ("FUNCTION_HANDLER", "lambda/handler.py"),
            ("WORKER_HANDLER", "worker/index.ts"),
            ("CONFIG_HANDLER", "serverless.yml"),
            ("HTTP_SERVER", "Program.cs"),
        ]:
            self.assertIn(expected, kinds)
        schedule_files = {s["path"] for s in result["schedules"]}
        self.assertLessEqual({"functions/index.js", "serverless.yml", "wrangler.toml"}, schedule_files)
        self.assertIn(("RULE_ALWAYS_TRUE", "firestore.rules"), {(r["kind"], r["path"]) for r in result["data_access_rules"]})

    def test_unknown_stack_is_reported_as_a_blind_spot_not_as_nothing(self):
        result = scan_tree(
            {
                "README.md": "# Ledger batch\n",
                "lib/ledger/poster.ex": "defmodule Ledger.Poster do\n  use GenServer\n  def handle_info(:post, state), do: {:noreply, state}\nend\n",
                "lib/ledger/rates.ex": "defmodule Ledger.Rates do\n  def vat, do: 20\nend\n",
                "lib/ledger/store.ex": "defmodule Ledger.Store do\n  def put(x), do: x\nend\n",
                "batch/POSTLEDG.cbl": "       IDENTIFICATION DIVISION.\n       PROGRAM-ID. POSTLEDG.\n",
                "batch/RATES.cbl": "       IDENTIFICATION DIVISION.\n",
            }
        )
        self.assertEqual(result["http_routes"], [])
        blind = "\n".join(result["blind_spots"])
        self.assertIn("No HTTP route, function handler or RPC matched", blind)
        self.assertIn("Elixir: 3 source file(s) and no entry point of any kind matched", blind)
        self.assertIn("2 file(s) with extensions this scan does not classify (.cbl ×2)", blind)
        text = scanner.render(result)
        self.assertLess(text.index("## What this scan could not see"), text.index("## Languages"))
        self.assertIn("never “nothing there”", text)

    def test_known_stack_still_states_what_no_pattern_covers(self):
        result = scan_fixture("seeded-saas")
        self.assertTrue(result["blind_spots"])
        self.assertNotIn("No HTTP route", "\n".join(result["blind_spots"]))
        self.assertIn("Never covered by any pattern here", result["blind_spots"][-1])

    def test_client_app_with_a_hosted_backend(self):
        result = scan_fixture("seeded-randevu")
        routes = {r["route"]: r for r in result["http_routes"]}
        self.assertEqual(set(routes), {"/functions/v1/send-sms", "/functions/v1/send-reminders", "/functions/v1/suggest-slot", "/functions/v1/legacy-export"})
        self.assertFalse(routes["/functions/v1/send-sms"]["guard_in_file"])
        self.assertTrue(routes["/functions/v1/suggest-slot"]["guard_in_file"])
        kinds = {r["kind"] for r in result["data_access_rules"]}
        self.assertLessEqual({"SQL_POLICY", "POLICY_ALWAYS_TRUE", "SECURITY_DEFINER", "GRANT_TO_CLIENT_ROLE"}, kinds)
        self.assertEqual(len([s for s in result["schedules"] if s["kind"] == "CRONTAB"]), 2)
        self.assertTrue([s for s in result["schedules"] if s["path"] == "lib/widgets/today_board.dart"])
        self.assertEqual(result["agent_instruction_files"], [".github/copilot-instructions.md", "AGENTS.md", "CLAUDE.md"])
        blind = "\n".join(result["blind_spots"])
        self.assertIn("Client application code is present", blind)
        self.assertIn("Supabase", blind)
        text = scanner.render(result)
        self.assertIn("POLICY_ALWAYS_TRUE", text)
        self.assertNotIn("FAKE-", text)

    def test_leads_for_dead_code_and_ghost_references(self):
        randevu = scan_fixture("seeded-randevu")
        unreferenced = {r["path"] for r in randevu["unreferenced_source_files"]}
        self.assertIn("lib/screens/old_booking_screen.dart", unreferenced)
        # Registered in the route table, so named by another file: not a lead.
        self.assertNotIn("lib/screens/admin_screen.dart", unreferenced)
        missing = {(m["path"], m["target"]) for m in randevu["missing_path_references"]}
        self.assertIn(("pubspec.yaml", "assets/images/onboarding_bg.png"), missing)
        self.assertIn(("jobs/crontab", "/opt/randevu/jobs/rotate_exports.sh"), missing)
        self.assertNotIn("nightly_export.py", json.dumps(sorted(missing)))
        self.assertIn("firebase_core", randevu["dependencies_not_imported"][0]["not_imported"])
        self.assertNotIn("supabase_flutter", randevu["dependencies_not_imported"][0]["not_imported"])

        invoicing = scan_fixture("seeded-invoicing")
        unreferenced = {r["path"] for r in invoicing["unreferenced_source_files"]}
        self.assertEqual(unreferenced, {"src/services/legacyTax.js"})
        self.assertIn("src/worker/index.js", invoicing["dynamic_loading_files"])
        missing = {(m["path"], m["target"]) for m in invoicing["missing_path_references"]}
        self.assertIn(("src/worker/reminders.js", "../services/syncLedger"), missing)
        self.assertIn(("package.json", "scripts/migrate.js"), missing)
        self.assertEqual(invoicing["dependencies_not_imported"][0]["not_imported"], ["aws-sdk", "lodash", "moment"])
        text = scanner.render(invoicing)
        self.assertIn("Textual leads only", text)
        self.assertIn("“unreferenced” proves nothing", text)

    def test_existing_fixtures_produce_no_false_leads(self):
        for name in ("seeded-saas", "seeded-fastapi"):
            result = scan_fixture(name)
            # The saas fixture ships one React component and no file that mounts it: a true lead.
            self.assertLessEqual({r["path"] for r in result["unreferenced_source_files"]}, {"web/src/Dashboard.jsx"}, name)
            self.assertEqual(result["missing_path_references"], [], name)
            self.assertEqual(result["dependencies_not_imported"], [], name)


class ScanLeadAccuracyTests(unittest.TestCase):
    """Leads the scan used to drop or misstate; each case failed before its fix."""

    def test_a_policy_written_on_one_line_keeps_its_open_marker(self):
        result = scan_tree(
            {
                "db/migrations/001_notes.sql": (
                    'create policy "notes_read" on notes for select using (true);\n'
                    "create function public.wipe() returns void language sql security definer as $$ delete from notes $$;\n"
                    'create policy "notes_write" on notes for update\n'
                    "  using (auth.uid() = owner_id);\n"
                    'create policy "grant read to anon" on notes for select to anon using (owner_id is null);\n'
                    "grant select on notes to anon;\n"
                )
            }
        )
        kinds = sorted((r["line"], r["kind"]) for r in result["data_access_rules"])
        self.assertEqual(
            kinds,
            [
                (1, "POLICY_ALWAYS_TRUE"),
                (1, "SQL_POLICY"),
                (2, "SECURITY_DEFINER"),
                (2, "SQL_FUNCTION"),
                (3, "SQL_POLICY"),
                # A policy whose name reads like a grant is one row, not two.
                (5, "SQL_POLICY"),
                (6, "GRANT_TO_CLIENT_ROLE"),
            ],
        )

    def test_a_marker_that_removes_a_check_shows_on_every_kind_of_route(self):
        result = scan_tree(
            {
                "src/main/java/app/PingController.java": (
                    "@RestController\npublic class PingController {\n"
                    '    @PermitAll\n    @GetMapping("/ping")\n    public String ping() { return "ok"; }\n\n'
                    '    @GetMapping("/me")\n    public String me() { return "me"; }\n}\n'
                ),
                "src/server.js": "app.post('/hooks/intake', allowUnauthenticated, intake);\napp.get('/account', requireAuth, account);\n",
                "api/views.py": '@csrf_exempt\n@app.post("/callback")\ndef callback():\n    return "ok"\n\n\n@app.get("/items")\ndef items():\n    return []\n',
            }
        )
        route = {r["route"]: r for r in result["http_routes"]}
        self.assertTrue(route["/ping"].get("opened_nearby"))
        self.assertTrue(route["/hooks/intake"].get("opened_nearby"))
        self.assertTrue(route["/callback"].get("opened_nearby"))
        for untouched in ("/me", "/account", "/items"):
            self.assertFalse(route[untouched].get("opened_nearby"), untouched)
        self.assertTrue(route["/account"]["guard_on_line"])
        self.assertEqual(scanner.render(result).count("check removed here |"), 3)

    @unittest.skipUnless(scanner.tomllib, "exact names need tomllib (Python 3.11+)")
    def test_python_manifests_other_than_requirements_get_the_unused_dependency_lead(self):
        pyproject = (
            '[project]\nname = "svc"\nversion = "1.0"\ndescription = "x"\nrequires-python = ">=3.11"\n'
            'dependencies = [\n  "requests>=2.31",\n  "pyyaml",\n  "leftpad-py ; python_version < \'3.12\'",\n  "httpx[http2] @ https://example.invalid/httpx.whl",\n]\n\n'
            '[project.optional-dependencies]\ndocs = ["mkdocs-material"]\n\n'
            '[dependency-groups]\ndev = ["pytest", {include-group = "docs"}]\n\n'
            '[tool.ruff]\nline-length = 100\ntarget-version = "py311"\n\n'
            '[build-system]\nrequires = ["setuptools>=68"]\nbuild-backend = "setuptools.build_meta"\n'
        )
        result = scan_tree({"pyproject.toml": pyproject, "svc/app.py": "import requests\nimport yaml\nimport httpx\n"})
        self.assertEqual(
            result["dependencies_not_imported"],
            [{"manifest": "pyproject.toml", "declared": 6, "not_imported": ["leftpad-py", "mkdocs-material"], "more": 0}],
        )
        poetry = '[tool.poetry]\nname = "svc"\n\n[tool.poetry.dependencies]\npython = "^3.11"\nflask = "^3.0"\narrow = "^1.3"\n\n[tool.poetry.group.dev.dependencies]\npytest = "^8"\nfreezegun = "*"\n'
        result = scan_tree({"pyproject.toml": poetry, "svc/app.py": "from flask import Flask\n"})
        self.assertEqual(result["dependencies_not_imported"][0]["not_imported"], ["arrow", "freezegun"])
        pipfile = (
            '[[source]]\nurl = "https://pypi.org/simple"\nverify_ssl = true\nname = "pypi"\n\n'
            '[packages]\nflask = "*"\nunused-lib = "*"\n\n[dev-packages]\npytest = "*"\n\n[requires]\npython_version = "3.11"\n'
        )
        result = scan_tree({"Pipfile": pipfile, "app.py": "import flask\n"})
        self.assertEqual(
            result["dependencies_not_imported"],
            [{"manifest": "Pipfile", "declared": 3, "not_imported": ["unused-lib"], "more": 0}],
        )
        # Everything imported: no lead, and section keys are never mistaken for packages.
        result = scan_tree({"Pipfile": pipfile, "app.py": "import flask\nimport unused_lib\n"})
        self.assertEqual(result["dependencies_not_imported"], [])

    def test_a_python_manifest_that_cannot_be_read_exactly_gives_no_lead(self):
        # A guess from a loose pattern would name keys as packages, so the scan says it cannot tell.
        result = scan_tree({"pyproject.toml": '[project\nname = "broken"\ndependencies = [\n  "requests>=2",\n]\n', "app.py": "print(1)\n"})
        self.assertEqual(result["dependencies_not_imported"], [])
        self.assertIn("requests", result["manifests"][0]["dependencies"])
        self.assertTrue(any("`pyproject.toml`" in line and "Unused-dependency" in line for line in result["blind_spots"]))
        valid = {"Pipfile": '[packages]\nflask = "*"\nunused-lib = "*"\n', "app.py": "import flask\n"}
        if scanner.tomllib:
            self.assertFalse(any("Unused-dependency" in line for line in scan_tree(valid)["blind_spots"]))
        # Python 3.10 has no TOML reader: same honest answer, never a guess.
        with mock.patch.object(scanner, "tomllib", None):
            result = scan_tree(valid)
        self.assertEqual(result["dependencies_not_imported"], [])
        self.assertTrue(any("`Pipfile`" in line and "Unused-dependency" in line for line in result["blind_spots"]))

    @unittest.skipUnless(scanner.tomllib, "reading project.dynamic needs tomllib (Python 3.11+)")
    def test_a_dependency_list_supplied_at_build_time_is_said_out_loud(self):
        def dynamic_lines(result):
            return [line for line in result["blind_spots"] if "build backend" in line]

        head = '[build-system]\nrequires = ["setuptools>=61"]\nbuild-backend = "setuptools.build_meta"\n\n[project]\nname = "svc"\nversion = "1.0"\n'
        app = {"svc/app.py": "import requests\n"}
        # The list lives in a file the scan does not compare: nothing may read as "declares nothing".
        elsewhere = head + 'dynamic = ["dependencies"]\n\n[tool.setuptools.dynamic]\ndependencies = {file = ["deps/base.in"]}\n'
        result = scan_tree({"pyproject.toml": elsewhere, "deps/base.in": "requests\nleftover-lib\n", **app})
        self.assertEqual(result["dependencies_not_imported"], [])
        (line,) = dynamic_lines(result)
        self.assertIn("`pyproject.toml` leaves `dependencies` to its build backend", line)
        self.assertIn("`deps/base.in`, which this scan did not compare with imports", line)
        self.assertNotIn("could not be read", line)
        # The list lives in a requirements file: that file is compared, and the line says so.
        named = elsewhere.replace("deps/base.in", "requirements.txt")
        result = scan_tree({"pyproject.toml": named, "requirements.txt": "requests\nleftover-lib\n", **app})
        self.assertEqual(result["dependencies_not_imported"], [{"manifest": "requirements.txt", "declared": 2, "not_imported": ["leftover-lib"], "more": 0}])
        (line,) = dynamic_lines(result)
        self.assertIn("`requirements.txt`, which is compared as a manifest of its own", line)
        # No source named, and the extras are stated exactly: those are still compared.
        partial = head + 'dynamic = ["version", "dependencies"]\n\n[project.optional-dependencies]\ndocs = ["mkdocs-material"]\n'
        result = scan_tree({"pyproject.toml": partial, **app})
        self.assertEqual(result["dependencies_not_imported"], [{"manifest": "pyproject.toml", "declared": 1, "not_imported": ["mkdocs-material"], "more": 0}])
        (line,) = dynamic_lines(result)
        self.assertIn("does not say where the list comes from", line)
        # Extras handed to the build as well, one file per extra, inside a package directory.
        extras = head + 'dynamic = ["dependencies", "optional-dependencies"]\n\n[tool.setuptools.dynamic]\ndependencies = {file = "requirements.txt"}\noptional-dependencies = {dev = {file = ["dev.in"]}}\n'
        result = scan_tree({"services/api/pyproject.toml": extras, "services/api/requirements.txt": "requests\n", **app})
        (line,) = dynamic_lines(result)
        self.assertIn("`services/api/pyproject.toml` leaves `dependencies` and `optional-dependencies`", line)
        self.assertIn("`services/api/requirements.txt`, which is compared", line)
        self.assertIn("`services/api/dev.in`, which this scan did not compare", line)
        # Many such files: the first four are named and the rest are counted, never dropped in silence.
        result = scan_tree({f"pkg{n}/pyproject.toml": partial for n in range(6)} | app)
        self.assertEqual(len(dynamic_lines(result)), 5)
        self.assertTrue(dynamic_lines(result)[-1].startswith("2 more `pyproject.toml` file(s)"))

    @unittest.skipUnless(scanner.tomllib, "reading project.dynamic needs tomllib (Python 3.11+)")
    def test_a_dependency_list_the_file_states_itself_gets_no_build_time_line(self):
        app = {"svc/app.py": "import requests\n"}
        static = '[project]\nname = "svc"\nversion = "1.0"\ndynamic = ["version"]\ndependencies = ["requests", "leftover-lib"]\n'
        # Poetry marks the field dynamic and states the packages in its own table, which is read.
        poetry = '[project]\nname = "svc"\nversion = "1.0"\ndynamic = ["dependencies"]\n\n[tool.poetry.dependencies]\npython = "^3.11"\nrequests = "^2"\nleftover-lib = "^1"\n'
        for text in (static, poetry):
            result = scan_tree({"pyproject.toml": text, **app})
            self.assertEqual(result["dependencies_not_imported"], [{"manifest": "pyproject.toml", "declared": 2, "not_imported": ["leftover-lib"], "more": 0}])
            self.assertFalse(any("build backend" in line for line in result["blind_spots"]), text)

    def test_a_check_removed_away_from_the_route_line_is_listed_for_the_session(self):
        views = (
            "from django.http import HttpResponse\nfrom django.views.decorators.csrf import csrf_exempt\n\n\n"
            "@csrf_exempt\ndef callback(request):\n    return HttpResponse('ok')\n\n\n"
            "def health(request):\n    return HttpResponse('ok')\n"
        )
        result = scan_tree(
            {
                # The route is registered in one file and the check is removed in another.
                "shop/urls.py": 'from django.urls import path\nfrom . import views\n\nurlpatterns = [\n    path("callback/", views.callback),\n    path("health/", views.health),\n]\n',
                "shop/views.py": views,
                # Removed for a whole class, and in a configuration call.
                "src/Controllers/StatusController.cs": (
                    "using Microsoft.AspNetCore.Authorization;\n\n[AllowAnonymous]\n[Route(\"status\")]\n"
                    "public class StatusController : ControllerBase\n{\n    [HttpGet(\"ping\")]\n    public string Ping() => \"ok\";\n}\n"
                ),
                "src/main/java/app/SecurityConfig.java": (
                    "import jakarta.annotation.security.PermitAll;\n\npublic class SecurityConfig {\n"
                    '    void configure(HttpSecurity http) {\n        http.authorizeHttpRequests(a -> a.requestMatchers("/open/**").permitAll());\n    }\n}\n'
                ),
                # Naming a marker without using it removes nothing: imports and its own definition.
                "src/auth/public.decorator.ts": "import {\n  SkipAuth,\n} from './legacy';\nexport const NoAuth = () => SetMetadata('open', true);\n",
                "tests/test_views.py": "@csrf_exempt\ndef fake(request):\n    return None\n",
            }
        )
        listed = {(r["path"], r["line"], r["marker"], r["on"]) for r in result["checks_removed_elsewhere"] if not r.get("test")}
        self.assertEqual(
            listed,
            {
                ("shop/views.py", 5, "csrf_exempt", "def callback(request):"),
                ("src/Controllers/StatusController.cs", 3, "AllowAnonymous", "public class StatusController : ControllerBase"),
                ("src/main/java/app/SecurityConfig.java", 5, "permitAll", 'http.authorizeHttpRequests(a -> a.requestMatchers("/open/**").permitAll());'),
            },
        )
        self.assertFalse(any(r.get("opened_nearby") for r in result["http_routes"]))
        rendered = scanner.render(result)
        self.assertIn("### Checks removed away from a route line (3)", rendered)
        self.assertIn("| csrf_exempt | def callback(request): | shop/views.py:5 |", rendered)
        self.assertNotIn("tests/test_views.py:1", rendered)

    def test_a_check_removed_on_the_route_itself_is_not_listed_a_second_time(self):
        result = scan_tree(
            {
                "src/main/java/app/PingController.java": '@RestController\npublic class PingController {\n    @PermitAll\n    @GetMapping("/ping")\n    public String ping() { return "ok"; }\n}\n',
                "src/server.js": "app.post('/hooks/intake', allowUnauthenticated, intake);\n",
                "api/views.py": 'from django.views.decorators.csrf import csrf_exempt\n\n\n@csrf_exempt\n@app.post("/callback")\ndef callback():\n    return "ok"\n',
                "shop/urls.py": 'from django.urls import path\nfrom django.views.decorators.csrf import csrf_exempt\n\nurlpatterns = [path("hook/", csrf_exempt(hook))]\n',
            }
        )
        self.assertEqual(sum(1 for r in result["http_routes"] if r.get("opened_nearby")), 4)
        self.assertEqual(result["checks_removed_elsewhere"], [])
        rendered = scanner.render(result)
        self.assertEqual(rendered.count("check removed here |"), 4)
        self.assertNotIn("Checks removed away from a route line", rendered)

    def test_dart_package_imports_are_checked_whatever_the_file_order(self):
        result = scan_tree(
            {
                "pubspec.yaml": "name: shop_app\ndependencies:\n  flutter:\n    sdk: flutter\n  shop_ui:\n    path: packages/shop_ui\n",
                "lib/main.dart": (
                    "import 'package:shop_app/screens/home.dart';\nimport 'package:shop_app/screens/gone.dart';\n"
                    "import 'package:flutter/material.dart';\nimport 'package:shop_ui/button.dart';\n"
                    "import 'package:shop_ui/missing_card.dart';\nvoid main() {}\n"
                ),
                "lib/screens/home.dart": "class Home {}\n",
                "packages/shop_ui/pubspec.yaml": "name: shop_ui\n",
                "packages/shop_ui/lib/button.dart": "import 'package:shop_ui/theme.dart';\nclass Button {}\n",
            }
        )
        missing = {(m["path"], m["target"]) for m in result["missing_path_references"]}
        self.assertEqual(
            missing,
            {
                ("lib/main.dart", "package:shop_app/screens/gone.dart"),
                ("lib/main.dart", "package:shop_ui/missing_card.dart"),
                ("packages/shop_ui/lib/button.dart", "package:shop_ui/theme.dart"),
            },
        )

    def test_route_groups_are_not_part_of_the_reported_path(self):
        result = scan_tree(
            {
                "src/routes/(signed-in)/invoices/+server.ts": "export async function GET() { return new Response('x'); }\n",
                "src/routes/(app)/+server.ts": "export const POST = async () => new Response('y');\n",
                "src/routes/api/export/[id]/+server.ts": "export async function GET() { return new Response('x'); }\n",
                "app/(shop)/api/cart/route.ts": "export async function GET() { return Response.json({}); }\n",
                "app/api/plain/route.ts": "export async function DELETE() { return Response.json({}); }\n",
                "pages/api/legacy.ts": "export default function handler(req, res) { res.end(); }\n",
            }
        )
        route = {r["path"]: r["route"] for r in result["http_routes"]}
        self.assertEqual(route["src/routes/(signed-in)/invoices/+server.ts"], "/invoices")
        self.assertEqual(route["src/routes/(app)/+server.ts"], "/")
        self.assertEqual(route["src/routes/api/export/[id]/+server.ts"], "/api/export/[id]")
        self.assertEqual(route["app/(shop)/api/cart/route.ts"], "/api/cart")
        self.assertEqual(route["app/api/plain/route.ts"], "/api/plain")
        self.assertEqual(route["pages/api/legacy.ts"], "/api/legacy")


class NewFixtureTests(unittest.TestCase):
    fixtures = ("seeded-invoicing", "seeded-randevu")

    def test_ground_truth_paths_exist_and_cover_every_area(self):
        allowed = set(read(ROOT / "schemas/project-ledger.schema.json")["$defs"]["concerns"]["items"]["enum"])
        for fixture in self.fixtures:
            truth = read(ROOT / "evals" / fixture / "ground_truth.json")
            self.assertEqual((len(truth["items"]), len(truth["decoys"])), (20, 3), fixture)
            for item in truth["items"] + truth["decoys"]:
                for path in item["paths"]:
                    self.assertTrue((ROOT / "evals" / fixture / "repo" / path).is_file(), path)
            used = {item["concern"] for item in truth["items"]}
            self.assertLessEqual(used, allowed)
            self.assertLessEqual(set(concerns.AUDIT_AREAS) - {"API_SURFACE"}, used | {"PERFORMANCE"}, fixture)

    def test_release_package_keeps_the_hidden_files_of_a_fixture(self):
        packaged = {p.relative_to(ROOT).as_posix() for p in build_release.package_files()}
        self.assertIn("evals/seeded-randevu/repo/.github/copilot-instructions.md", packaged)
        self.assertIn("evals/seeded-invoicing/repo/.cursorrules", packaged)
        # Hidden files of the framework itself stay out.
        self.assertFalse([p for p in packaged if p.startswith(".")])
        self.assertFalse([p for p in packaged if "/.git/" in p or "__pycache__" in p])


if __name__ == "__main__":
    unittest.main()
