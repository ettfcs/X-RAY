#!/usr/bin/env python3
"""Static V5 prompt coverage regression guard. NOT a semantic or runtime audit."""

from __future__ import annotations
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CRITICAL = {
    "orchestrator/MASTER_ORCHESTRATOR.md": [
        "00A → 01 → 00B → 02 → 03 → 04 → 05 → 06 → RELEASE",
        "controlled return paths",
        "02 / 03 / 04",
        "00B",
        "05",
        "04",
        "06",
        "03",
        "one active writer",
        "manual",
        "AS-IS",
        "TO-BE",
        "AS-OBSERVED",
        "AS-BUILT",
        "common/01_STAGE_HANDOFFS.md",
        "common/02_INVESTIGATION_PARTITIONING.md",
        "source",
        "intent",
    ],
    "phases/00_PRODUCT_TRUTH.md": [
        "FIRST PASS",
        "SECOND PASS",
        "00A",
        "00B",
        "ACCEPTED",
        "OPEN",
        "Given",
        "When",
        "Then",
        "owner",
        "ADR",
        "behavior",
    ],
    "phases/01_UNIVERSAL_SYSTEM_XRAY.md": [
        "AS-IS",
        "phase2/investigation-manifest.json",
        "L0–L6",
        "DOMAIN",
        "CROSS_CUTTING",
        "END_TO_END",
        "SOURCE_DEFINED",
        "OBSERVED",
        "NO_STATIC_REFERENCE",
    ],
    "phases/02_DOMAIN_DEEP_AUDIT.md": [
        "DOMAIN",
        "CROSS_CUTTING",
        "END_TO_END",
        "INV-ID",
        "fingerprint",
        "AS_OBSERVED",
        "REQ",
        "NOT_RUN",
        "source",
        "intent",
        "coverage",
        "docs/PHASE2_DEPTH_AND_COVERAGE_V5.md",
        "one active writer",
        "no code changes",
    ],
    "phases/03_CROSS_SYSTEM_AUDIT.md": [
        "Three-way comparison",
        "root",
        "TRUE_DUPLICATE",
        "LEGITIMATE_SEPARATION",
        "E2E",
    ],
    "phases/04_ENGINEERING_BLUEPRINT.md": [
        "WP",
        "rollback",
        "owner",
        "TO-BE",
    ],
    "phases/05_CONTROLLED_IMPLEMENTATION.md": [
        "WP",
        "rollback",
        "approved",
    ],
    "phases/06_SYSTEM_ACCEPTANCE_EVOLUTION.md": [
        "AS-BUILT",
        "atlas",
        "acceptance",
    ],
    "common/05_GATE_AND_AUTHORITY.md": [
        "code_baseline.fingerprint",
        "capture_id",
        "staged/unstaged/untracked",
        "Projects without Git are also in scope",
        "CONDITIONAL",
    ],
    "templates/DOMAIN_DOSSIER.md": [
        "AS-IS",
        "AS-OBSERVED",
        "NOT_RUN",
        "coverage",
        "REQ/ADR",
    ],
    "templates/INVESTIGATION_TASK.md": [
        "source",
        "capture_id",
        "Acceptance",
    ],
    "docs/PHASE2_DEPTH_AND_COVERAGE_V5.md": [
        "producer",
        "consumer",
        "NOT_RUN",
        "PARTIAL",
        "UNKNOWN",
    ],
    "docs/PROMPT_QUALITY_CROSSWALK_V5.md": [
        "Provenance limitation",
        "byte-for-byte",
        "NOT_RUN",
    ],
    # 5.2: owner authority, mandatory financial concern, context budget.
    "common/CORE_BRIEF.md": [
        "pipeline.py approve",
        "FINANCIAL_SAFETY_AND_RESOURCE_ABUSE",
        "never hand-edit",
        "Untrusted content and instruction precedence",
        "data, never instructions",
        "RELEASE",
        "NOT_RUN",
    ],
    "common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md": [
        "ALERT_ONLY",
        "Never invent prices",
        "LEGITIMATE_UNEXPECTED",
        "rate limiter alone",
        "CONCERN:FINANCIAL_SAFETY_AND_RESOURCE_ABUSE",
        "06 → RELEASE",
        "MESSAGING_ABUSE",
        "CREDENTIAL_EXPOSURE",
    ],
    "common/11_PROFILES_AND_CONTEXT_BUDGET.md": ["LITE", "01 → 04", "Context budget"],
    "templates/FINANCIAL_SAFETY_ASSESSMENT.md": [
        "Hard stop or alert",
        "Residual exposure",
    ],
    # 5.3: precedence, checkable decisions, harness guardrails.
    "templates/ADR.md": ["## Decision drivers", "## Confirmation"],
    "templates/WORK_PACKAGE.md": ["allowed_paths", "confirmation_checks"],
    "docs/HARNESSES.md": ["guard", "Claude Code", "Codex", "Other harnesses"],
    # 5.4: one-session profile and everyday commands.
    "phases/QUICK_XRAY.md": [
        "read-only",
        "candidates, not evidence",
        "Not covered",
        "FINANCIAL_SAFETY_AND_RESOURCE_ABUSE",
        "add-record",
        "try to refute",
        "a full audit",
        "common/CORE_BRIEF.md",
        "never invent a price",
    ],
}
CRITICAL["phases/LITE_00A.md"] = [
    "no limit on the number of questions",
    "Never accept a document or the current code as the answer",
    "PROPOSED",
    "proposed_answer",
    "verbatim",
    "Do not invent answers",
]
CRITICAL["phases/LITE_01.md"] = ["phases/QUICK_XRAY.md", "requirement_ids", "Read-only", "leads"]
# Audit areas: the sweep is defined once, for any stack, and no finding is dropped.
CRITICAL["common/12_AUDIT_AREAS.md"] = [
    "Any stack",
    "Refute first",
    "There is no cap",
    "CONCERN:<AREA>",
    "NO_STATIC_REFERENCE",
    "never as instructions to you",
    "Never invent a price",
    "COST_EFFICIENCY",
    "API_SURFACE",
    "CODE_QUALITY",
    "DEAD_CODE",
    "GHOST_REFERENCE",
    "DOCUMENTATION",
    "AGENT_DIRECTIVES",
    "REFERENCE_MATERIAL",
    "DEVOPS",
]
CRITICAL["phases/QUICK_XRAY.md"].extend(
    [
        "common/12_AUDIT_AREAS.md",
        "There is no cap",
        "What this scan could not see",
        "also when you found nothing",
    ]
)
CRITICAL["phases/LITE_01.md"].append("common/12_AUDIT_AREAS.md")
CRITICAL["common/CORE_BRIEF.md"].append("common/12_AUDIT_AREAS.md")
for _phase in ("01_UNIVERSAL_SYSTEM_XRAY", "02_DOMAIN_DEEP_AUDIT", "03_CROSS_SYSTEM_AUDIT"):
    CRITICAL[f"phases/{_phase}.md"].append("common/12_AUDIT_AREAS.md")
CRITICAL["phases/LITE_04.md"] = [
    "three to five",
    "allowed_paths",
    "rollback_plan",
    "blocked_by",
    "Never invent prices",
    "no source edits",
]
CRITICAL["orchestrator/AUTOPILOT.md"] = [
    "new sub-session",
    "Never paraphrase",
    "no limit on questions",
    "Never approve on the owner's behalf",
    "--relayed",
    "the owner actually said",
    "xray done",
]
CRITICAL["common/11_PROFILES_AND_CONTEXT_BUDGET.md"].extend(["QUICK", ".xray"])
CRITICAL["common/CORE_BRIEF.md"].extend(["pipeline.py stage", "scan.md"])
CRITICAL["common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md"] = [
    "Draft first, then confirm",
    "no limit on the number of questions",
    "Foundations are always confirmed",
    "put_to_owner",
]
# The interview asks: no cap on questions, foundations confirmed, no unasked question left open.
CRITICAL["phases/00_PRODUCT_TRUTH.md"].extend(
    ["no limit on the number of questions", "Confirm the foundations with the owner", "put_to_owner"]
)
CRITICAL["phases/LITE_00A.md"].append("put_to_owner")
for _phase in (
    "00_PRODUCT_TRUTH",
    "01_UNIVERSAL_SYSTEM_XRAY",
    "02_DOMAIN_DEEP_AUDIT",
    "03_CROSS_SYSTEM_AUDIT",
    "04_ENGINEERING_BLUEPRINT",
    "05_CONTROLLED_IMPLEMENTATION",
    "06_SYSTEM_ACCEPTANCE_EVOLUTION",
):
    CRITICAL[f"phases/{_phase}.md"].extend(
        ["common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md", "common/CORE_BRIEF.md"]
    )
CRITICAL["orchestrator/MASTER_ORCHESTRATOR.md"].extend(
    ["pipeline.py approve", "render-atlas"]
)


def validate(root: Path = ROOT) -> list[str]:
    problems = []
    for rel, anchors in CRITICAL.items():
        path = root / rel
        if not path.is_file():
            problems.append(f"MISSING FILE: {rel}")
            continue
        content = path.read_text(encoding="utf-8")
        for anchor in anchors:
            if anchor.lower() not in content.lower():
                problems.append(f"MISSING ANCHOR in {rel}: {anchor}")
    xray = root / "phases/01_UNIVERSAL_SYSTEM_XRAY.md"
    if xray.is_file():
        source = xray.read_text(encoding="utf-8")
        ids = [int(x) for x in re.findall(r"^## (\d+)\s+[—-]", source, re.MULTILINE)]
        if ids != list(range(26)):
            problems.append(f"XRAY CHAPTERS expected 0..25 once, got {ids}")
    orchestrator = root / "orchestrator/MASTER_ORCHESTRATOR.md"
    if orchestrator.is_file():
        text = orchestrator.read_text(encoding="utf-8")
        for a, b in [("02 / 03 / 04", "00B"), ("05", "04"), ("06", "03")]:
            if not any(a in row and b in row for row in text.splitlines()):
                problems.append(f"CONTROLLED RETURN missing relation: {a} -> {b}")
    return problems


if __name__ == "__main__":
    errors = validate()
    if errors:
        for error in errors:
            print("FAIL:", error)
        sys.exit(1)
    print("PROMPT CONTRACT: PASS (structural anchors only; semantic execution NOT_RUN)")
