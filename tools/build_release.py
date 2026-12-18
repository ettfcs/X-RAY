#!/usr/bin/env python3
"""Build consolidated prompt and verified ZIP from the source package."""

from __future__ import annotations
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "docs/ALL_PROMPTS_ONE_FILE.md"
FILES = [
    "common/CORE_BRIEF.md",
    "common/00_CANONICAL_CONTRACT.md",
    "common/01_STAGE_HANDOFFS.md",
    "common/02_INVESTIGATION_PARTITIONING.md",
    "common/03_SESSION_AND_HANDOFF_PROTOCOL.md",
    "common/04_PRODUCT_TRUTH_INTERVIEW_ENGINE.md",
    "common/05_GATE_AND_AUTHORITY.md",
    "common/06_ARCHITECTURE_ATLAS_ACCEPTANCE.md",
    "common/07_SOURCE_BASELINE_AND_DRIFT.md",
    "common/08_DATA_DICTIONARY.md",
    "common/09_TEST_AND_EVIDENCE_POLICY.md",
    "common/10_FINANCIAL_SAFETY_AND_RESOURCE_ABUSE.md",
    "common/11_PROFILES_AND_CONTEXT_BUDGET.md",
    "common/12_AUDIT_AREAS.md",
    "orchestrator/MASTER_ORCHESTRATOR.md",
    "phases/00_PRODUCT_TRUTH.md",
    "phases/01_UNIVERSAL_SYSTEM_XRAY.md",
    "phases/02_DOMAIN_DEEP_AUDIT.md",
    "phases/03_CROSS_SYSTEM_AUDIT.md",
    "phases/04_ENGINEERING_BLUEPRINT.md",
    "phases/05_CONTROLLED_IMPLEMENTATION.md",
    "phases/06_SYSTEM_ACCEPTANCE_EVOLUTION.md",
    "phases/QUICK_XRAY.md",
    "phases/LITE_00A.md",
    "phases/LITE_01.md",
    "phases/LITE_04.md",
    "orchestrator/AUTOPILOT.md",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render_bundle_text():
    out = [
        "# Universal System Engineering Pipeline — Consolidated Prompt Reference",
        "\nGenerated from canonical source files. This is NOT a substitute for schemas, tools, sidecar or local repository.\n",
    ]
    for rel in FILES:
        data = (ROOT / rel).read_bytes()
        sha = digest(data)
        out.extend(
            [
                f"\n<!-- SOURCE-BEGIN {rel} sha256={sha} -->\n",
                data.decode("utf-8"),
                f"\n<!-- SOURCE-END {rel} -->\n",
            ]
        )
    return "\n".join(out)


def bundle():
    (ROOT / BUNDLE).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / BUNDLE).write_text(render_bundle_text(), encoding="utf-8")


def verify_bundle():
    actual = (ROOT / BUNDLE).read_text(encoding="utf-8")
    expected = render_bundle_text()
    if actual == expected:
        return True, None
    for rel in FILES:
        token = f"<!-- SOURCE-BEGIN {rel} "
        if token not in actual:
            return False, f"MISSING SECTION: {rel}"
    return (
        False,
        "combined prompt body differs from canonical sources (including duplicate/reordered/altered sections)",
    )


PACKAGE_VERSION = "5.4"
ENGINE_VERSION = "5.4"
SCHEMA_VERSION = "4.0"


def package_files():
    """Distributable files: no hidden files (VCS, tool caches, OS litter), caches or build output.

    Hidden files inside an evaluation fixture (``evals/<fixture>/repo/``) are part of the
    fixture: agent instruction files and CI workflows are what some seeded issues are about.
    """
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        fixture = len(rel.parts) > 3 and rel.parts[0] == "evals" and rel.parts[2] == "repo"
        own = rel.parts[:3] if fixture else rel.parts
        if not p.is_file() or any(
            part.startswith(".") or part in ("__pycache__", "dist") for part in own
        ) or (fixture and ("__pycache__" in rel.parts or ".git" in rel.parts)):
            continue
        if p.suffix == ".pyc" or p.name == ".DS_Store":
            continue
        yield p


def package(output):
    bundle()
    items = []
    for p in package_files():
        rel = p.relative_to(ROOT).as_posix()
        if rel == "PACKAGE_MANIFEST.json":
            continue
        items.append(
            {"path": rel, "sha256": digest(p.read_bytes()), "bytes": p.stat().st_size}
        )
    meta = {
        "package": "Universal System Engineering Pipeline",
        "version": PACKAGE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "engine_version": ENGINE_VERSION,
        "instruction_package_version": PACKAGE_VERSION,
        "source_authority": "local working directory",
        "stage_selection": "MANUAL",
        "files": items,
        "file_count": len(items),
        "notes": "SHA256 checks package bytes only; this is not signed provenance or project approval.",
    }
    (ROOT / "PACKAGE_MANIFEST.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=8
    ) as z:
        for p in package_files():
            z.write(p, arcname=f"{ROOT.name}/{p.relative_to(ROOT).as_posix()}")
    print("CREATED ZIP:", output, "FILES:", len(items) + 1)


def verify_zip(path):
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            return False, "bad CRC " + bad
        prefix = ROOT.name + "/"
        manifest = json.loads(z.read(prefix + "PACKAGE_MANIFEST.json"))
        for x in manifest["files"]:
            data = z.read(prefix + x["path"])
            if digest(data) != x["sha256"]:
                return False, "content hash mismatch " + x["path"]
        if len(z.namelist()) != manifest["file_count"] + 1:
            return False, "unexpected archive file count"
        return True, manifest["file_count"] + 1


if __name__ == "__main__":
    import argparse

    q = argparse.ArgumentParser()
    q.add_argument("output", type=Path)
    a = q.parse_args()
    package(a.output)
    v = verify_zip(a.output)
    assert v[0], v
    print("ZIP VERIFIED:", v)
